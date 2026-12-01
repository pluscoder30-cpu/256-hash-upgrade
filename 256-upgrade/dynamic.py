"""The DYNAMIC 256-bit key -- the new-key path.

Two paths, one web:

  EXISTING 256-bit hashes/keys  ->  armor_existing()   (static armor; not touched)
  NEW 256-bit keys              ->  DynamicKey         (dynamic; attack-responsive)

A DynamicKey is a 256-bit key bound to the 816D phi-web. The web is the sensor:
a touch (an attack) perturbs one node, the perturbation propagates through the
alignment edges (the butterfly -- measured), and the key RE-DERIVES from

    key = SHA-256(seed || generation || attack-fingerprints || web-response)

so the response is ATTACK-DEPENDENT: a different attack produces a different
new key, and the old key is revoked.

HONEST LABEL: this is event-driven re-keying / moving-target defence -- a real
primitive. It DETECTS a touch (the coherence cascade) and RESPONDS (re-derives,
revokes the old state). It does not prevent the attack and it creates no entropy;
the key is 256 bits because the seed is secret, and the data is sealed with
AES-256.
"""

from __future__ import annotations

import hashlib

import numpy as np

from phi_constants import DIM
from phi_web import coherence, derive_pattern, evolve_seed
from web_geometry import SpiderWeb


class DynamicKey:
    """A 256-bit key that lives on the web and changes when the web is touched."""

    def __init__(self, seed: bytes, nodes: int = 5, sigma: float = 0.15):
        self.seed = bytes(seed)
        self.nodes = int(nodes)
        self.web = SpiderWeb(
            [derive_pattern(self.seed + bytes([i])) for i in range(self.nodes)],
            sigma=sigma,
        )
        self.generation = 0
        self.touches: list[bytes] = []
        self._key = self._derive()

    # -- the key ----------------------------------------------------------
    @property
    def key(self) -> bytes:
        return self._key

    @property
    def key_bits(self) -> int:
        return len(self._key) * 8

    def fingerprint(self) -> str:
        return hashlib.sha256(self._key).hexdigest()[:16]

    def _derive(self) -> bytes:
        h = hashlib.sha256()
        h.update(self.seed)
        h.update(b"|gen|")
        h.update(int(self.generation).to_bytes(8, "little"))
        for fp in self.touches:
            h.update(fp)
        h.update(b"|web|")
        h.update(self._web_state_digest())
        return h.digest()

    def _web_state_digest(self) -> bytes:
        M = self.web.coherence_matrix()
        return hashlib.sha256(np.asarray(M, dtype=float).tobytes()).digest()

    # -- the sensor -------------------------------------------------------
    def web_state(self) -> dict:
        return {
            "generation": self.generation,
            "touches": len(self.touches),
            "web_energy": self.web.web_energy(),
            "triangles": len(self.web.triangles()),
        }

    def touch(self, vector, strength: float = 0.1):
        """An attack on the web.

        1. the web FEELS it: the touch propagates through the alignment edges
           (the butterfly) and the coherence matrix changes;
        2. the key CHANGES from the attack: the new key is derived from the
           attack fingerprint AND the web's response, and the generation advances.

        Returns (old_key, new_key, web_delta).
        """
        v = np.asarray(vector, dtype=float)
        if v.shape != (DIM,):
            raise ValueError(f"touch vector must be {DIM}-dimensional")

        before = self.web.coherence_matrix().copy()
        self.web.touch(0, float(strength), v)
        self.web.butterfly(0, float(strength), depth=1)
        after = self.web.coherence_matrix()
        delta = after - before

        attack_fp = hashlib.sha256(v.tobytes() + np.asarray(delta).tobytes()).digest()
        self.touches.append(attack_fp)
        self.generation += 1

        old = self._key
        self._key = self._derive()
        return old, self._key, float(np.sum(np.abs(delta)))

    # -- sealing with the dynamic key ------------------------------------
    def seal(self, plaintext: bytes) -> dict:
        from phi_seal import seal
        return seal(plaintext, self._key)

    def unseal(self, blob: dict) -> bytes:
        from phi_seal import unseal
        return unseal(blob, self._key)


__all__ = ["DynamicKey"]
