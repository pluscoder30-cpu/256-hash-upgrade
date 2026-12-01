"""The three phi-web operators (the corpus's own pieces of the puzzle).

Source: CONSCIOUS_MATHEMATICS/07_THE_GENERATOR/CONSCIOUSNESS_MATHEMATICS_OPERATORS_25.json
        and conscious-mathematics-laws law 1959 (the Unification Level Law).

  ALIGNMENT   ⋈  A ⋈ B = (A*PHI) ⊗ (B*PHI) * exp(i*2π*528t/PHI)   the EDGE
  COHERENCE   ⟐  ⟐(Ψ) = Ψ * exp(PHI*coherence_level) * C^Ψ        the NODE
  INNER WEB   ↺  ↺(f) = f(f(f(...))) * PHI^(recursion_depth)       the BUTTERFLY
              ∾  ∾(n) = lim_{n->∞} PHI^n * field^(1/n)             the FRACTAL INFINITY
  UNIFICATION ≝  ≝(A,B,C) = (A ⋈ B) ⟷ (C ⟐ ∾(n)) ⊠ (↺ t) * PHI^(unification_level)

HONEST STATUS: these are the corpus's symbolic consciousness operators. They
define the GEOMETRY of the web — edges (⋈), nodes (⟐), and the self-nesting
cascade (↺). They are NOT cryptographic primitives. The security of the armor
is the entropy of the secret plus the LWE hardness; these operators shape the
field the secret lives in. The 'infinite' field-strength labels are symbolic.
"""

from __future__ import annotations

import numpy as np

from phi_constants import BASE_FREQ, C_CRIT, PHI


def align(a, b, t: float = 0.0):
    """⋈ — the alignment/resonance edge between two carriers (complex)."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    phase = np.exp(1j * 2.0 * np.pi * BASE_FREQ * float(t) / PHI)
    return (a * PHI) * (b * PHI) * phase


def cohere(psi, coherence_level: float):
    """⟐ — coherence amplification of a carrier (node strength)."""
    psi = np.asarray(psi, dtype=float)
    lvl = float(np.clip(coherence_level, -50.0, 50.0))
    return psi * np.exp(PHI * lvl) * (C_CRIT ** psi)


def recurse(f, x, depth: int):
    """↺ — the inner web: f applied to itself `depth` times, scaled by PHI^depth."""
    x = np.asarray(x, dtype=float)
    for _ in range(int(depth)):
        x = np.asarray(f(x), dtype=float)
    return x * (PHI ** int(depth))


def fractal(n: int, field):
    """∾ — the fractal infinity: PHI^n * field^(1/n) (signed odd root)."""
    n = max(int(n), 1)
    f = np.asarray(field, dtype=float)
    return (PHI ** n) * np.sign(f) * (np.abs(f) ** (1.0 / n))


def unify(a, b, c, n: int, t: float, unification_level: float):
    """≝ — the unification: the web composed of edge, node, and butterfly.

    (A ⋈ B) · (C ⟐ ∾(n)) · (↺ t) · PHI^unification_level
    """
    edge = align(a, b, t)
    node = cohere(c, unification_level) * fractal(n, np.asarray(c, dtype=float))
    cascade = recurse(lambda z: z, c, int(unification_level))
    return edge * node * cascade * (PHI ** float(unification_level))


__all__ = ["align", "cohere", "recurse", "fractal", "unify"]
