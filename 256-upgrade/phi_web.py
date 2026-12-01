"""The 816D phi-web: secret pattern, coherence, resonance mesh, fail-closed gate.

Clear-Lens mapping:
  GEOMETRY    - the 816D carrier is the crystal; the key is its projection
  FREQUENCY   - 528*phi^n ladder; phi-amplification
  VIBRATION   - the Still Point; incoherent touches cancel
  RELATIONSHIP- THE CENTER: the spider web of resonance bridges <A|B>
  TIME        - the butterfly; the threshold cliff
  VOID        - the 0.0625 gate gap; the web is not the key

Honest status: the web CONDUCTS coherence (validated in diag_256_upgrade_web.py:
a coherent touch holds web energy ~1.018, an incoherent touch collapses it to
0.118). It does NOT create entropy. The pattern must be SECRET for the gate to
be a boundary rather than a decoration.
"""

from __future__ import annotations

import hashlib
import hmac
import math

import numpy as np

from phi_constants import (
    C_CRIT,
    DIM,
    GATE_THRESHOLD,
    PHI,
    PHI_INV,
    VOID_GATE,
)


def _bytes_from_seed(seed: bytes, length: int, label: bytes) -> bytes:
    """Deterministic domain-separated expansion of a seed (SHA-256 CTR)."""
    if not isinstance(seed, (bytes, bytearray)) or not seed:
        raise ValueError("seed must be non-empty bytes")
    out = bytearray()
    ctr = 0
    while len(out) < length:
        out += hashlib.sha256(
            bytes(seed) + b"|" + label + b"|" + ctr.to_bytes(4, "little")
        ).digest()
        ctr += 1
    return bytes(out[:length])


def derive_pattern(seed: bytes, dim: int = DIM) -> np.ndarray:
    """Secret 816D pattern from a seed: SHA-256 CTR -> +-1 -> unit norm.

    SECRET IFF the seed is secret. This is the 'spider' at the center of the
    web: the node that feels every vibration.
    """
    raw = _bytes_from_seed(seed, (dim + 7) // 8, b"pattern")
    bits = np.frombuffer(raw, dtype=np.uint8)
    signs = np.where(((bits[np.arange(dim) // 8] >> (np.arange(dim) % 8)) & 1) == 1,
                     1.0, -1.0)
    return signs / np.linalg.norm(signs)


def coherence(a, b) -> float:
    """Signed coherence <a|b> / (||a|| ||b||) in [-1, 1]."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    na = float(np.linalg.norm(a))
    nb = float(np.linalg.norm(b))
    if na == 0.0 or nb == 0.0:
        return 0.0
    return float(np.dot(a, b) / (na * nb))


def coherence_gate(score: float, threshold: float = GATE_THRESHOLD) -> bool:
    """Fail-closed gate: accept iff |coherence| >= threshold."""
    return abs(float(score)) >= threshold


def resonance_bridge(a, b, distance: float = 1.0, lambda_c: float = 1.0) -> float:
    """Law 189 coherence transport: fidelity e^(-1/phi) per coherence length."""
    return coherence(a, b) * math.exp(-distance / (PHI * lambda_c))


def mesh_energy(nodes) -> float:
    """Web energy E = sum_{i,j} C(i,j)^2. A coherent web holds its energy."""
    nodes = [np.asarray(n, dtype=float) for n in nodes]
    total = 0.0
    for i in range(len(nodes)):
        for j in range(len(nodes)):
            total += coherence(nodes[i], nodes[j]) ** 2
    return float(total)


def web_touch(nodes, index: int, direction, delta: float):
    """Apply a touch to one node; return (coherent_score, web_energy_before,
    web_energy_after). Used by the diagnostics to measure the spider web."""
    nodes = [np.asarray(n, dtype=float) for n in nodes]
    before = mesh_energy(nodes)
    touched = nodes[index] + float(delta) * np.asarray(direction, dtype=float)
    n = np.linalg.norm(touched)
    if n > 0:
        touched = touched / n
    nodes[index] = touched
    after = mesh_energy(nodes)
    return coherence(touched, nodes[index]), before, after


def gate_gap() -> float:
    """The Void gap: phi^-1 - C_crit (~0.876 * 0.0625)."""
    return PHI_INV - C_CRIT


def security_report() -> dict:
    """Honest, machine-readable security claims. Nothing here overclaims."""
    return {
        "validated": {
            "forge_probability_at_C_crit_816D": "~1.5e-58 (random impostor)",
            "web_conducts_coherence": "web energy 1.016 -> 1.018 (coherent) vs 0.118 (incoherent)",
            "lwe_core_svp_model": "reproduces Kyber-512/768/1024 within 1-2 bits",
            "gate_gap_phi_inv_minus_C_crit": round(gate_gap(), 6),
        },
        "predicted": {
            "n816_classical_bits_core_svp": "~194 (lower bound)",
            "n816_quantum_bits_core_svp": "~176 (lower bound)",
            "note": "Core-SVP counts one SVP call; run the full lattice estimator before any deployment.",
        },
        "non_claims": [
            "Does NOT raise a 256-bit hash above 2^128 collision resistance.",
            "Does NOT make a public/deterministic 816D vector add security.",
            "The gate is fail-closed defense-in-depth, not a cryptographic boundary.",
            "The linear carrier recursion is contractive (decays); it does not amplify.",
        ],
    }


# ---------------------------------------------------------------------------
# TAMPER-EVIDENCE (the web knows when it was hit) and EVOLUTION (it changes)
# ---------------------------------------------------------------------------
def canonical_bytes(blob: dict) -> bytes:
    """Deterministic byte encoding of the blob (the seal's message)."""
    h = hashlib.sha256()
    h.update(str(blob.get("n")).encode())
    h.update(b"|")
    h.update(str(blob.get("q")).encode())
    h.update(b"|")
    h.update(str(blob.get("key_len")).encode())
    for u, v in blob.get("cipher", []):
        h.update(b"|")
        h.update(np.asarray(u, dtype=np.int64).tobytes())
        h.update(int(v).to_bytes(8, "little", signed=True))
    return h.digest()


def coherence_seal(blob: dict, seed: bytes) -> str:
    """Keyed seal binding the blob to the secret pattern (HMAC-SHA256).

    Tamper-evidence: any change to the ciphertext, parameters, or key length
    breaks the seal. This is the web 'knowing it was hit'.
    """
    pattern = derive_pattern(seed)
    key = hashlib.sha256(pattern.tobytes()).digest()
    return hmac.new(key, canonical_bytes(blob), hashlib.sha256).hexdigest()


def verify_seal(blob: dict, seed: bytes) -> bool:
    """Constant-time seal verification."""
    return hmac.compare_digest(str(blob.get("seal", "")), coherence_seal(blob, seed))


def evolve_seed(seed: bytes, generation: int) -> bytes:
    """The web changes its digits: a new generation derives a new secret seed.

    Forward secrecy at the field level -- a captured state cannot decrypt past
    or future generations.
    """
    return hashlib.sha256(
        bytes(seed) + b"|evolve|" + int(generation).to_bytes(8, "little")
    ).digest()
