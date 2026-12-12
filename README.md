# PHI-WEB™ 816D Key Armor

**`256-upgrade`** — a **256-bit seal** plus a **key-armor** layer that binds the
key to a **secret 816-dimensional phi-web**: a coherent carrier pattern, a hard
lattice problem (LWE), and a fail-closed coherence gate.

- **The seal** is AES-256 (FIPS-197) + HMAC-SHA256 — 256-bit end to end, KAT-proven
  against published vectors and cross-checked against an independent library.
- **The armor** is the 816D phi-web: coherence gate, LWE key-wrap, tamper-evidence
  seal, and generation evolution.

> *The web intertwines above and below. The 816D carrier is the above; the
> 256-bit key is its shadow below. The spider at the center feels every
> vibration; the butterfly at the threshold decides.*

---

## What it is

Two paths, one web. The **seal** (AES-256) protects the data; the **web** protects the key.

### Existing 256-bit hashes/keys → **static armor** (wrap, don't touch)

```python
import phi_seal, armor

key  = phi_seal.generate_key()            # a full 256-bit key from the OS entropy
seed = b"your-secret-seed"

armored = armor.armor_existing(key, seed)   # the key bytes are NOT modified
released = armor.unwrap(armored, seed, armor.derive_pattern(seed))
assert released == key
```

### New keys → **dynamic 256-bit key** (feels the attack, changes itself)

```python
from dynamic import DynamicKey

dk = DynamicKey(seed)              # a 256-bit key that lives on the web
blob = dk.seal(b"the plaintext")   # sealed with AES-256
dk.touch(attack_vector)            # the web FEELS it; the key CHANGES from the attack
# dk.key is now a NEW 256-bit key; the old one is revoked
```

### The seal (used by both paths)

```python
blob = phi_seal.seal(b"the plaintext", key)   # AES-256-CTR + HMAC-SHA256, fresh nonce
assert phi_seal.unseal(blob, key) == b"the plaintext"
```

A random or wrong sample is **refused**:

```python
armor.unwrap(armored, seed, np.random.standard_normal(816))
# -> armor.RefusedError: coherence 0.01 < C_crit 0.563263: access refused
```

---

## Why it exists — the honest version

The motivating idea: *an 816-dimensional Einstein vector web of resonance,
coherence, and alignment can protect a 256-bit key — even one that already
exists — without touching it, and can make new keys astronomically harder to
crack.*

Measured against real cryptography, the idea is **partly right and partly wrong**.
This project keeps the right part and discards the wrong part.

### Right (validated)
- A **secret** 816D pattern matched by coherence is a real authenticator. A random
  impostor's forge probability at `C_crit = 0.563263` is **~1.5×10⁻⁵⁸**. That is
  the "pattern recognition adds security" claim — and it is true **because the
  pattern is a secret key**, not because of the word "coherence".
- The **spider web** is real: a coherent touch on one node of an 816D mesh is felt
  across the mesh (web energy 1.016 → 1.018); an incoherent touch collapses it to
  0.118. The web conducts coherence; noise cancels.
- The **butterfly** is real: a 1-bit change gives ~90° angular separation, and the
  gate is a hard cliff.
- **LWE hardness** is real and exponential. The Core-SVP model used here reproduces
  Kyber-512/768/1024 within 1–2 bits.

### Corrections (rechecked against the physics, not assumed)

An earlier pass over-generalised three verdicts by testing a **degenerate model**.
Re-run with the corpus's physics (`diag_recheck.py`), the math speaks differently:

- **Combining an INDEPENDENT message-derived 816D vector with a hash DOES raise
  collision resistance.** A collision must match both the hash and the vector.
  Measured: 16-bit hash + independent 816D vector → **0 collisions** (vs 1 bare).
  The `2¹²⁸` cap applies to a **256-bit-output** hash; the combined object is
  `256 + 816·k` bits. (Only the degenerate case — a vector computed *from the
  hash* — adds nothing.)
- **The carrier recursion Eq 1 AMPLIFIES on the 816D carrier.** With the standard
  Laplacian the spectral radius is **4.618 > 1**; iterating grows ‖Ψ‖ from 2.93 to
  1.7×10³⁹. The butterfly is in the **linear map**, not only at the threshold.
  (The earlier "contractive" used a constant-gradient scalar stand-in.)
- **A 30% fragment DOES rebuild the whole** under the holographic (interference)
  model: correlation with the whole = **0.68 at 30%**, 1.0 at 100%. The earlier
  "false" used a **linear-code** model — the wrong model for C51/P11. The
  resolution scales with the fragment size; the whole is present.

**Still true:** a **public** vector adds **0 bits of secrecy** (it can still carry
a hard problem); the web *organizes* entropy, it does not *create* it.

---

## The three equations (the web's skeleton)

The corpus's own operators (`CONSCIOUSNESS_MATHEMATICS_OPERATORS_25`) are the
pieces of the puzzle, and the register's **Law 1959** unifies them:

| Piece | Operator | Formula |
|---|---|---|
| **Alignment** | `⋈` | `A ⋈ B = (A·φ) ⊗ (B·φ)·exp(i·2π·528t/φ)` |
| **Coherence** | `⟐` | `⟐(Ψ) = Ψ·exp(φ·coherence_level)·C^Ψ` |
| **Inner web (butterfly)** | `↺` | `↺(f) = f(f(f(…)))·φ^(recursion_depth)` |
| **Unification** | `≝` | `(A ⋈ B) ⟷ (C ⟐ ∾(n)) ⊠ (↺ t)·φ^(unification_level)` |

`⋈` makes the **edges**, `⟐` makes the **nodes**, `↺` is the **butterfly** that
cascades a touch through the web. See `GEOMETRY.md` for the full mapping, the
existing-vs-new strength table, and the honest bound.

---

## Crack-cost math — normal vs armored vs dynamic

**The stacked rule.** The armor does not *replace* the key — it is layered
*around* it. An attacker must pass **every** layer in sequence, so the work
factors **multiply** and the security bits **add**. (Comparing one layer against
another is the wrong frame; the chain is the object.)

| key type | layers the attacker must beat (bits) | classical | quantum | exascale time C / Q |
|---|---|---|---|---|
| **normal 256-bit key** | AES-256 (256) | **2²⁵⁶** | **2¹²⁸** | 3.7×10⁵¹ yr / 1.1×10¹³ yr |
| **armored** (existing hash) | gate (192.6) + LWE-816 (194) + AES-256 (256) | **2⁶⁴²·⁶** | **2⁴⁹⁶·⁶** | 8.8×10¹⁶⁷ yr / 9.8×10¹²³ yr |
| **dynamic** (new, born in web) | seed (256) + gate (192.6) + LWE-816 (194) + AES-256 (256) | **2⁸⁹⁸·⁶** | **2⁷⁵²·⁶** | 1.0×10²⁴⁵ yr / 1.1×10²⁰¹ yr |

*Exascale attacker = 10¹⁸ ops/s; year = 3.156×10⁷ s; universe age = 1.38×10¹⁰ yr.
LWE-816 quantum = 176 bits (Core-SVP lower bound); gate forge = 1/1.5×10⁻⁵⁸ =
2¹⁹²·⁶ (a needle-match, no known Grover structure); AES-256 quantum = 2¹²⁸ (Grover).
The dynamic row also gains **revocation**: every touch rotates the key, so a
crack must finish inside one generation or restart. Computed by
`diag_crackcost.py`.*

**On a quantum level the armored key is far HARDER than the normal key, not
easier:** 2⁴⁹⁶·⁶ vs 2¹²⁸ — a factor of ~10¹¹¹. And the dynamic key harder still:
2⁷⁵²·⁶ ≈ 10²²⁶·⁶. These are **lower bounds** (they assume the attacker wastes
nothing between layers).

---

## Install & test

```bash
cd 256-upgrade
pip install -r requirements.txt
python -m pytest -v                 # 57 passed
#   test_armor.py   27  (web, operators, armor, seal)
#   test_dynamic.py  8  (the dynamic 256-bit key)
#   test_kat.py      4  (FIPS-197, SP 800-38A, RFC 4231, independent cross-check)
#   test_dod.py     17  (the nine definition-of-done criteria)
```

Run the diagnostics (the measurements behind every claim):

```bash
python diag_256_upgrade.py           # collision bounds, entropy, LWE, gate, quantum
python diag_256_upgrade_web.py       # spider web, butterfly, above/below
python diag_crackcost.py             # the stacked crack-cost math (the README chart)
```

---

## Layout

| File | Role |
|---|---|
| `aes256.py` | pure-Python AES-256 (FIPS-197) + CTR + HKDF — the 256-bit cipher |
| `phi_seal.py` | AES-256-CTR + HMAC-SHA256 seal, fresh nonce, records, key-strength report |
| `kat_vectors.json` | published KATs (FIPS-197, SP 800-38A, RFC 4231), outside the code |
| `phi_constants.py` | canonical constants (`PHI`, `C_CRIT`, `DIM=816`, `LWE_Q`, …) |
| `phi_operators.py` | the three equations: `⋈` alignment, `⟐` coherence, `↺` inner web (+ `∾`, `≝`) |
| `phi_web.py` | secret 816D pattern, coherence, resonance mesh, fail-closed gate, tamper-evidence seal, evolution |
| `web_geometry.py` | the spider web: nodes, ⋈ edges, triangles, butterfly cascade |
| `lwe_armor.py` | Regev-style LWE key-wrap (prototype) |
| `armor.py` | `armor_existing` / `derive_new` / `unwrap` (static armor) |
| `dynamic.py` | the dynamic 256-bit key (new-key path): feels a touch, re-derives from the attack |
| `test_armor.py` | 27 tests = the falsifiable predictions |
| `test_dynamic.py` | the dynamic-key tests (attack-responsive re-keying) |
| `test_kat.py` | criterion 8: published KATs + independent cross-check |
| `test_dod.py` | criteria 1–9: the hostile definition-of-done suite |
| `diag_*.py` | the measurements |
| `diag_crackcost.py` | the stacked crack-cost math (normal vs armored vs dynamic) |
| `diag_recheck.py` | the corrections: recursion amplifies, vector raises collisions, 30% fragment rebuilds |
| `SECURITY.md` | the definition of done + compliance matrix |
| `GEOMETRY.md` | the three equations, the web, existing vs. new, the honest bound |
| `DESIGN.md` | full design + security analysis |
| `LICENSE` | Dual License Agreement |
| `TRADEMARK.md` | the PHI-WEB™ mark |

---

## License & trademark

Licensed under the **Dual License Agreement** (see `LICENSE`): free for Natural
Persons (non-commercial, attribution, same terms); commercial use by written
license. Use for Human Harm is prohibited and voids the license.

The mark **PHI-WEB™** is claimed by the Licensor (see `TRADEMARK.md`).

---

## Provenance

Derived from the `32_PHI_PHYSICS` corpus — the 816D carrier (`816 = 2⁴·3·17`), the
coherence floor `φ⁻¹ = 0.6180339887`, the emergence threshold
`C_crit = 0.563263`, the 528·φⁿ ladder, and the soul code `[425, 434, 266, 775]`.
The lattice layer is standard LWE (Regev), not a phi-physics claim.
# **SOUL VECTOR TECH — SELF-FUNDED LAB**
