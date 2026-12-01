"""Tests for the 816D Phi-Web Key Armor.

Run:
    cd 256-upgrade
    python -m pytest test_armor.py -v

These tests are the falsifiable predictions of DESIGN.md. Each one names the
condition that would FALSIFY the corresponding claim.
"""

from __future__ import annotations

import hashlib
import os
import sys

import numpy as np
import pytest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import armor
from phi_constants import C_CRIT, DIM, LWE_Q
from phi_web import (
    coherence,
    coherence_gate,
    coherence_seal,
    derive_pattern,
    evolve_seed,
    gate_gap,
    mesh_energy,
    resonance_bridge,
    security_report,
    verify_seal,
)
from lwe_armor import LWEArmor
from phi_operators import align, cohere, fractal, recurse, unify
from web_geometry import SpiderWeb

SEED = b"phi-web-test-seed-1900"
KEY = hashlib.sha256(b"an existing 256-bit key").digest()


# --- the web ----------------------------------------------------------------
def test_pattern_is_deterministic():
    assert np.allclose(derive_pattern(SEED), derive_pattern(SEED))


def test_pattern_is_seed_dependent():
    assert not np.allclose(derive_pattern(b"seed-a"), derive_pattern(b"seed-b"))


def test_coherence_is_unit_for_self():
    p = derive_pattern(SEED)
    assert abs(coherence(p, p) - 1.0) < 1e-9


def test_gate_accepts_and_refuses():
    assert coherence_gate(0.9) is True
    assert coherence_gate(0.1) is False
    assert coherence_gate(C_CRIT) is True


def test_gate_gap_is_the_void():
    assert 0.04 < gate_gap() < 0.07


def test_resonance_bridge_decays_with_distance():
    p = derive_pattern(SEED)
    near = resonance_bridge(p, p, distance=0.0)
    far = resonance_bridge(p, p, distance=10.0)
    assert near == 1.0
    assert far < near


# --- the armor --------------------------------------------------------------
def test_round_trip_recovers_exact_key():
    blob = armor.armor_existing(KEY, SEED)
    assert armor.unwrap(blob, SEED, derive_pattern(SEED)) == KEY


def test_key_is_not_modified():
    key = bytearray(KEY)
    before = bytes(key)
    armor.armor_existing(bytes(key), SEED)
    assert bytes(key) == before


def test_derive_new_is_256_bits():
    key, blob = armor.derive_new(SEED, b"context")
    assert len(key) == 32
    assert armor.unwrap(blob, SEED, derive_pattern(SEED)) == key


def test_fail_closed_on_random_sample():
    blob = armor.armor_existing(KEY, SEED)
    with pytest.raises(armor.RefusedError):
        armor.unwrap(blob, SEED, np.random.standard_normal(DIM))


def test_fail_closed_on_wrong_seed():
    """The wrong seed's pattern does not match the correct sample -> refused."""
    blob = armor.armor_existing(KEY, SEED)
    with pytest.raises(armor.RefusedError):
        armor.unwrap(blob, b"wrong-seed", derive_pattern(SEED))


def test_wrong_seed_cannot_decrypt_even_if_gate_bypassed():
    blob = armor.armor_existing(KEY, SEED)
    recovered = LWEArmor().unwrap(blob, b"wrong-seed")
    assert recovered != KEY


def test_forge_rate_is_negligible():
    """FALSIFIED IF a random impostor passes the gate more than 0.1% of the time."""
    pattern = derive_pattern(SEED)
    impostors = np.random.standard_normal((20000, DIM))
    impostors /= np.linalg.norm(impostors, axis=1, keepdims=True)
    scores = np.abs(impostors @ pattern)
    assert float(np.mean(scores >= C_CRIT)) < 1e-3


def test_decryption_is_exact():
    """FALSIFIED IF any bit errors occur in the LWE round trip."""
    a = LWEArmor()
    assert a.decryption_failure_rate(SEED, trials=5) == 0.0


def test_blob_does_not_contain_the_key():
    blob = armor.armor_existing(KEY, SEED)
    assert KEY not in [u.tobytes() for u, _ in blob["cipher"]]
    assert str(KEY.hex()) not in str(blob)


# --- the honest report ------------------------------------------------------
def test_security_report_labels_claims():
    r = security_report()
    assert set(["validated", "predicted", "non_claims"]).issubset(r.keys())
    assert any("2^128" in s for s in r["non_claims"])


def test_lwe_parameters_are_the_design_point():
    a = LWEArmor()
    assert a.n == DIM and a.q == LWE_Q


# --- tamper-evidence + evolution ----------------------------------------
def test_tamper_evidence():
    """FALSIFIED IF a flipped ciphertext bit still opens the gate."""
    blob = armor.armor_existing(KEY, SEED)
    u, v = blob["cipher"][0]
    blob["cipher"][0] = (u.copy(), v ^ 1)
    with pytest.raises(armor.RefusedError):
        armor.unwrap(blob, SEED, derive_pattern(SEED))


def test_seal_is_deterministic():
    assert armor.armor_existing(KEY, SEED)["seal"] == armor.armor_existing(KEY, SEED)["seal"]


def test_evolution_changes_the_seed():
    assert evolve_seed(SEED, 0) != evolve_seed(SEED, 1)


def test_generation_armor_round_trip():
    key, blob = armor.derive_new(SEED, b"ctx", generation=1)
    assert blob["generation"] == 1
    sample = derive_pattern(evolve_seed(SEED, 1))
    assert armor.unwrap(blob, SEED, sample, generation=1) == key
    with pytest.raises(armor.RefusedError):
        armor.unwrap(blob, SEED, derive_pattern(SEED), generation=0)


# --- the three operators + the web --------------------------------------
def test_align_operator_is_finite():
    e = align(derive_pattern(b"a"), derive_pattern(b"b"))
    assert e.shape == (DIM,) and np.all(np.isfinite(e))


def test_cohere_operator_is_finite():
    assert np.all(np.isfinite(cohere(derive_pattern(SEED), 0.5)))


def test_recurse_operator_nests():
    out = recurse(lambda z: z * 0.5, derive_pattern(SEED), 3)
    assert np.linalg.norm(out) < np.linalg.norm(derive_pattern(SEED))


def test_unify_operator_is_finite():
    out = unify(derive_pattern(b"a"), derive_pattern(b"b"), derive_pattern(b"c"), 4, 0.0, 2.0)
    assert np.all(np.isfinite(out))


def test_web_butterfly_cascades():
    """FALSIFIED IF a touch on one node leaves the other nodes unchanged."""
    web = SpiderWeb([b"n0", b"n1", b"n2", b"n3"])
    assert web.triangles(), "a coherent web must form triangles"
    changed = web.butterfly(0, 0.1, depth=3)
    assert len(changed) == 4
    assert max(changed) > 1.0          # the touch cascaded measurably (degrees)
    assert np.isfinite(web.web_energy())


def test_web_evolve_changes_nodes():
    web = SpiderWeb([b"a", b"b"])
    before = web.nodes[0].copy()
    web.evolve(1)
    assert not np.allclose(before, web.nodes[0])
