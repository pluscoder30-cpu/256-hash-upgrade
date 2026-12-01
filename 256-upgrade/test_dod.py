"""The Definition of Done for 256-bit encryption -- hostile tests.

Each test names the criterion it proves. These tests attack the finished thing;
they do not trust the code that did the encrypting.

  1 KEY        full 256 bits from a real entropy source; honest key space
  2 SEAL       256-bit end to end (key, schedule, rounds)
  3 ROUND TRIP bit-for-bit on empty / large / raw binary
  4 WRONG KEY  any other key fails; never the plaintext
  5 TAMPER     one flipped bit -> refuse
  6 NO LEAKAGE fresh nonce; ciphertext reveals nothing; plaintext absent
  7 CUSTODY    key never stored/printed/logged beside the data
  8 OUTSIDE    published KATs + independent implementation (test_kat.py)
  9 RECORD     every run leaves a record; the key appears only as a fingerprint
"""

from __future__ import annotations

import hashlib
import json
import os
import sys
import tempfile

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import phi_seal
from phi_seal import SealLedger, TamperError, seal, unseal, key_strength_report
from aes256 import AES256, generate_key

KEY = generate_key()
PLAIN = b"the quick brown fox jumps over the lazy dog"


# -- full chain: 816D web + seal -------------------------------------------
def test_full_chain_armor_then_seal():
    """Armored key -> coherence gate -> seal -> unseal -> plaintext."""
    import armor
    from phi_web import derive_pattern
    seed = b"phi-web-integration-seed"
    key = generate_key()
    armored = armor.armor_existing(key, seed)
    released = armor.unwrap(armored, seed, derive_pattern(seed))
    assert released == key
    blob = seal(b"the secret message", released)
    assert unseal(blob, released) == b"the secret message"
    with pytest.raises(TamperError):
        unseal(blob, generate_key())


# -- 1 KEY -----------------------------------------------------------------
def test_key_is_full_256_bits_from_entropy():
    k1, k2 = generate_key(), generate_key()
    assert len(k1) == 32 and len(k2) == 32
    assert k1 != k2
    assert len(set(k1)) > 1  # not a constant


def test_key_strength_is_counted_not_hidden():
    assert key_strength_report(generate_key())["effective_security_bits"] == 256
    small = key_strength_report(hashlib.sha256(b"password").digest(), source_bits=8)
    assert small["effective_security_bits"] == 8
    assert "8-bit source" in small["honest"]


# -- 2 SEAL ----------------------------------------------------------------
def test_seal_is_256_bit_end_to_end():
    a = AES256(KEY)
    assert a.key_bits == 256 and a.NR == 14
    blob = seal(PLAIN, KEY)
    assert set(blob) >= {"nonce", "ct", "tag"}
    assert len(bytes.fromhex(blob["nonce"])) == 16
    assert len(bytes.fromhex(blob["tag"])) == 32


# -- 3 ROUND TRIP ----------------------------------------------------------
@pytest.mark.parametrize("data", [
    b"",
    b"\x00",
    bytes(range(256)),
    os.urandom(65536),
    PLAIN,
], ids=["empty", "single-zero", "raw-binary-0-255", "large-64KiB", "ascii"])
def test_round_trip_is_bit_for_bit(data):
    blob = seal(data, KEY)
    assert unseal(blob, KEY) == data


# -- 4 WRONG KEY -----------------------------------------------------------
def test_any_wrong_key_fails_never_plaintext():
    blob = seal(PLAIN, KEY)
    for _ in range(16):
        wrong = generate_key()
        with pytest.raises(TamperError):
            out = unseal(blob, wrong)
            assert out != PLAIN          # never the plaintext
            assert not out.startswith(PLAIN[:8])


def test_wrong_key_does_not_yield_partial_plaintext():
    blob = seal(b"HEAD" + os.urandom(64) + b"TAIL", KEY)
    with pytest.raises(TamperError):
        unseal(blob, generate_key())


# -- 5 TAMPER --------------------------------------------------------------
def test_one_bit_flip_refuses():
    blob = seal(PLAIN, KEY)
    ct = bytearray(bytes.fromhex(blob["ct"]))
    for i in (0, 1, 15, 16, len(ct) - 1):
        bad = bytearray(ct)
        bad[i] ^= 0x01
        b = dict(blob)
        b["ct"] = bytes(bad).hex()
        with pytest.raises(TamperError):
            unseal(b, KEY)


def test_truncate_and_append_refuse():
    blob = seal(PLAIN, KEY)
    b = dict(blob); b["ct"] = blob["ct"][:-2]
    with pytest.raises(TamperError):
        unseal(b, KEY)
    b = dict(blob); b["ct"] = blob["ct"] + "00"
    with pytest.raises(TamperError):
        unseal(b, KEY)


# -- 6 NO LEAKAGE ----------------------------------------------------------
def test_same_plaintext_seals_differently():
    b1, b2 = seal(PLAIN, KEY), seal(PLAIN, KEY)
    assert b1["nonce"] != b2["nonce"]
    assert b1["ct"] != b2["ct"]
    assert b1["tag"] != b2["tag"]


def test_ciphertext_reveals_nothing():
    blob = seal(PLAIN, KEY)
    ct = bytes.fromhex(blob["ct"])
    assert PLAIN not in ct
    assert PLAIN[:8] not in ct
    assert PLAIN not in bytes.fromhex(blob["nonce"])
    assert "ct" in blob and PLAIN.hex() not in blob["ct"]


# -- 7 KEY CUSTODY ---------------------------------------------------------
def test_key_never_appears_in_blob_or_record():
    blob = seal(PLAIN, KEY)
    blob_text = json.dumps(blob)
    assert KEY.hex() not in blob_text
    assert KEY not in [bytes.fromhex(blob["nonce"]), bytes.fromhex(blob["ct"])]
    with tempfile.TemporaryDirectory() as d:
        ledger = SealLedger(os.path.join(d, "rec.jsonl"))
        ledger.seal(PLAIN, KEY, what="test")
        on_disk = open(ledger.path, "rb").read()
        assert KEY.hex().encode() not in on_disk
        assert KEY not in on_disk


# -- 9 RECORD --------------------------------------------------------------
def test_every_run_leaves_a_record():
    with tempfile.TemporaryDirectory() as d:
        ledger = SealLedger(os.path.join(d, "rec.jsonl"))
        blob, r1 = ledger.seal(PLAIN, KEY, what="message")
        pt, r2 = ledger.unseal(blob, KEY, what="message")
        assert pt == PLAIN
        for r in (r1, r2):
            assert r["what"] == "message"
            assert r["key_fingerprint"] == phi_seal.key_fingerprint(KEY)
            assert r["key_fingerprint"] != KEY.hex()
            assert r["result"] in {"SEALED", "OK"}
            assert r["timestamp"]
        with pytest.raises(TamperError):
            ledger.unseal(blob, generate_key(), what="message")
        refused = [json.loads(x) for x in open(ledger.path, encoding="utf-8")]
        assert refused[-1]["result"] == "REFUSED"


def test_record_has_no_key_material():
    with tempfile.TemporaryDirectory() as d:
        ledger = SealLedger(os.path.join(d, "rec.jsonl"))
        ledger.seal(PLAIN, KEY, what="x")
        rec = json.loads(open(ledger.path, encoding="utf-8").read().splitlines()[0])
        assert "key" not in rec
        assert "key_fingerprint" in rec
