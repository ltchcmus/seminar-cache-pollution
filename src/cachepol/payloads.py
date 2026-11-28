"""Shared deterministic immutable payload construction, extracted unchanged in S3."""
import hashlib


def payload_for_key(key: str, size_bytes: int = 1024) -> bytes:
    if not isinstance(key, str) or type(size_bytes) is not int or size_bytes <= 0:
        raise ValueError("payload needs a string key and positive integer size")
    digest = hashlib.sha256(key.encode("utf-8")).digest()
    return (digest*((size_bytes+len(digest)-1)//len(digest)))[:size_bytes]
