import hashlib
import json

import httpx
import pytest

from cachepol.storage import canonical_json, rooted, write_atomic, write_json
from cachepol.trace import (DataError, Source, TraceFormatError, acquire_prefix, base_profile,
                            normalized_rows, parse_prefix, write_normalized)


def source_for(body, name="toy"):
    return Source(name, f"https://example.invalid/{name}", hashlib.sha256(body).hexdigest(), len(body))


def parse_body(tmp_path, body, retain=100):
    path = tmp_path/"trace.csv"
    path.write_bytes(body)
    return parse_prefix(path, source_for(body), retain_reads=retain)


def test_filtering_order_identity_canonical_sizes_and_profile(tmp_path):
    body = (b"2, a:b ,5,0,1,GET,0\n1,ignored,7,900,1,set,40\n"
            b"1, a:b ,5,77,1,gets,0\n3,b,1,-1,1,get,0\n4,b,1,0,1,get,0\n"
            b"5,new,1,9,1,touch,0\n")
    parsed = parse_body(tmp_path, body)
    assert [r.key for r in parsed.reads] == ["real:toy: a:b "]*2+["real:toy:b"]*2
    assert [r.ts_s for r in parsed.reads] == ["2", "1", "3", "4"]
    assert [r.source_row for r in parsed.reads] == [0, 2, 3, 4]
    assert parsed.canonical_sizes == {"real:toy: a:b ": 77, "real:toy:b": 1024}
    assert list(normalized_rows(parsed, 4))[0]["size_bytes"] == 77
    assert parsed.statistics["other_operation_counts"] == {"set": 1, "touch": 1}
    assert parsed.statistics["valid_rows"] == 6
    assert parsed.statistics["eligible_read_requests"] == 4
    assert parsed.statistics["timestamp_inversions"] == 1
    assert parsed.statistics["positive_size_missing_count"] == 3
    assert base_profile(parsed, 4)["repeat_ratio"] == .5
    assert base_profile(parsed, 4)["singleton_keys"] == 0


@pytest.mark.parametrize("bad", [b"bad\n", b"0,a,1,2,1,get\n", b"0,a,1,2,1,get,0,extra\n",
                                 b"nan,a,1,2,1,get,0\n", b"0,a,x,2,1,get,0\n",
                                 b"0,a,1,2,1,get,0\xff\n", b'0,"unterminated,1,2,1,get,0\n',
                                 b"0,,1,2,1,get,0\n", b"0,a,1,2,1,,0\n", b"\n"])
def test_malformed_interior_never_silently_dropped_even_after_retained_limit(tmp_path, bad):
    with pytest.raises(TraceFormatError) as caught:
        parse_body(tmp_path, b"0,a,1,2,1,get,0\n"+bad+b"2,b,1,2,1,get,0\n", retain=1)
    assert caught.value.row_number == 2 and caught.value.statistics["malformed_rows"] == 1


@pytest.mark.parametrize("tail", [b"partial", b"0,b,1,2,1,get,0", b"\xf0\x9f"])
def test_unterminated_prefix_tail_discarded_only_after_hash_validation(tmp_path, tail):
    parsed = parse_body(tmp_path, b"0,a,1,2,1,get,0\n"+tail)
    assert len(parsed.reads) == 1
    assert parsed.statistics["truncated_final_row"] is True
    assert parsed.statistics["truncated_final_bytes"] == len(tail)
    assert parsed.statistics["total_raw_rows"] == 2


def test_empty_insufficient_wrong_length_and_checksum(tmp_path):
    good = b"0,a,1,2,1,get,0\n"
    path, source = tmp_path/"prefix", source_for(good)
    for invalid in (b"", good[:-1], good+b"x", good.replace(b"a", b"b")):
        path.write_bytes(invalid)
        with pytest.raises(DataError):
            parse_prefix(path, source)
    path.write_bytes(good)
    parsed = parse_prefix(path, source)
    with pytest.raises(DataError):
        list(normalized_rows(parsed, 2))
    with pytest.raises(ValueError):
        parse_prefix(path, source, retain_reads=True)


def test_crlf_decimal_timestamps_and_quoted_key_canonical_output(tmp_path):
    parsed = parse_body(tmp_path, b'1.2300,"a,b",3,5,1,get,0\r\n1e-3,c,1,7,1,gets,0\r\n')
    target = tmp_path/"normalized.csv"
    digest = write_normalized(parsed, 2, target)
    expected = b'seq,ts_s,key,size_bytes\n0,1.23,"real:toy:a,b",5\n1,0.001,real:toy:c,7\n'
    assert target.read_bytes() == expected
    assert digest == hashlib.sha256(expected).hexdigest()
    assert write_normalized(parsed, 2, target) == digest


def test_time_span_uses_extent_even_when_final_timestamp_precedes_first(tmp_path):
    parsed = parse_body(tmp_path, b"5,a,1,2,1,get,0\n1,b,1,2,1,get,0\n")
    assert [row.ts_s for row in parsed.reads] == ["5", "1"]
    assert parsed.statistics["time_span_s"] == 4
    assert base_profile(parsed, 2)["time_span_s"] == 4


class CountingStream(httpx.SyncByteStream):
    def __init__(self, chunks):
        self.chunks, self.pulls, self.closed = chunks, 0, False

    def __iter__(self):
        for chunk in self.chunks:
            self.pulls += 1
            if isinstance(chunk, Exception):
                raise chunk
            yield chunk

    def close(self):
        self.closed = True


@pytest.mark.parametrize("status", [200, 206])
@pytest.mark.parametrize("length", [4, 65536])
def test_http_stream_bounded_and_valid_range(tmp_path, status, length):
    body = b"x"*length
    stream = CountingStream([body, b"not-to-be-read"])
    def handler(request):
        assert request.headers["range"] == f"bytes=0-{length-1}"
        assert request.headers["accept-encoding"] == "identity"
        headers = {"content-range": f"bytes 0-{length-1}/99999999"} if status == 206 else {}
        return httpx.Response(status, headers=headers, stream=stream)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        target = acquire_prefix(source_for(body), tmp_path, client=client)
    assert target.read_bytes() == body
    assert stream.pulls == 1 and stream.closed
    assert not list(tmp_path.rglob("*.tmp")) and not list(tmp_path.rglob("*.lock"))


@pytest.mark.parametrize("headers", [{}, {"content-range": "bytes 1-3/100"},
                                    {"content-range": "bytes 0-2/100"},
                                    {"content-range": "bytes 0-3/2"},
                                    {"content-range": "bytes 0-3/100", "content-length": "8"},
                                    {"content-range": "bytes 0-3/100", "content-encoding": "gzip"}])
def test_range_and_encoding_mismatch_rejected_without_output(tmp_path, headers):
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(
            206, headers=headers, stream=CountingStream([b"abcd"])))) as client:
        with pytest.raises(DataError):
            acquire_prefix(source_for(b"abcd"), tmp_path, client=client)
    assert not (tmp_path/"raw/toy.prefix").exists()
    assert not list(tmp_path.rglob("*.tmp"))


@pytest.mark.parametrize("body", [b"abc", b"abce"])
def test_short_or_checksum_mismatched_download_is_rejected(tmp_path, body):
    with httpx.Client(transport=httpx.MockTransport(lambda request: httpx.Response(
            200, stream=CountingStream([body])))) as client:
        with pytest.raises(DataError):
            acquire_prefix(source_for(b"abcd"), tmp_path, client=client)
    assert not (tmp_path/"raw/toy.prefix").exists()
    assert not list(tmp_path.rglob("*.tmp"))


def test_local_import_cache_reuse_and_offline_failure(tmp_path):
    original = tmp_path/"given.prefix"
    original.write_bytes(b"abcd")
    source, root = source_for(b"abcd"), tmp_path/"data"
    target = acquire_prefix(source, root, offline=True, local_path=original)
    assert target.read_bytes() == original.read_bytes()
    assert acquire_prefix(source, root, offline=True) == target
    with pytest.raises(FileNotFoundError):
        acquire_prefix(source, tmp_path/"missing", offline=True)
    target.write_bytes(b"abce")
    with pytest.raises(DataError):
        acquire_prefix(source, root, offline=True)


def test_corrupt_receipt_and_wrong_import_rejected(tmp_path):
    original = tmp_path/"given"
    original.write_bytes(b"wrong")
    with pytest.raises(DataError):
        acquire_prefix(source_for(b"abcd"), tmp_path/"data", local_path=original)
    original.write_bytes(b"abcd")
    target = acquire_prefix(source_for(b"abcd"), tmp_path/"data", local_path=original)
    receipt = target.with_name("toy.acquisition.json")
    metadata = json.loads(receipt.read_text(encoding="utf-8"))
    metadata["raw_sha256"] = "0"*64
    receipt.write_bytes(canonical_json(metadata))
    with pytest.raises(DataError, match="metadata"):
        acquire_prefix(source_for(b"abcd"), tmp_path/"data", offline=True)


def test_interruption_cleanup_and_bounded_retries(tmp_path):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(200, stream=CountingStream([b"a", httpx.ReadError("interrupted")]))
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        with pytest.raises(httpx.ReadError):
            acquire_prefix(source_for(b"abcd"), tmp_path, client=client, retries=2)
    assert len(calls) == 3
    assert not (tmp_path/"raw/toy.prefix").exists() and not list(tmp_path.rglob("*.tmp"))


def test_http_server_error_retry_then_success(tmp_path):
    calls = []
    def handler(request):
        calls.append(request)
        return httpx.Response(503) if len(calls) == 1 else httpx.Response(200, stream=CountingStream([b"abcd"]))
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert acquire_prefix(source_for(b"abcd"), tmp_path, client=client).read_bytes() == b"abcd"
    assert len(calls) == 2


def test_atomic_overwrite_protection_cleanup_and_path_escape(tmp_path):
    target = tmp_path/"manifest.json"
    write_json(target, {"a": 1})
    assert target.read_bytes() == b'{"a":1}\n'
    write_json(target, {"a": 1})
    with pytest.raises(FileExistsError):
        write_json(target, {"a": 2})
    assert target.read_bytes() == b'{"a":1}\n'
    def fail(stream):
        stream.write(b"partial")
        raise RuntimeError("interrupted writer")
    with pytest.raises(RuntimeError):
        write_atomic(tmp_path/"not-created", fail)
    assert not (tmp_path/"not-created").exists() and not list(tmp_path.glob("*.tmp"))
    for invalid in ("../outside", str(tmp_path.resolve())):
        with pytest.raises(ValueError):
            rooted(tmp_path, invalid)
