"""High-level 816D Phi-Web Key Armor API.

Three operations, honoring the above/below intertwining:
  - armor_existing : wrap a key that ALREADY exists (the key is NOT modified)
  - derive_new     : mint a NEW 256-bit key from the secret 816D pattern
  - unwrap         : fail-closed release (seal + coherence gate must pass)

The blob alone does not carry the key. The key is recovered from the LWE
ciphertext only when (1) the blob's tamper-evidence seal matches the secret
pattern and (2) the presented sample coheres with that pattern.

Generations: `generation > 0` evolves the seed first (the web changes its
digits), giving forward secrecy across generations.
"""

from __future__ import annotations

import hashlib

from phi_constants import C_CRIT, DIM, LWE_Q, LWE_SIGMA
from phi_web import (
    coherence,
    coherence_gate,
    coherence_seal,
    derive_pattern,
    evolve_seed,
    security_report,
    verify_seal,
)
from lwe_armor import LWEArmor


class RefusedError(Exception):
    """The fail-closed gate refused to release the key."""


def _seed_at(seed: bytes, generation: int) -> bytes:
    return evolve_seed(bytes(seed), int(generation)) if generation else bytes(seed)


def armor_existing(key: bytes, seed: bytes, generation: int = 0) -> dict:
    """Wrap an existing 128/192/256/512-bit key. The key bytes are untouched."""
    s = _seed_at(seed, generation)
    blob = LWEArmor().wrap(bytes(key), s)
    blob["seal"] = coherence_seal(blob, s)
    blob["generation"] = int(generation)
    return blob


def derive_new(seed: bytes, context: bytes = b"", generation: int = 0) -> tuple[bytes, dict]:
    """Mint a NEW 256-bit key from the secret pattern, then armor it."""
    key = hashlib.sha256(bytes(seed) + b"|derive|" + bytes(context)).digest()
    return key, armor_existing(key, seed, generation)


def unwrap(blob: dict, seed: bytes, sample, generation: int = 0) -> bytes:
    """Release the key iff the seal holds and the sample coheres.

    Fail-closed: a tampered blob or a random/wrong sample raises RefusedError.
    """
    s = _seed_at(seed, generation)
    if not verify_seal(blob, s):
        raise RefusedError("blob seal mismatch: the web was touched")
    score = coherence(sample, derive_pattern(s))
    if not coherence_gate(score):
        raise RefusedError(
            f"coherence {score:.6f} < C_crit {C_CRIT}: access refused"
        )
    return LWEArmor(n=int(blob["n"]), q=int(blob["q"])).unwrap(blob, s)


def armor_report() -> dict:
    """Honest security claims (validated / predicted / non-claims)."""
    return security_report()


__all__ = [
    "RefusedError",
    "armor_existing",
    "derive_new",
    "unwrap",
    "armor_report",
    "security_report",
    "C_CRIT",
    "DIM",
]
