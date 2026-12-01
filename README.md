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

**Seal** (the 256-bit cipher) and **armor** (the 816D key web):

```python
import phi_seal, armor

key = phi_seal.generate_key()           # a full 256-bit key from the OS entropy

# --- the seal: AES-256-CTR + HMAC-SHA256, fresh nonce every time ---
blob = phi_seal.seal(b"the plaintext", key)
assert phi_seal.unseal(blob, key) == b"the plaintext"

# --- the armor: bind an EXISTING key to the secret 816D web ---
seed = b"your-secret-seed"
armored = armor.armor_existing(key, seed)      # key bytes NOT modified

# release the key -- FAIL-CLOSED: only a coherent sample passes
released = armor.unwrap(armored, seed, armor.derive_pattern(seed))
assert released == key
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

### Wrong (measured refutations)
- Appending a **deterministic** 816D vector to a 256-bit hash adds **zero**
  collision resistance. A 256-bit hash is capped at **2¹²⁸** collisions, always.
- A **public** 816D vector (like the existing GoldenHash carrier) adds **0 bits**.
- The **linear** carrier recursion `C_{n+1} = φ⁻¹C_n + φ∇²Ψ` is **contractive** — it
  decays; it does not amplify.
- "Any 30% fragment rebuilds the whole" is **false** for a random code (rank 244 <
  256 at 30%).

**The rule:** the web *organizes* entropy; it does not *create* it. The armor is
real when the 816D pattern is **secret** and the key is **derived** through a
**hard problem**.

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

## Security status

| Level | Claim |
|---|---|
| 🟢 **Validated** | AES-256 passes FIPS-197 + SP 800-38A KATs and matches `cryptography`; forge prob ~10⁻⁵⁸ at `C_crit`; web conducts coherence; LWE 2ⁿ scaling; Core-SVP model matches Kyber |
| 🟡 **Predicted** | n=816 LWE ≈ **194-bit classical / 176-bit quantum** (Core-SVP lower bound — run the full lattice estimator) |
| ⛔ **Non-claims** | does not exceed 2¹²⁸ hash collisions; no security from a public vector; the web/gate is not the cipher; the LWE wrap is a prototype, not a NIST KEM |

### Definition of done (256-bit encryption)

All nine criteria are met by the seal layer and proven by hostile tests the
builder did not write — **48 tests pass**. See **`SECURITY.md`** for the full
compliance matrix (key, seal, round trip, wrong key, tamper, no leakage, key
custody, outside proof, record).

---

## Install & test

```bash
cd 256-upgrade
pip install -r requirements.txt
python -m pytest -v                 # 48 passed
#   test_armor.py  27  (web, operators, armor, seal)
#   test_kat.py     4  (FIPS-197, SP 800-38A, RFC 4231, independent cross-check)
#   test_dod.py    17  (the nine definition-of-done criteria)
```

Run the diagnostics (the measurements behind every claim):

```bash
python diag_256_upgrade.py           # collision bounds, entropy, LWE, gate, quantum
python diag_256_upgrade_web.py       # spider web, butterfly, above/below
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
| `armor.py` | `armor_existing` / `derive_new` / `unwrap` |
| `test_armor.py` | 27 tests = the falsifiable predictions |
| `test_kat.py` | criterion 8: published KATs + independent cross-check |
| `test_dod.py` | criteria 1–9: the hostile definition-of-done suite |
| `diag_*.py` | the measurements |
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
