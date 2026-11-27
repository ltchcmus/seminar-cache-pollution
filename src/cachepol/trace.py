"""Pinned bounded Twitter prefix acquisition and strict read-only normalization."""
from collections import Counter
from contextlib import nullcontext
import csv
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation
import hashlib
import json
import math
from pathlib import Path
import re
import time

import httpx

from cachepol.storage import rooted, sha256_file, write_atomic, write_json

SOURCE_COMMIT = "1c503676d6972d4394a360e09162149a6c00f516"
SOURCE_ROOT = f"https://raw.githubusercontent.com/twitter/cache-trace/{SOURCE_COMMIT}/"
PREFIX_BYTES = 8388608


class DataError(ValueError):
    """Invalid source bytes or CSV; never silently dropped or substituted."""


class TraceFormatError(DataError):
    def __init__(self, row_number, reason, statistics):
        super().__init__(f"malformed interior row {row_number}: {reason}")
        self.row_number = row_number
        self.statistics = dict(statistics, malformed_rows=1)


@dataclass(frozen=True)
class Source:
    trace_id: str
    url: str
    sha256: str
    prefix_bytes: int = PREFIX_BYTES

    def __post_init__(self):
        if not re.fullmatch(r"[A-Za-z0-9_-]+", self.trace_id):
            raise ValueError("unsafe trace ID")
        if type(self.prefix_bytes) is not int or self.prefix_bytes <= 0:
            raise ValueError("prefix_bytes must be positive")
        if not re.fullmatch(r"[0-9a-f]{64}", self.sha256):
            raise ValueError("invalid SHA256")


SOURCES = {trace: Source(trace, SOURCE_ROOT+"samples/2020Mar/"+trace, digest)
           for trace, digest in (
               ("cluster052", "52428dc51aa1666949266b81dc2cab9504c3eeb68475b7e661ca735fa3a35392"),
               ("cluster017", "5f7ee16e16c74330c243accd3a5d249b48376f1b0b767cd54c904a86c279d495"))}

SOURCE_DOCUMENTS = (
    Source("twitter-readme", SOURCE_ROOT+"README.md", "855447f46959f37c69814020abb48600c3e8a21c79f9da56307e6a311bf1567c", 4727),
    Source("twitter-license", SOURCE_ROOT+"LICENSE", "9ba9550ad48438d0836ddab3da480b3b69ffa0aac7b7878b5a0039e7ab429411", 18657),
)


def verify_prefix(path: Path, source: Source) -> None:
    if path.stat().st_size != source.prefix_bytes:
        raise DataError(f"raw prefix byte length mismatch for {source.trace_id}")
    if sha256_file(path) != source.sha256:
        raise DataError(f"raw prefix SHA256 mismatch for {source.trace_id}")


def acquire_prefix(source: Source, data_dir: Path, *, offline: bool = False,
                   local_path: Path | None = None, client: httpx.Client | None = None,
                   retries: int = 2) -> Path:
    if type(retries) is not int or not 0 <= retries <= 3:
        raise ValueError("retries must be an integer in 0..3")
    target = rooted(Path(data_dir), f"raw/{source.trace_id}.prefix")
    receipt = rooted(Path(data_dir), f"raw/{source.trace_id}.acquisition.json")
    if target.exists():
        verify_prefix(target, source)
        if not receipt.exists():
            write_json(receipt, _receipt(source, "verified_local_cache"))
        metadata = json.loads(receipt.read_text(encoding="utf-8"))
        for field, expected in (("trace_id", source.trace_id), ("source_url", source.url),
                                ("raw_sha256", source.sha256), ("raw_bytes", source.prefix_bytes),
                                ("source_commit", SOURCE_COMMIT)):
            if metadata.get(field) != expected:
                raise DataError(f"cached acquisition metadata mismatch: {field}")
        return target
    if local_path is not None:
        verify_prefix(Path(local_path), source)
        def copy(stream):
            remaining, digest = source.prefix_bytes, hashlib.sha256()
            with Path(local_path).open("rb") as original:
                while remaining:
                    chunk = original.read(min(65536, remaining))
                    if not chunk:
                        raise DataError("local import truncated during copy")
                    stream.write(chunk)
                    digest.update(chunk)
                    remaining -= len(chunk)
                if original.read(1) or digest.hexdigest() != source.sha256:
                    raise DataError("local import changed during copy")
        write_atomic(target, copy)
        verify_prefix(target, source)
        write_json(receipt, _receipt(source, "local_import"))
        return target
    if offline:
        raise FileNotFoundError(f"offline input missing: raw/{source.trace_id}.prefix")
    deadline = time.monotonic()+120
    with nullcontext(client) if client is not None else httpx.Client(
            timeout=httpx.Timeout(30, connect=10), follow_redirects=True) as active:
        for attempt in range(retries+1):
            metadata = {}
            try:
                def download(stream):
                    with active.stream("GET", source.url, headers={
                            "Range": f"bytes=0-{source.prefix_bytes-1}",
                            "Accept-Encoding": "identity"}) as response:
                        response.raise_for_status()
                        if response.status_code not in (200, 206):
                            raise DataError("expected HTTP 200 or 206")
                        if response.headers.get("content-encoding", "identity").lower() != "identity":
                            raise DataError("encoded response cannot be treated as exact raw bytes")
                        if response.status_code == 206:
                            match = re.fullmatch(r"bytes 0-(\d+)/(\d+|\*)", response.headers.get("content-range", ""))
                            if (not match or int(match[1]) != source.prefix_bytes-1
                                    or (match[2] != "*" and int(match[2]) < source.prefix_bytes)):
                                raise DataError("HTTP Content-Range mismatch")
                        if "content-length" in response.headers:
                            try:
                                length = int(response.headers["content-length"])
                            except ValueError as error:
                                raise DataError("invalid HTTP Content-Length") from error
                            if (length < source.prefix_bytes or
                                    (response.status_code == 206 and length != source.prefix_bytes)):
                                raise DataError("HTTP Content-Length contradicts prefix length")
                        remaining, digest = source.prefix_bytes, hashlib.sha256()
                        for chunk in response.iter_raw(chunk_size=min(65536, source.prefix_bytes)):
                            if time.monotonic() > deadline:
                                raise TimeoutError("bounded prefix acquisition exceeded 120 seconds")
                            chunk = chunk[:remaining]
                            stream.write(chunk)
                            digest.update(chunk)
                            remaining -= len(chunk)
                            if remaining == 0:
                                break
                        if remaining:
                            raise DataError("truncated raw download")
                        if digest.hexdigest() != source.sha256:
                            raise DataError("raw download SHA256 mismatch")
                        metadata.update(http_status=response.status_code,
                                        content_range=response.headers.get("content-range"),
                                        response_url=str(response.url), etag=response.headers.get("etag"),
                                        attempt=attempt+1)
                write_atomic(target, download)
                write_json(receipt, _receipt(source, "http", **metadata))
                return target
            except (httpx.TransportError, httpx.HTTPStatusError) as error:
                if (attempt == retries or (isinstance(error, httpx.HTTPStatusError)
                                           and error.response.status_code < 500)):
                    raise
    raise RuntimeError("unreachable acquisition state")


def verify_source_documents(data_dir: Path, *, offline: bool = False) -> dict:
    documents = {}
    for source in SOURCE_DOCUMENTS:
        path = acquire_prefix(source, data_dir, offline=offline)
        text = path.read_text(encoding="utf-8", errors="strict")
        marker = "CC-BY" if source.trace_id == "twitter-readme" else "Attribution 4.0 International"
        if marker not in text:
            raise DataError("pinned documentation/license assertion missing")
        documents[source.trace_id] = dict(url=source.url, sha256=source.sha256,
                                          bytes=source.prefix_bytes, license="CC-BY-4.0")
    return documents


def _receipt(source, method, **metadata):
    return dict(trace_id=source.trace_id, source_url=source.url, source_commit=SOURCE_COMMIT,
                raw_bytes=source.prefix_bytes, raw_sha256=source.sha256, method=method,
                acquisition_date=datetime.now(timezone.utc).isoformat(), **metadata)


@dataclass(frozen=True, slots=True)
class Read:
    ts_s: str
    key: str
    value_size: int
    operation: str
    source_row: int


@dataclass
class ParsedTrace:
    source: Source
    reads: list[Read]
    canonical_sizes: dict[str, int]
    fallback_keys: set[str]
    statistics: dict


def _timestamp(value: str) -> str:
    number = Decimal(value)
    if not number.is_finite() or number < 0 or not math.isfinite(float(number)):
        raise ValueError("invalid timestamp")
    result = format(number, "f")
    if "." in result:
        result = result.rstrip("0").rstrip(".")
    return "0" if number == 0 else result


def _quantile(histogram, q):
    rank = math.ceil(sum(histogram.values())*q)
    seen = 0
    for size, count in sorted(histogram.items()):
        seen += count
        if seen >= rank:
            return size
    return None


def parse_prefix(path: Path, source: Source, *, retain_reads: int = 60000) -> ParsedTrace:
    """Verify all bytes first, then strictly scan every complete source row.

    Retain only the first requested read prefix; profile all verified prefix
    rows and select canonical sizes from GET/GETS throughout that raw prefix.
    """
    if type(retain_reads) is not int or retain_reads <= 0:
        raise ValueError("retain_reads must be positive")
    verify_prefix(Path(path), source)
    reads, sizes, frequencies = [], {}, Counter()
    operations, histogram = Counter(), Counter()
    stats = dict(total_raw_rows=0, valid_rows=0, malformed_rows=0, truncated_final_row=False,
                 truncated_final_bytes=0, positive_size_missing_count=0,
                 timestamp_inversions=0, all_operation_timestamp_inversions=0)
    last_read = last_row = minimum_read = maximum_read = None
    with Path(path).open("rb") as stream:
        for row_number, raw in enumerate(stream, 1):
            stats["total_raw_rows"] += 1
            if not raw.endswith(b"\n"):
                stats.update(truncated_final_row=True, truncated_final_bytes=len(raw))
                break
            try:
                columns = next(csv.reader([raw.decode("utf-8")], strict=True))
                if len(columns) != 7:
                    raise ValueError("expected seven CSV columns")
                timestamp, key, key_size, value_size, client, operation, ttl = columns
                timestamp = _timestamp(timestamp)
                key_size, value_size, client, ttl = int(key_size), int(value_size), int(client), int(ttl)
                if not key or key_size < 0 or client < 0 or not operation.strip():
                    raise ValueError("invalid key, size, client or operation")
                operation = operation.strip().lower()
            except (ValueError, InvalidOperation, UnicodeError, csv.Error) as error:
                raise TraceFormatError(row_number, str(error), stats) from error
            stats["valid_rows"] += 1
            current = Decimal(timestamp)
            if last_row is not None and current < last_row:
                stats["all_operation_timestamp_inversions"] += 1
            last_row = current
            operations[operation] += 1
            if operation not in ("get", "gets"):
                continue
            qualified = f"real:{source.trace_id}:{key}"
            frequencies[qualified] += 1
            histogram[value_size] += 1
            if value_size <= 0:
                stats["positive_size_missing_count"] += 1
            elif qualified not in sizes:
                sizes[qualified] = value_size
            if last_read is not None and current < last_read:
                stats["timestamp_inversions"] += 1
            last_read = current
            minimum_read = current if minimum_read is None else min(minimum_read, current)
            maximum_read = current if maximum_read is None else max(maximum_read, current)
            if len(reads) < retain_reads:
                reads.append(Read(timestamp, qualified, value_size, operation, row_number-1))
    fallback = set(frequencies)-sizes.keys()
    sizes.update({key: 1024 for key in fallback})
    n, unique = sum(frequencies.values()), len(frequencies)
    singletons = sum(count == 1 for count in frequencies.values())
    stats.update(operations=dict(sorted(operations.items())), get_count=operations["get"],
                 other_operation_counts={op: n for op, n in sorted(operations.items()) if op not in ("get", "gets")},
                 gets_count=operations["gets"], eligible_read_requests=n, unique_keys=unique,
                 singleton_keys=singletons, repeat_ratio=(n-unique)/n if n else None,
                 singleton_request_fraction=singletons/n if n else None,
                 singleton_object_fraction=singletons/unique if unique else None,
                 canonical_size_fallback_keys=len(fallback), value_size_p50=_quantile(histogram, .5),
                 value_size_p95=_quantile(histogram, .95),
                 time_span_s=float(maximum_read-minimum_read) if n else None)
    return ParsedTrace(source, reads, sizes, fallback, stats)


def base_profile(parsed: ParsedTrace, count: int) -> dict:
    if type(count) is not int or count <= 0 or len(parsed.reads) < count:
        raise DataError(f"insufficient eligible reads for requested base slice {count}")
    rows = parsed.reads[:count]
    frequencies = Counter(row.key for row in rows)
    operations = Counter(row.operation for row in rows)
    histogram = Counter(row.value_size for row in rows)
    timestamps = [Decimal(row.ts_s) for row in rows]
    singletons = sum(n == 1 for n in frequencies.values())
    return dict(reads=count, get_count=operations["get"], gets_count=operations["gets"],
                unique_keys=len(frequencies), singleton_keys=singletons,
                repeat_ratio=(count-len(frequencies))/count,
                singleton_request_fraction=singletons/count,
                singleton_object_fraction=singletons/len(frequencies),
                timestamp_inversions=sum(b < a for a, b in zip(timestamps, timestamps[1:])),
                time_span_s=float(max(timestamps)-min(timestamps)),
                value_size_p50=_quantile(histogram, .5), value_size_p95=_quantile(histogram, .95),
                positive_size_missing_count=sum(row.value_size <= 0 for row in rows),
                canonical_size_fallback_keys=len(set(frequencies).intersection(parsed.fallback_keys)),
                top_one_percent_key_traffic_fraction=sum(sorted(frequencies.values(), reverse=True)
                                                          [:math.ceil(len(frequencies)*.01)])/count)


def normalized_rows(parsed: ParsedTrace, count: int):
    base_profile(parsed, count)  # fail before emitting any partial slice
    for seq, row in enumerate(parsed.reads[:count]):
        yield dict(seq=seq, ts_s=row.ts_s, key=row.key, size_bytes=parsed.canonical_sizes[row.key])


def write_normalized(parsed: ParsedTrace, count: int, target: Path) -> str:
    def write(stream):
        import io
        wrapper = io.TextIOWrapper(stream, encoding="utf-8", newline="", write_through=True)
        try:
            writer = csv.DictWriter(wrapper, fieldnames=["seq", "ts_s", "key", "size_bytes"], lineterminator="\n")
            writer.writeheader()
            writer.writerows(normalized_rows(parsed, count))
            wrapper.flush()
        finally:
            wrapper.detach()
    return write_atomic(target, write)
