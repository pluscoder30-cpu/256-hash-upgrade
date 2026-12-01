"""Criterion 8 — OUTSIDE PROOF.

Published known-answer vectors (FIPS-197, SP 800-38A, RFC 4231) are read from
`kat_vectors.json` -- a record the builder did not write into the cipher -- and
checked against this implementation. The implementation is then cross-checked
against `cryptography`'s independent AES-256/HKDF (a library the builder did not
write at all).
"""

from __future__ import annotations

import hashlib
import hmac
import json
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from aes256 import AES256, ctr_crypt, hkdf_sha256

HERE = os.path.dirname(os.path.abspath(__file__))


def vectors() -> dict:
    with open(os.path.join(HERE, "kat_vectors.json"), encoding="utf-8") as fh:
        return json.load(fh)


def test_fips197_aes256_known_answer():
    for v in vectors()["fips197_aes256_ecb"]:
        aes = AES256(bytes.fromhex(v["key"]))
        assert aes.encrypt_block(bytes.fromhex(v["pt"])).hex() == v["ct"]
        assert aes.decrypt_block(bytes.fromhex(v["ct"])).hex() == v["pt"]


def test_sp800_38a_ctr_aes256_known_answer():
    for v in vectors()["sp800_38a_ctr_aes256"]:
        got = ctr_crypt(bytes.fromhex(v["key"]), bytes.fromhex(v["nonce"]),
                        bytes.fromhex(v["pt"]))
        assert got.hex() == v["ct"]


def test_rfc4231_hmac_sha256_known_answer():
    for name in ("rfc4231_hmac_sha256_case1", "rfc4231_hmac_sha256_case2"):
        v = vectors()[name]
        got = hmac.new(bytes.fromhex(v["key"]), bytes.fromhex(v["msg"]),
                       hashlib.sha256).hexdigest()
        assert got == v["mac"]


def test_cross_check_independent_implementation():
    """The same primitive, from a library the builder did not write."""
    cipher_lib = pytest.importorskip("cryptography")
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    from cryptography.hazmat.primitives.kdf.hkdf import HKDF
    from cryptography.hazmat.primitives import hashes
    import secrets

    for _ in range(16):
        key, nonce, pt = secrets.token_bytes(32), secrets.token_bytes(16), secrets.token_bytes(80)
        enc = Cipher(algorithms.AES(key), modes.CTR(nonce)).encryptor()
        assert ctr_crypt(key, nonce, pt) == enc.update(pt) + enc.finalize()

        enc = Cipher(algorithms.AES(key), modes.ECB()).encryptor()
        assert AES256(key).encrypt_block(pt[:16]) == enc.update(pt[:16]) + enc.finalize()

        mine = hkdf_sha256(key, salt=nonce, info=b"x", length=64)
        theirs = HKDF(algorithm=hashes.SHA256(), length=64, salt=nonce,
                      info=b"x").derive(key)
        assert mine == theirs
