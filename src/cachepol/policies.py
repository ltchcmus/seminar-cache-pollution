"""Bounded cache policies implementing the frozen G0 version-2 contract.

State is single-threaded: callers must serialize each operation, perform origin
reads outside that lock, and complete each successful lookup miss exactly once.
Only current residents/ghost markers carry per-key metadata. Logical bytes are
the research model, not Python allocator size or process RSS.
"""
from collections import OrderedDict
from dataclasses import dataclass, field
from fractions import Fraction
import math
from numbers import Real
from typing import Protocol


@dataclass(frozen=True, slots=True)
class Lookup:
    hit: bool
    value: bytes | None


@dataclass(frozen=True, slots=True)
class InsertResult:
    admitted: bool
    evictions: int
    evicted_bytes: int


class Policy(Protocol):
    def lookup(self, key: str) -> Lookup: ...

    def complete_miss(self, key: str, value: bytes) -> InsertResult: ...

    def snapshot(self) -> dict: ...


@dataclass(slots=True, eq=False)
class _Bucket:
    frequency: int
    keys: OrderedDict[str, None] = field(default_factory=OrderedDict)
    prev: "_Bucket | None" = None
    next: "_Bucket | None" = None


@dataclass(slots=True)
class _Entry:
    value: bytes
    cost: int
    bucket: _Bucket | None = None


_COUNTERS = (
    "requests", "hits", "misses", "completed_misses", "admissions",
    "admission_rejects", "admission_rejects_first_touch",
    "admission_rejects_oversized_resident", "admission_rejects_oversized_ghost",
    "duplicate_completions", "evictions", "evicted_bytes",
    "ghost_evictions", "ghost_evicted_bytes",
)


class _CachePolicy:
    def __init__(self, name: str, budget: int, ghost_budget: int):
        self._twohit = name == "lru_twohit"
        self._lfu = name == "lfu_all"
        self._budget = budget
        self._ghost_budget = ghost_budget if self._twohit else 0
        self._resident_budget = budget - self._ghost_budget
        self._resident: OrderedDict[str, _Entry] = OrderedDict()
        self._ghost: OrderedDict[str, int] = OrderedDict()
        self._first_bucket: _Bucket | None = None
        self._resident_bytes = 0
        self._ghost_bytes = 0
        self._peak_logical_bytes = 0
        self._counters = dict.fromkeys(_COUNTERS, 0)
        self._memory_observer = None

    def lookup(self, key: str) -> Lookup:
        if not isinstance(key, str):
            raise TypeError("key must be a string")
        self._counters["requests"] += 1
        entry = self._resident.get(key)
        if entry is None:
            self._counters["misses"] += 1
            return Lookup(False, None)
        self._counters["hits"] += 1
        self._touch(key, entry, increment_frequency=True)
        return Lookup(True, entry.value)

    def complete_miss(self, key: str, value: bytes) -> InsertResult:
        if not isinstance(key, str):
            raise TypeError("key must be a string")
        if not isinstance(value, bytes):
            raise TypeError("value must be immutable bytes")
        # Encode before changing counters: an invalid UTF-8 string cannot be
        # charged a valid logical cost. The duplicate path keeps existing bytes.
        key_bytes = len(key.encode("utf-8"))
        self._counters["completed_misses"] += 1
        existing = self._resident.get(key)
        if existing is not None:
            self._counters["duplicate_completions"] += 1
            self._touch(key, existing, increment_frequency=False)
            return InsertResult(True, 0, 0)

        cost = len(value) + key_bytes + 64
        if cost > self._resident_budget:
            return self._reject("oversized_resident")
        if self._twohit:
            if key in self._ghost:
                self._ghost_bytes -= self._ghost.pop(key)
                self._observe_memory()
            else:
                ghost_cost = key_bytes + 32
                if ghost_cost > self._ghost_budget:
                    return self._reject("oversized_ghost")
                # Evict before insertion so the partition bound also holds at
                # intermediate mutations, not only at operation boundaries.
                while self._ghost_bytes + ghost_cost > self._ghost_budget:
                    _, removed_cost = self._ghost.popitem(last=False)
                    self._ghost_bytes -= removed_cost
                    self._counters["ghost_evictions"] += 1
                    self._counters["ghost_evicted_bytes"] += removed_cost
                    self._observe_memory()
                self._ghost[key] = ghost_cost
                self._ghost_bytes += ghost_cost
                self._observe_memory()
                return self._reject("first_touch")

        evictions = evicted_bytes = 0
        while self._resident_bytes + cost > self._resident_budget:
            removed_cost = self._evict_resident()
            evictions += 1
            evicted_bytes += removed_cost
        entry = _Entry(value, cost)
        self._resident[key] = entry
        if self._lfu:
            bucket = self._first_bucket
            if bucket is None or bucket.frequency != 1:
                new = _Bucket(1, next=bucket)
                if bucket is not None:
                    bucket.prev = new
                self._first_bucket = bucket = new
            bucket.keys[key] = None
            entry.bucket = bucket
        self._resident_bytes += cost
        self._counters["admissions"] += 1
        self._observe_memory()
        return InsertResult(True, evictions, evicted_bytes)

    def snapshot(self) -> dict:
        return {
            **self._metrics(),
            "resident_keys": sorted(self._resident),
            "ghost_keys": sorted(self._ghost),
        }

    def _metrics(self) -> dict:
        """Detached fixed-size scalar view for replay; no cache-key traversal."""
        return {
            **self._counters,
            "resident_bytes": self._resident_bytes,
            "ghost_bytes": self._ghost_bytes,
            "peak_logical_bytes": self._peak_logical_bytes,
            "unused_ghost_reserve_bytes": self._ghost_budget - self._ghost_bytes,
        }

    def _set_memory_observer(self, observer) -> None:
        """Private instrumentation only; public signatures/state semantics stay v2."""
        if observer is not None and not callable(observer):
            raise TypeError("memory observer must be callable or None")
        self._memory_observer = observer

    def _reject(self, reason: str) -> InsertResult:
        self._counters["admission_rejects"] += 1
        self._counters[f"admission_rejects_{reason}"] += 1
        return InsertResult(False, 0, 0)

    def _touch(self, key: str, entry: _Entry, *, increment_frequency: bool) -> None:
        if not self._lfu:
            self._resident.move_to_end(key)
            return
        bucket = entry.bucket
        assert bucket is not None
        if not increment_frequency:
            bucket.keys.move_to_end(key)
            return
        target = bucket.next
        if target is None or target.frequency != bucket.frequency + 1:
            target = _Bucket(bucket.frequency + 1, prev=bucket, next=bucket.next)
            if bucket.next is not None:
                bucket.next.prev = target
            bucket.next = target
        del bucket.keys[key]
        target.keys[key] = None
        entry.bucket = target
        if not bucket.keys:
            self._unlink_bucket(bucket)

    def _unlink_bucket(self, bucket: _Bucket) -> None:
        if bucket.prev is None:
            self._first_bucket = bucket.next
        else:
            bucket.prev.next = bucket.next
        if bucket.next is not None:
            bucket.next.prev = bucket.prev
        bucket.prev = bucket.next = None

    def _evict_resident(self) -> int:
        if self._lfu:
            bucket = self._first_bucket
            assert bucket is not None
            key, _ = bucket.keys.popitem(last=False)
            entry = self._resident.pop(key)
            if not bucket.keys:
                self._unlink_bucket(bucket)
        else:
            _, entry = self._resident.popitem(last=False)
        self._resident_bytes -= entry.cost
        self._counters["evictions"] += 1
        self._counters["evicted_bytes"] += entry.cost
        self._observe_memory()
        return entry.cost

    def _observe_memory(self) -> None:
        # Scalar-only checks, deliberately no iteration or byte recomputation.
        total = self._resident_bytes + self._ghost_bytes
        assert 0 <= self._resident_bytes <= self._resident_budget
        assert 0 <= self._ghost_bytes <= self._ghost_budget
        assert total <= self._budget
        self._peak_logical_bytes = max(self._peak_logical_bytes, total)
        if self._memory_observer is not None:
            self._memory_observer(self._resident_bytes, self._ghost_bytes)


def create_policy(name: str, budget_bytes: int, ghost_fraction: float = 0.10) -> Policy:
    if not isinstance(name, str) or name not in ("lru_all", "lru_twohit", "lfu_all"):
        raise ValueError("unknown policy name; expected lru_all, lru_twohit or lfu_all")
    if type(budget_bytes) is not int:
        raise TypeError("budget_bytes must be an integer, not bool")
    if budget_bytes <= 0:
        raise ValueError("budget_bytes must be positive")
    if isinstance(ghost_fraction, bool) or not isinstance(ghost_fraction, Real):
        raise TypeError("ghost_fraction must be a finite real number")
    if not 0 < ghost_fraction < 1 or not math.isfinite(ghost_fraction):
        raise ValueError("ghost_fraction must be finite and strictly between 0 and 1")
    fraction = Fraction(str(ghost_fraction))
    reserve = (budget_bytes * fraction.numerator) // fraction.denominator
    return _CachePolicy(name, budget_bytes, reserve)
