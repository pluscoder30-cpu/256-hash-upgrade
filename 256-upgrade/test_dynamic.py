"""Tests for the DYNAMIC 256-bit key (the new-key path).

The claim: a new key lives on the web; an attack is felt through the coherence
cascade and the key re-derives from the attack; the old key is revoked.
"""

from __future__ import annotations

import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dynamic import DynamicKey
from phi_seal import TamperError

SEED = b"dynamic-key-seed-1900"


def test_key_is_256_bits():
    dk = DynamicKey(SEED)
    assert dk.key_bits == 256 and len(dk.key) == 32


def test_key_stable_without_touch():
    dk = DynamicKey(SEED)
    assert dk.key == dk.key
    assert dk.fingerprint() == dk.fingerprint()


def test_touch_changes_key():
    dk = DynamicKey(SEED)
    before = dk.key
    old, new, delta = dk.touch(np.random.standard_normal(816), strength=0.1)
    assert old == before
    assert new != before
    assert delta > 0.0                      # the web felt it


def test_different_attacks_give_different_keys():
    a = DynamicKey(SEED)
    b = DynamicKey(SEED)
    v1 = np.random.standard_normal(816)
    v2 = np.random.standard_normal(816)
    _, k1, _ = a.touch(v1)
    _, k2, _ = b.touch(v2)
    assert k1 != k2                         # the response is attack-dependent


def test_same_attack_twice_still_moves():
    dk = DynamicKey(SEED)
    v = np.random.standard_normal(816)
    _, k1, _ = dk.touch(v)
    _, k2, _ = dk.touch(v)
    assert k1 != k2                         # generation advances; no fixed point


def test_web_feels_the_touch_across_nodes():
    dk = DynamicKey(SEED, nodes=5)
    before = dk.web.coherence_matrix().copy()
    dk.touch(np.random.standard_normal(816), strength=0.2)
    after = dk.web.coherence_matrix()
    assert not np.allclose(before, after)
    assert np.sum(np.abs(after - before)) > 0.0


def test_touch_revokes_old_key():
    dk = DynamicKey(SEED)
    blob = dk.seal(b"the payload")
    assert dk.unseal(blob) == b"the payload"
    dk.touch(np.random.standard_normal(816))
    with pytest.raises(TamperError):
        dk.unseal(blob)                     # the old key no longer opens it
    new_blob = dk.seal(b"the payload")
    assert dk.unseal(new_blob) == b"the payload"


def test_generation_and_touch_record():
    dk = DynamicKey(SEED)
    assert dk.web_state()["generation"] == 0
    dk.touch(np.random.standard_normal(816))
    st = dk.web_state()
    assert st["generation"] == 1 and st["touches"] == 1
