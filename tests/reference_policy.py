"""Slow independent oracle: timestamps, min selection, recomputed byte sums.

No production imports, ordered dictionaries, bucket list, or shared cost helper.
It is used only on bounded generated test sequences, never research workloads.
"""
from decimal import Decimal


class ReferencePolicy:
    def __init__(self, name, budget, fraction=0.10):
        self.name = name
        self.budget = budget
        self.ghost_budget = int(Decimal(str(fraction))*budget) if name == "lru_twohit" else 0
        self.resident_budget = budget-self.ghost_budget
        self.resident = {}
        self.ghost = []
        self.clock = 0
        self.peak = 0
        self.counts = dict.fromkeys([
            "requests", "hits", "misses", "completed_misses", "admissions",
            "admission_rejects", "admission_rejects_first_touch",
            "admission_rejects_oversized_resident", "admission_rejects_oversized_ghost",
            "duplicate_completions", "evictions", "evicted_bytes", "ghost_evictions",
            "ghost_evicted_bytes"], 0)

    def resident_bytes(self):
        return sum(len(row["value"])+len(key.encode("utf-8"))+64
                   for key, row in self.resident.items())

    def ghost_bytes(self):
        return sum(len(key.encode("utf-8"))+32 for key in self.ghost)

    def observe(self):
        rb, gb = self.resident_bytes(), self.ghost_bytes()
        assert rb <= self.resident_budget and gb <= self.ghost_budget
        assert rb+gb <= self.budget
        assert not set(self.resident).intersection(self.ghost)
        self.peak = max(self.peak, rb+gb)

    def lookup(self, key):
        self.counts["requests"] += 1
        if key not in self.resident:
            self.counts["misses"] += 1
            return False, None
        self.counts["hits"] += 1
        self.clock += 1
        self.resident[key]["last"] = self.clock
        if self.name == "lfu_all":
            self.resident[key]["frequency"] += 1
        return True, self.resident[key]["value"]

    def reject(self, reason):
        self.counts["admission_rejects"] += 1
        self.counts["admission_rejects_"+reason] += 1
        return False, 0, 0

    def complete_miss(self, key, value):
        self.counts["completed_misses"] += 1
        if key in self.resident:
            self.clock += 1
            self.resident[key]["last"] = self.clock
            self.counts["duplicate_completions"] += 1
            return True, 0, 0
        required = len(value)+len(key.encode("utf-8"))+64
        if required > self.resident_budget:
            return self.reject("oversized_resident")
        if self.name == "lru_twohit":
            if key in self.ghost:
                self.ghost.remove(key)
                self.observe()
            elif len(key.encode("utf-8"))+32 > self.ghost_budget:
                return self.reject("oversized_ghost")
            else:
                while self.ghost_bytes()+len(key.encode("utf-8"))+32 > self.ghost_budget:
                    victim = self.ghost.pop(0)
                    self.counts["ghost_evictions"] += 1
                    self.counts["ghost_evicted_bytes"] += len(victim.encode("utf-8"))+32
                    self.observe()
                self.ghost.append(key)
                self.observe()
                return self.reject("first_touch")
        evictions = removed_bytes = 0
        while self.resident_bytes()+required > self.resident_budget:
            if self.name == "lfu_all":
                victim = min(self.resident, key=lambda k: (self.resident[k]["frequency"],
                                                         self.resident[k]["last"]))
            else:
                victim = min(self.resident, key=lambda k: self.resident[k]["last"])
            removed = len(self.resident[victim]["value"])+len(victim.encode("utf-8"))+64
            del self.resident[victim]
            evictions += 1
            removed_bytes += removed
            self.counts["evictions"] += 1
            self.counts["evicted_bytes"] += removed
            self.observe()
        self.clock += 1
        self.resident[key] = dict(value=value, last=self.clock, frequency=1)
        self.counts["admissions"] += 1
        self.observe()
        return True, evictions, removed_bytes

    def snapshot(self):
        return {**self.counts, "resident_bytes": self.resident_bytes(),
                "ghost_bytes": self.ghost_bytes(), "peak_logical_bytes": self.peak,
                "unused_ghost_reserve_bytes": self.ghost_budget-self.ghost_bytes(),
                "resident_keys": sorted(self.resident), "ghost_keys": sorted(self.ghost)}
