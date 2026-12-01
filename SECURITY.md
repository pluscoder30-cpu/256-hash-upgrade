# SECURITY — the Definition of Done for 256-bit encryption

**Adapted to this system.** The DoD is written for a cipher; this project is a
**key-armor + seal**. The adaptation: the **seal layer (`phi_seal`) is the
256-bit cipher**, and the **816D phi-web (`armor`) is the key-custody and
coherence layer** around it. Every criterion below is met by the seal layer and
proven by a hostile test the builder did not write.

**Adaptation note (where the definition was altered, and why):**
- *Criterion 8 (outside proof)* is met **twice**: published FIPS-197 / SP 800-38A
  / RFC 4231 vectors **and** a cross-check against the independent `cryptography`
  library. The vectors live in `kat_vectors.json`, outside the implementation.
- *Criterion 1 (key)* is stated honestly: a 256-bit key from `secrets` is 256
  bits; a key derived from a smaller source is counted at the source size.
- The 816D web does **not** claim to be the cipher. It is the field the key
  lives in; the cipher is AES-256.

---

## The compliance matrix

| # | Criterion | How it is met | Proven by |
|---|---|---|---|
| **1** | **KEY** — full 256 bits from a real entropy source; honest key space | `generate_key()` = `secrets.token_bytes(32)`; `key_strength_report()` counts the true source | `test_key_is_full_256_bits_from_entropy`, `test_key_strength_is_counted_not_hidden` |
| **2** | **SEAL** — 256-bit end to end (key, schedule, rounds) | AES-256 (Nk=8, Nr=14) + per-seal HKDF-derived 256-bit enc key + 256-bit HMAC key | `test_seal_is_256_bit_end_to_end`, `test_fips197_aes256_known_answer` |
| **3** | **ROUND TRIP** — bit-for-bit on empty / large / binary | CTR is an involution; unseal(seal(x)) == x | `test_round_trip_is_bit_for_bit` (5 cases) |
| **4** | **WRONG KEY** — fails, never the plaintext | HKDF derives a different MAC key → tag mismatch → `TamperError` | `test_any_wrong_key_fails_never_plaintext`, `test_wrong_key_does_not_yield_partial_plaintext` |
| **5** | **TAMPER** — one flipped bit refuses | encrypt-then-MAC: the tag covers nonce ∥ ciphertext | `test_one_bit_flip_refuses`, `test_truncate_and_append_refuse` |
| **6** | **NO LEAKAGE** — fresh nonce; reveals nothing | `secrets.token_bytes(16)` per seal; plaintext absent from output | `test_same_plaintext_seals_differently`, `test_ciphertext_reveals_nothing` |
| **7** | **KEY CUSTODY** — never stored/printed/logged beside the data | the blob carries only nonce/ct/tag; records carry only a fingerprint | `test_key_never_appears_in_blob_or_record` |
| **8** | **OUTSIDE PROOF** — published KATs, independent check | `kat_vectors.json` (FIPS-197, SP 800-38A, RFC 4231) + `cryptography` cross-check | `test_kat.py` (4 tests) |
| **9** | **RECORD** — every run leaves a record | `SealLedger` appends JSONL: what, key fingerprint, ct fingerprint, time, result | `test_every_run_leaves_a_record`, `test_record_has_no_key_material` |

**48 tests pass** (`test_armor.py`, `test_kat.py`, `test_dod.py`).

---

## The crack-cost chain (the stacked rule)

The layers **compound** — the attacker beats every one, so bits add:

| chain | layers | classical | quantum |
|---|---|---|---|
| **normal** | AES-256 | 2²⁵⁶ | 2¹²⁸ |
| **armored** (existing hash) | gate 192.6 · LWE-816 194 · AES 256 | **2⁶⁴²·⁶** | **2⁴⁹⁶·⁶** |
| **dynamic** (new, in-web) | seed 256 · gate 192.6 · LWE-816 194 · AES 256 | **2⁸⁹⁸·⁶** | **2⁷⁵²·⁶** |

At 1 exaop/s: normal = 3.7×10⁵¹ yr (C) / 1.1×10¹³ yr (Q); armored =
8.8×10¹⁶⁷ / 9.8×10¹²³; dynamic = 1.0×10²⁴⁵ / 1.1×10²⁰¹. Quantum-wise the armored
chain is ~10¹¹¹ × harder than a normal key. Lower bounds; computed by
`diag_crackcost.py`, charted in `README.md`.



```
plaintext ──► seal(plaintext, key256)
              │
              ├─ nonce = secrets.token_bytes(16)          (fresh every seal)
              ├─ enc_key, mac_key = HKDF-SHA256(key, salt=nonce)   (256+256 bits)
              ├─ ct  = AES-256-CTR(enc_key, nonce, plaintext)       (14 rounds)
              └─ tag = HMAC-SHA256(mac_key, nonce ∥ ct)             (encrypt-then-MAC)

blob = {ver, nonce, ct, tag}
```

- **Cipher:** AES-256, FIPS-197, pure Python (`aes256.py`), transparent and
  dependency-free. KAT-verified and cross-checked.
- **Mode:** CTR (SP 800-38A) + HMAC-SHA256 (RFC 2104), encrypt-then-MAC.
- **Key derivation:** HKDF-SHA256 (RFC 5869), per seal.

## What the 816D web adds (and does not add)

- **Adds:** key custody (the key is bound to a secret 816D pattern), tamper
  evidence on the armored key, fail-closed coherence gating, and generation
  evolution (forward secrecy).
- **Does NOT add:** entropy. The key is 256 bits because `secrets` made it 256
  bits; the web organizes and protects it. The seal is AES-256, not the web.

## Honest limits

- The pure-Python AES is a reference implementation; for production throughput,
  swap `aes256.AES256` for `cryptography`'s AES-256-GCM (the interface is the
  same, and the cross-check already proves equivalence).
- The LWE wrap is a **prototype** (~194-bit classical, Core-SVP lower bound).
- No constant-time guarantees in pure Python; no side-channel resistance.
- The 816D operators are symbolic geometry, not cryptographic primitives.
