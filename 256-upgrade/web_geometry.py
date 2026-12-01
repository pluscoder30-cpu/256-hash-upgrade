"""The spider-web geometry: nodes, alignment edges, coherence, butterfly cascade.

The web is the graph the three operators generate:
  nodes  = 816D carriers (the secret patterns),
  edges  = ⋈ alignment bridges between nodes,
  energy = Σ C(i,j)^2 (the web's coherence),
  touch  = a perturbation at one node,
  butterfly = the touch recursing through the edges so every node changes.

HONEST STATUS: this is the field geometry, not a cipher. The 'self-defence' is
real as DETECTION (a touch changes the web measurably) and EVOLUTION (the web
can re-derive its nodes per generation). It is not a substitute for the hard
problem; it is the living shape the hard problem protects.
"""

from __future__ import annotations

import numpy as np

from phi_constants import C_CRIT, DIM, PHI
from phi_web import coherence, derive_pattern
from phi_operators import align


class SpiderWeb:
    """A mesh of 816D carriers joined by alignment (⋈) bridges."""

    def __init__(self, seeds, anchor=None, sigma: float = 0.15):
        self.seeds = [bytes(s) for s in seeds]
        self.anchor = (derive_pattern(b"phi-web-anchor") if anchor is None
                       else np.asarray(anchor, dtype=float))
        self.sigma = float(sigma)
        self.nodes = self._build(self.seeds, 0)
        self.generations = [0] * len(self.nodes)

    def _build(self, seeds, generation: int):
        from phi_web import evolve_seed
        nodes = []
        for s in seeds:
            s = evolve_seed(s, generation) if generation else s
            x = self.anchor + self.sigma * derive_pattern(s)
            n = np.linalg.norm(x)
            nodes.append(x / n if n > 0 else self.anchor.copy())
        return nodes

    # -- geometry ----------------------------------------------------------
    def coherence_matrix(self) -> np.ndarray:
        n = len(self.nodes)
        M = np.zeros((n, n))
        for i in range(n):
            for j in range(n):
                M[i, j] = coherence(self.nodes[i], self.nodes[j])
        return M

    def edge(self, i: int, j: int, t: float = 0.0):
        """The ⋈ alignment bridge between node i and node j."""
        return align(self.nodes[i], self.nodes[j], t)

    def web_energy(self) -> float:
        M = self.coherence_matrix()
        return float(np.sum(M ** 2))

    def triangles(self, threshold: float = C_CRIT):
        """3-cliques where every pairwise coherence clears the threshold."""
        M = self.coherence_matrix()
        n = len(self.nodes)
        out = []
        for i in range(n):
            for j in range(i + 1, n):
                for k in range(j + 1, n):
                    if (abs(M[i, j]) >= threshold and abs(M[i, k]) >= threshold
                            and abs(M[j, k]) >= threshold):
                        out.append((i, j, k))
        return out

    # -- the butterfly -----------------------------------------------------
    def touch(self, index: int, delta: float, direction=None):
        """Perturb one node. The web's coherence changes immediately."""
        d = (np.random.standard_normal(DIM) if direction is None
             else np.asarray(direction, dtype=float))
        x = self.nodes[index] + float(delta) * d
        n = np.linalg.norm(x)
        if n > 0:
            self.nodes[index] = x / n

    def butterfly(self, index: int, delta: float, depth: int):
        """The butterfly: a touch recurses through the alignment edges.

        Each step moves every node toward the coherence-weighted sum of its
        neighbours (the web conducts coherence), so a local touch cascades and
        every node changes its digits. Returns the per-node angular change.
        """
        before = [n.copy() for n in self.nodes]
        for _ in range(int(depth)):
            M = self.coherence_matrix()
            stack = np.array(self.nodes)
            pull = M @ stack
            new = []
            for i in range(len(self.nodes)):
                x = self.nodes[i] + float(delta) * pull[i]
                n = np.linalg.norm(x)
                new.append(x / n if n > 0 else self.nodes[i])
            self.nodes = new
        changed = []
        for b, a in zip(before, self.nodes):
            d = float(np.clip(np.dot(b, a), -1.0, 1.0))
            changed.append(float(np.degrees(np.arccos(d))))
        return changed

    # -- evolution ---------------------------------------------------------
    def evolve(self, generation: int):
        """The web changes its digits: every node re-derives at a new generation."""
        self.nodes = self._build(self.seeds, int(generation))
        self.generations = [int(generation)] * len(self.nodes)


__all__ = ["SpiderWeb"]
