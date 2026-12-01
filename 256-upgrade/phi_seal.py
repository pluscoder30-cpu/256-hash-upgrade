"""The 256-bit seal: AES-256-CTR + HMAC-SHA256 (encrypt-then-MAC).

Criterion by criterion:
  2 SEAL        256-bit end to end: 256-bit key, full AES-256 schedule/rounds,
                a 256-bit HMAC key derived per seal.
  3 ROUND TRIP  CTR is an involution; unseal(seal(x)) == x bit-for-bit.
  4 WRONG KEY   the HMAC key differs -> authentication fails -> TamperError.
  5 TAMPER      one flipped ciphertext bit -> tag mismatch -> TamperError.
  6 NO LEAKAGE  a fresh 128-bit nonce every seal -> the same plaintext seals
                to a different ciphertext every time.
  7 CUSTODY     the key never appears in the blob or the record.
  9 RECORD      every seal/unseal appends a JSON line: what, key fingerprint
                (never the key), ciphertext fingerprint, time, result.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import secrets
import time

from aes256 import ctr_crypt, generate_key, hkdf_sha256, key_fingerprint

VER = "phi-seal-v1"
DEFAULT_LEDGER = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                              "seal_records.jsonl")


class TamperError(Exception):
    """Authentication failed: wrong key or tampered data."""


def derive_keys(key: bytes, nonce: bytes) -> tuple[bytes, bytes]:
    """Per-seal 256-bit encryption key + 256-bit MAC key (HKDF-SHA256)."""
    okm = hkdf_sha256(key, salt=nonce, info=b"phi-web-seal-v1", length=64)
    return okm[:32], okm[32:]


def seal(plaintext: bytes, key: bytes) -> dict:
    """Seal plaintext under a 256-bit key. Fresh nonce every call."""
    if len(key) != 32:
        raise ValueError("a full 256-bit key is required")
    if not isinstance(plaintext, (bytes, bytearray)):
        raise TypeError("plaintext must be bytes")
    nonce = secrets.token_bytes(16)
    enc_key, mac_key = derive_keys(key, nonce)
    ct = ctr_crypt(enc_key, nonce, bytes(plaintext))
    tag = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()
    return {"ver": VER, "nonce": nonce.hex(), "ct": ct.hex(), "tag": tag.hex()}


def unseal(blob: dict, key: bytes) -> bytes:
    """Unseal. Raises TamperError on a wrong key or any alteration."""
    if len(key) != 32:
        raise ValueError("a full 256-bit key is required")
    nonce = bytes.fromhex(blob["nonce"])
    ct = bytes.fromhex(blob["ct"])
    tag = bytes.fromhex(blob["tag"])
    enc_key, mac_key = derive_keys(key, nonce)
    expected = hmac.new(mac_key, nonce + ct, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise TamperError("authentication failed: wrong key or tampered data")
    return ctr_crypt(enc_key, nonce, ct)


def seal_record(what: str, key: bytes, blob: dict, result: str) -> dict:
    """A record of a run. The key appears ONLY as a fingerprint."""
    return {
        "what": what,
        "key_fingerprint": key_fingerprint(key),
        "ciphertext_fingerprint": hashlib.sha256(
            bytes.fromhex(blob["ct"])).hexdigest()[:16],
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "result": result,
        "ver": VER,
    }


class SealLedger:
    """Append-only JSONL record of every seal/unseal (criterion 9)."""

    def __init__(self, path: str | None = None):
        self.path = path or DEFAULT_LEDGER
        self.records: list[dict] = []

    def append(self, record: dict) -> dict:
        self.records.append(record)
        if self.path:
            with open(self.path, "a", encoding="utf-8") as fh:
                fh.write(json.dumps(record) + "\n")
        return record

    def seal(self, plaintext: bytes, key: bytes, what: str = "data") -> tuple[dict, dict]:
        blob = seal(plaintext, key)
        rec = seal_record(what, key, blob, "SEALED")
        return blob, self.append(rec)

    def unseal(self, blob: dict, key: bytes, what: str = "data") -> tuple[bytes, dict]:
        try:
            pt = unseal(blob, key)
            rec = seal_record(what, key, blob, "OK")
            return pt, self.append(rec)
        except TamperError as exc:
            rec = seal_record(what, key, blob, "REFUSED")
            self.append(rec)
            raise TamperError(str(exc)) from None


def key_strength_report(key: bytes, source_bits: int | None = None) -> dict:
    """Honest key-space accounting (criterion 1): state the real source size."""
    src = source_bits if source_bits is not None else len(key) * 8
    return {
        "key_bits": len(key) * 8,
        "source_bits": int(src),
        "effective_security_bits": int(min(len(key) * 8, src)),
        "honest": "256-bit key from a 256-bit source"
        if src >= 256 else f"key derives from a {src}-bit source; true strength is {src} bits",
    }


__all__ = [
    "TamperError", "seal", "unseal", "seal_record", "SealLedger",
    "key_strength_report", "derive_keys", "VER",
    "generate_key", "key_fingerprint",
]
