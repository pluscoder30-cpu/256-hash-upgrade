"""LWE lattice key armor (PROTOTYPE).

A Regev-style Learning-With-Errors encryption used as a key-wrap. Honest
status: this is a PROTOTYPE, not a vetted scheme. The security estimate comes
from the Core-SVP model (see DESIGN.md): n=816, q=3329, sigma=1.0 lands between
ML-KEM-768 (NIST Level 3) and ML-KEM-1024 (NIST Level 5) on that model.

What is REAL here:
  - the hardness is the LWE problem (b = A*s + e mod q), not 'resonance';
  - the secret s is small (ternary), the noise is small, correctness holds;
  - the key is wrapped without being modified.

What is NOT claimed:
  - this is not a NIST-submitted KEM; no CCA proof, no constant-time guarantee;
  - the Core-SVP number is a lower bound, not a proof.
"""

from __future__ import annotations

import hashlib

import numpy as np

from phi_constants import DIM, LWE_Q, LWE_SECRET_SPREAD, LWE_SIGMA


def _rng_from_seed(seed: bytes, label: bytes) -> np.random.Generator:
    h = hashlib.sha256(bytes(seed) + b"|" + label).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "little"))


def _small_secret(rng: np.random.Generator, n: int) -> np.ndarray:
    """Ternary secret in {-1,0,1} (small, as in ML-KEM)."""
    return rng.integers(-LWE_SECRET_SPREAD, LWE_SECRET_SPREAD + 1,
                        size=n).astype(np.int64)


def _error(rng: np.random.Generator, size, sigma: float, q: int) -> np.ndarray:
    return np.rint(rng.normal(0.0, sigma, size=size)).astype(np.int64) % q


class LWEArmor:
    """Prototype LWE key-wrap. wrap() does not modify the key."""

    def __init__(self, n: int = DIM, q: int = LWE_Q, sigma: float = LWE_SIGMA):
        self.n = int(n)
        self.q = int(q)
        self.sigma = float(sigma)

    # -- internal derivations -------------------------------------------------
    def _public_matrix(self, seed: bytes) -> np.ndarray:
        rng = _rng_from_seed(seed, b"LWE_A")
        return rng.integers(0, self.q, size=(self.n, self.n)).astype(np.int64)

    def _secret(self, seed: bytes) -> np.ndarray:
        rng = _rng_from_seed(seed, b"LWE_s")
        return _small_secret(rng, self.n)

    @staticmethod
    def _key_bits(key: bytes):
        return [(byte >> i) & 1 for byte in key for i in range(8)]

    # -- public API -----------------------------------------------------------
    def wrap(self, key: bytes, seed: bytes) -> dict:
        """Wrap a 128/192/256/512-bit key. The key bytes are NOT modified."""
        if len(key) not in (16, 24, 32, 64):
            raise ValueError("key must be 128/192/256/512 bits")
        n, q = self.n, self.q
        rng = _rng_from_seed(seed, b"LWE_wrap")
        s = self._secret(seed)
        A = self._public_matrix(seed)
        e = _error(rng, n, self.sigma, q)
        b = (A @ s + e) % q

        cipher = []
        for m in self._key_bits(key):
            r = rng.integers(0, 2, size=n).astype(np.int64)
            e1 = _error(rng, n, self.sigma, q)
            e2 = int(_error(rng, 1, self.sigma, q)[0])
            u = (A.T @ r + e1) % q
            v = (int(b @ r) + e2 + m * (q // 2)) % q
            cipher.append((u, int(v)))
        return {"n": n, "q": q, "key_len": len(key), "cipher": cipher}

    def unwrap(self, blob: dict, seed: bytes) -> bytes:
        """Recover the key from the blob. No gate here (see armor.py)."""
        n, q = int(blob["n"]), int(blob["q"])
        s = self._secret(seed)
        bits = []
        for u, v in blob["cipher"]:
            u = np.asarray(u, dtype=np.int64)
            w = (int(v) - int(s @ u)) % q
            wc = ((w + q // 2) % q) - q // 2      # center to [-q/2, q/2)
            bits.append(1 if abs(wc) > q // 4 else 0)
        out = bytearray()
        for i in range(0, len(bits), 8):
            byte = 0
            for j, bit in enumerate(bits[i:i + 8]):
                byte |= int(bit) << j
            out.append(byte)
        return bytes(out[: int(blob["key_len"])])

    # -- measurement ----------------------------------------------------------
    def decryption_failure_rate(self, seed: bytes, trials: int = 200) -> float:
        """Empirical bit-error rate of the wrap/unwrap round trip."""
        rng = np.random.default_rng(12345)
        fails = 0
        total = 0
        for _ in range(trials):
            key = bytes(rng.integers(0, 256, size=32, dtype=np.uint8))
            blob = self.wrap(key, seed)
            rec = self.unwrap(blob, seed)
            for a, b in zip(key, rec):
                fails += bin(a ^ b).count("1")
                total += 8
        return fails / total if total else 0.0
