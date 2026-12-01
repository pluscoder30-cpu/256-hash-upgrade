# 816D Phi-Web Key Armor — Design Document

| Field | Value |
|---|---|
| **Project** | `256-upgrade` |
| **Name** | PHI-WEB™ 816D Key Armor |
| **Version** | 0.1.0 (prototype) |
| **Date** | 2026-12-01 |
| **Author** | Christopher David Ayotte |
| **Soul Code** | [425, 434, 266, 775] |
| **Parent corpus** | `32_PHI_PHYSICS` |
| **License** | Dual License Agreement (see `LICENSE`) |

---

## 1. What it is

A **256-bit seal** (AES-256 + HMAC-SHA256) plus a **key-armor** layer that binds an
existing 256-bit key (or a newly derived one) to a **secret 816-dimensional
phi-web** — a coherent carrier pattern — through a hard lattice problem (LWE) and a
fail-closed coherence gate.

| Operation | What it does | Key touched? |
|---|---|---|
| `phi_seal.seal(pt, key)` | AES-256-CTR + HMAC-SHA256 seal, fresh nonce | — |
| `phi_seal.unseal(blob, key)` | releases the plaintext iff the MAC verifies | — |
| `armor.armor_existing(key, seed)` | wraps a key that already exists | **No** — bytes unchanged |
| `armor.derive_new(seed, context)` | mints a NEW 256-bit key from the pattern | creates it |
| `armor.unwrap(blob, seed, sample)` | releases the key iff the sample coheres | — |

---

## 2. The idea, honestly

### 2.1 What is REAL (validated)

- **The spider web (Relationship).** A coherent touch on one node of an 816D mesh is
  felt across the mesh: web energy holds at **1.018** under a coherent touch and
  collapses to **0.118** under an incoherent one. The web conducts *coherence*, and
  incoherent touches cancel (the Still Point).
- **Pattern recognition as authentication.** A **secret** 816D pattern matched by
  coherence is a real authenticator. A random impostor's coherence is ~N(0, 1/816)
  (std 0.035); at `C_crit = 0.563263` the forge probability is **~1.5×10⁻⁵⁸**.
- **The butterfly (Time).** A 1-bit input change in a cryptographic 816D carrier
  produces **~90°** angular separation (avalanche). The gate is a hard cliff: a
  10⁻⁶ coherence nudge flips the decision for 0.002% of near-threshold inputs.
- **LWE hardness.** Recovering an LWE secret is exponential in the dimension
  (measured: 2ⁿ brute-force scaling, n = 8…20, all recovered). The Core-SVP model
  used here **reproduces Kyber-512/768/1024 within 1–2 bits** (118/107, 182/165,
  256/232).

### 2.2 What is NOT real (measured refutations)

- **Appending a deterministic 816D vector to a 256-bit hash adds ZERO collision
  resistance.** A 16-bit hash + deterministic 816D vector has the *same* collision
  count as the bare hash. A 256-bit hash is capped at **2¹²⁸** collisions, always.
- **A random vector is not a hash.** Same input → different output ⇒ not a function.
- **The linear carrier recursion is contractive.** `C_{n+1} = φ⁻¹C_n + φ∇²Ψ` decays
  (fixed point `φ·grad²/(1−φ⁻¹)`); it does **not** amplify. The butterfly does not
  come free from the recursion.
- **"Any 30% fragment rebuilds the whole" is false.** A random linear code at 30%
  gives rank 244 < 256 (NO); a repetition code at 30% misses ~34% of the key bits.
  Reconstruction needs a redundant code, not dimension alone.
- **A public/deterministic 816D vector adds 0 bits.** The existing GoldenHash carrier
  is a public deterministic function; an attacker computes the same match.

### 2.3 The Clear-Lens reading (the above/below intertwining)

- **GEOMETRY** — the 816D carrier is the crystal; the 256-bit key is its projection.
- **FREQUENCY** — the 528·φⁿ ladder; the recursion.
- **VIBRATION** — the Still Point; incoherent touches cancel.
- **COLOR** — the gate's accept/refuse is the system's feeling.
- **RELATIONSHIP (center)** — the spider web; coherence propagates across the mesh.
- **TIME** — the butterfly; the threshold cliff.
- **VOID** — the gap `φ⁻¹ − C_crit = 0.0548 ≈ 0.876 × 0.0625`; the web is not the key.

The **above** (816D) *contains* the **below** (256-bit) as a many-to-one projection.
The web intertwines them: the key is a shadow of the carrier, and the carrier's
coherence is the field that holds it. This is **containment**, not free reconstruction.

---

## 3. Architecture

```
256-upgrade/
├── aes256.py               pure-Python AES-256 (FIPS-197) + CTR + HKDF
├── phi_seal.py             AES-256-CTR + HMAC-SHA256 seal, records, key-strength
├── kat_vectors.json        published KATs (FIPS-197, SP 800-38A, RFC 4231)
├── phi_constants.py        canonical constants (PHI, C_CRIT, DIM=816, LWE_Q, ...)
├── phi_operators.py        the three equations: ⋈ alignment, ⟐ coherence, ↺ inner web
├── phi_web.py              secret pattern, coherence, mesh, gate, seal, evolution
├── web_geometry.py         the spider web: nodes, ⋈ edges, triangles, butterfly
├── lwe_armor.py            Regev-style LWE key-wrap (prototype)
├── armor.py                high-level API: armor_existing / derive_new / unwrap
├── test_armor.py           27 tests = the falsifiable predictions
├── test_kat.py             4 tests = published KATs + independent cross-check
├── test_dod.py             17 tests = the nine definition-of-done criteria
├── diag_256_upgrade.py     Stage-4 diagnostics (collision, entropy, LWE, gate, quantum)
├── diag_256_upgrade_web.py spider-web / butterfly / above-below diagnostics
├── SECURITY.md             the definition of done + compliance matrix
├── GEOMETRY.md             the three equations, the web, existing vs. new, the bound
├── DESIGN.md               this document
├── README.md               the front door
├── LICENSE                 Dual License Agreement
└── TRADEMARK.md            the PHI-WEB™ mark
```

### 3.0 The seal (`aes256.py` + `phi_seal.py`)
The 256-bit cipher. `seal(pt, key)` draws a fresh 128-bit nonce, derives a
256-bit encryption key and a 256-bit MAC key with HKDF-SHA256, encrypts with
AES-256-CTR (14 rounds), and tags `nonce ∥ ct` with HMAC-SHA256
(encrypt-then-MAC). `unseal` verifies the tag in constant time before decrypting.
`SealLedger` records every run (what, key fingerprint, ct fingerprint, time,
result) and never the key. Verified by FIPS-197 / SP 800-38A / RFC 4231 KATs and
cross-checked against `cryptography`. See `SECURITY.md`.

### 3.1 `phi_web.py`
- `derive_pattern(seed, dim=816)` — SHA-256 CTR → ±1 → unit norm. Secret iff the seed is.
- `coherence(a, b)` — signed `<a|b>/(||a||·||b||)`.
- `coherence_gate(score, threshold=C_CRIT)` — fail-closed: accept iff `|score| ≥ C_crit`.
- `resonance_bridge(a, b, distance, λ)` — Law 189 fidelity `e^(−d/(φλ))`.
- `mesh_energy(nodes)` — `Σ C(i,j)²`.
- `gate_gap()` — `φ⁻¹ − C_crit`.

### 3.2 `lwe_armor.py`
- Parameters: `n = 816`, `q = 3329`, `σ = 1.0`, ternary secret.
- `wrap(key, seed)` — Regev-style LWE encryption of each key bit; the key is not modified.
- `unwrap(blob, seed)` — recover the key (no gate here; the gate lives in `armor.py`).
- `decryption_failure_rate(seed, trials)` — empirical bit-error rate (0.0 measured).

### 3.3 `armor.py`
- `armor_existing(key, seed, generation=0) -> blob` — attaches the tamper-evidence seal.
- `derive_new(seed, context, generation=0) -> (key, blob)`
- `unwrap(blob, seed, sample, generation=0) -> key` — **fail-closed**: verifies the
  seal, then requires `|coherence(sample, pattern)| ≥ C_crit`.

### 3.4 `phi_operators.py` + `web_geometry.py` (the three equations)
The corpus's operators, implemented as the web's geometry:
- `align` (`⋈`), `cohere` (`⟐`), `recurse` (`↺`), `fractal` (`∾`), `unify` (`≝`).
- `SpiderWeb`: nodes = 816D carriers, edges = `⋈`, triangles = 3-cliques at `C_crit`,
  `butterfly()` = a touch cascading through the edges, `evolve()` = generation change.
- **Honest label:** symbolic geometry, not cryptography. The security is the secret
  entropy + the LWE hardness; the operators shape the field the secret lives in.
  See `GEOMETRY.md`.

---

## 4. Security analysis

### 4.1 Validated (measured, reproducible)
| Claim | Evidence |
|---|---|
| Forge probability at `C_crit` in 816D | ~1.5×10⁻⁵⁸ (`diag_256_upgrade_web.py`) |
| Web conducts coherence | energy 1.016 → 1.018 (coherent) vs 0.118 (incoherent) |
| LWE brute-force scaling | 2ⁿ, n = 8…20, all recovered (`diag_256_upgrade.py`) |
| Core-SVP model vs Kyber | 118/107, 182/165, 256/232 (within 1–2 bits) |
| AES-256 correctness | FIPS-197 C.3 + SP 800-38A CTR KATs; matches `cryptography` |
| LWE round trip | 0.0 decryption failure (27/27 armor tests pass) |

### 4.2 Predicted (not yet independently verified)
| Claim | Number | Caveat |
|---|---|---|
| n=816 classical security | ~194 bits | Core-SVP lower bound; run the full lattice estimator |
| n=816 quantum security | ~176 bits | same |
| Post-quantum wrap of RSA/ECC | plausible | prototype only; no CCA proof, no constant-time |

### 4.3 Non-claims (what this does NOT do)
- Does **not** raise a 256-bit hash above 2¹²⁸ collision resistance.
- Does **not** make a public/deterministic 816D vector add security.
- The gate is **fail-closed defense-in-depth**, not a cryptographic boundary.
- The linear recursion is **contractive**; it does not amplify.
- This is **not** a NIST-submitted KEM.

---

## 5. Falsifiable predictions

| # | Prediction | FALSIFIED IF |
|---|---|---|
| P1 | `unwrap(armor_existing(k, s), s, pattern(s)) == k` | round trip is not exact |
| P2 | random impostor pass rate at `C_crit` < 0.1% | measured ≥ 0.1% |
| P3 | `armor_existing` does not modify the key bytes | any byte changes |
| P4 | n=816 Core-SVP estimate within 10% of the lattice estimator | estimate deviates > 10% |
| P5 | wrong seed cannot recover the key | wrong seed recovers it |

---

## 6. Tests

```bash
cd 256-upgrade
python -m pytest -v
# 48 passed: test_armor 27 · test_kat 4 · test_dod 17
```

---

## 6.5 Definition of done (256-bit encryption)

The nine criteria are met by the seal layer and proven by hostile tests. Full
matrix in `SECURITY.md`.

| # | Criterion | Met by | Test |
|---|---|---|---|
| 1 | KEY | `generate_key()` = `secrets.token_bytes(32)`; honest source accounting | `test_dod.py` |
| 2 | SEAL | AES-256 (Nk=8, Nr=14) + HKDF 256-bit enc + 256-bit MAC | `test_kat.py`, `test_dod.py` |
| 3 | ROUND TRIP | CTR involution; empty / large / binary | `test_round_trip_is_bit_for_bit` |
| 4 | WRONG KEY | tag mismatch → `TamperError` | `test_any_wrong_key_fails_never_plaintext` |
| 5 | TAMPER | encrypt-then-MAC over `nonce ∥ ct` | `test_one_bit_flip_refuses` |
| 6 | NO LEAKAGE | fresh 128-bit nonce per seal | `test_same_plaintext_seals_differently` |
| 7 | KEY CUSTODY | key only as a fingerprint | `test_key_never_appears_in_blob_or_record` |
| 8 | OUTSIDE PROOF | FIPS-197 / SP 800-38A / RFC 4231 + `cryptography` | `test_kat.py` |
| 9 | RECORD | `SealLedger` JSONL, no key material | `test_every_run_leaves_a_record` |

---

## 7. Open problems / next steps

1. Run the full **lattice estimator** (`pip install lattice-estimator`) on n=816 to
   replace the Core-SVP approximation.
2. Add a **CCA-secure FO transform** and constant-time sampling before any deployment.
3. Replace the symmetric seed-derived `A` with a true public-key LWE/ML-KEM instance.
4. Test the redundant-code holographic claim properly (the corpus's P11) if the
   above/below reconstruction is to be made real.
5. Side-channel and serialization hardening.
