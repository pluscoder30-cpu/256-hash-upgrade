"""Pure-Python AES-256 (FIPS-197) + CTR + HKDF-SHA256.

Transparent, dependency-free reference cipher for the phi-web seal. It is
verified against the published FIPS-197 known-answer vectors and cross-checked
against the independent `cryptography` implementation (see test_kat.py).

This is the 256-bit end-to-end construction: a 256-bit key, the full AES-256
key schedule (Nk=8, Nr=14), and the 14 rounds. No weaker path wears the label.
"""

from __future__ import annotations

import hmac
import hashlib
import secrets

# ---------------------------------------------------------------- GF(2^8) --
def _mul(a: int, b: int) -> int:
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        hi = a & 0x80
        a = (a << 1) & 0xFF
        if hi:
            a ^= 0x1B
        b >>= 1
    return p


def _rotl8(x: int, n: int) -> int:
    return ((x << n) | (x >> (8 - n))) & 0xFF


def _build_sbox() -> list[int]:
    """S-box = multiplicative inverse in GF(2^8) + affine transform."""
    def inv(a: int) -> int:
        if a == 0:
            return 0
        r = 1
        for _ in range(254):          # a^254 = a^-1 in GF(2^8)
            r = _mul(r, a)
        return r
    out = []
    for a in range(256):
        b = inv(a)
        s = b ^ _rotl8(b, 1) ^ _rotl8(b, 2) ^ _rotl8(b, 3) ^ _rotl8(b, 4) ^ 0x63
        out.append(s)
    return out


SBOX = _build_sbox()
INV_SBOX = [0] * 256
for _i, _v in enumerate(SBOX):
    INV_SBOX[_v] = _i
RCON = [0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80, 0x1B, 0x36, 0x6C,
        0xD8, 0xAB, 0x4D]


# ------------------------------------------------------------------ cipher --
class AES256:
    """FIPS-197 AES-256 block cipher (128-bit block, 256-bit key)."""

    BLOCK = 16
    KEY = 32
    NR = 14

    def __init__(self, key: bytes):
        if len(key) != self.KEY:
            raise ValueError("AES-256 requires a 32-byte key")
        self._rk = self._expand(key)

    @property
    def key_bits(self) -> int:
        return self.KEY * 8

    def _expand(self, key: bytes) -> list[list[int]]:
        nk, nr = 8, self.NR
        w = [list(key[4 * i:4 * i + 4]) for i in range(nk)]
        for i in range(nk, 4 * (nr + 1)):
            t = list(w[i - 1])
            if i % nk == 0:
                t = t[1:] + t[:1]
                t = [SBOX[b] for b in t]
                t[0] ^= RCON[i // nk - 1]
            elif i % nk == 4:
                t = [SBOX[b] for b in t]
            w.append([w[i - nk][j] ^ t[j] for j in range(4)])
        # flatten to per-round 16-byte keys, index r+4c
        rk = []
        for r in range(nr + 1):
            for c in range(4):
                for row in range(4):
                    rk.append(w[4 * r + c][row])
        return [rk[16 * r:16 * (r + 1)] for r in range(nr + 1)]

    @staticmethod
    def _sub(s: list[int]) -> list[int]:
        return [SBOX[b] for b in s]

    @staticmethod
    def _invsub(s: list[int]) -> list[int]:
        return [INV_SBOX[b] for b in s]

    @staticmethod
    def _shift(s: list[int]) -> list[int]:
        out = [0] * 16
        for r in range(4):
            for c in range(4):
                out[r + 4 * c] = s[r + 4 * ((c + r) % 4)]
        return out

    @staticmethod
    def _invshift(s: list[int]) -> list[int]:
        out = [0] * 16
        for r in range(4):
            for c in range(4):
                out[r + 4 * c] = s[r + 4 * ((c - r) % 4)]
        return out

    @staticmethod
    def _mix(s: list[int]) -> list[int]:
        out = [0] * 16
        for c in range(4):
            a0, a1, a2, a3 = s[4 * c], s[4 * c + 1], s[4 * c + 2], s[4 * c + 3]
            out[4 * c] = _mul(a0, 2) ^ _mul(a1, 3) ^ a2 ^ a3
            out[4 * c + 1] = a0 ^ _mul(a1, 2) ^ _mul(a2, 3) ^ a3
            out[4 * c + 2] = a0 ^ a1 ^ _mul(a2, 2) ^ _mul(a3, 3)
            out[4 * c + 3] = _mul(a0, 3) ^ a1 ^ a2 ^ _mul(a3, 2)
        return out

    @staticmethod
    def _invmix(s: list[int]) -> list[int]:
        out = [0] * 16
        for c in range(4):
            a0, a1, a2, a3 = s[4 * c], s[4 * c + 1], s[4 * c + 2], s[4 * c + 3]
            out[4 * c] = _mul(a0, 14) ^ _mul(a1, 11) ^ _mul(a2, 13) ^ _mul(a3, 9)
            out[4 * c + 1] = _mul(a0, 9) ^ _mul(a1, 14) ^ _mul(a2, 11) ^ _mul(a3, 13)
            out[4 * c + 2] = _mul(a0, 13) ^ _mul(a1, 9) ^ _mul(a2, 14) ^ _mul(a3, 11)
            out[4 * c + 3] = _mul(a0, 11) ^ _mul(a1, 13) ^ _mul(a2, 9) ^ _mul(a3, 14)
        return out

    @staticmethod
    def _ark(s: list[int], rk: list[int]) -> list[int]:
        return [a ^ b for a, b in zip(s, rk)]

    def encrypt_block(self, block: bytes) -> bytes:
        if len(block) != 16:
            raise ValueError("AES block must be 16 bytes")
        s = self._ark(list(block), self._rk[0])
        for r in range(1, self.NR):
            s = self._sub(s)
            s = self._shift(s)
            s = self._mix(s)
            s = self._ark(s, self._rk[r])
        s = self._sub(s)
        s = self._shift(s)
        s = self._ark(s, self._rk[self.NR])
        return bytes(s)

    def decrypt_block(self, block: bytes) -> bytes:
        if len(block) != 16:
            raise ValueError("AES block must be 16 bytes")
        s = self._ark(list(block), self._rk[self.NR])
        for r in range(self.NR - 1, 0, -1):
            s = self._invshift(s)
            s = self._invsub(s)
            s = self._ark(s, self._rk[r])
            s = self._invmix(s)
        s = self._invshift(s)
        s = self._invsub(s)
        s = self._ark(s, self._rk[0])
        return bytes(s)


# --------------------------------------------------------------------- CTR --
def ctr_crypt(key: bytes, nonce: bytes, data: bytes) -> bytes:
    """AES-256-CTR (SP 800-38A): the counter block is the 128-bit nonce + i."""
    if len(nonce) != 16:
        raise ValueError("CTR nonce must be 16 bytes")
    aes = AES256(key)
    ctr = int.from_bytes(nonce, "big")
    out = bytearray()
    for i in range(0, len(data), 16):
        ks = aes.encrypt_block(ctr.to_bytes(16, "big"))
        chunk = data[i:i + 16]
        out += bytes(a ^ b for a, b in zip(chunk, ks))
        ctr = (ctr + 1) % (1 << 128)
    return bytes(out)


# ------------------------------------------------------------------- HKDF --
def hkdf_sha256(key: bytes, salt: bytes, info: bytes, length: int = 64) -> bytes:
    """RFC 5869 HKDF-SHA256."""
    prk = hmac.new(salt if salt else b"\x00" * 32, key, hashlib.sha256).digest()
    okm = b""
    t = b""
    i = 1
    while len(okm) < length:
        t = hmac.new(prk, t + info + bytes([i]), hashlib.sha256).digest()
        okm += t
        i += 1
    return okm[:length]


def generate_key() -> bytes:
    """A full 256-bit key from the OS entropy source."""
    return secrets.token_bytes(32)


def key_fingerprint(key: bytes) -> str:
    """A public fingerprint of the key (never the key)."""
    return hashlib.sha256(key).hexdigest()[:16]


__all__ = [
    "AES256", "SBOX", "ctr_crypt", "hkdf_sha256",
    "generate_key", "key_fingerprint",
]
