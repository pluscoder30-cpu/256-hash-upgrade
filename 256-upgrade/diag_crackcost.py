"""CRACK-COST MATH -- the stacked view.

The armor does not REPLACE the 256-bit key; it is stacked AROUND it. An attacker
must pass every layer in sequence, so the work factors MULTIPLY and the security
bits ADD:

  normal   : AES-256
  armored  : gate -> LWE -> AES-256
  dynamic  : seed/web -> gate -> LWE -> AES-256   (+ revocation per generation)

Assumptions, stated openly:
  - exascale attacker: 1e18 ops/s, year = 3.156e7 s, universe age 1.38e10 yr
  - LWE n=816: classical 194-bit / quantum 176-bit (Core-SVP LOWER bounds)
  - coherence-gate forge: 1 / 1.5e-58 = 2^192.6 guesses (no known Grover
    structure -- a needle-in-haystack match, not a period search)
  - AES-256: classical 2^256, quantum 2^128 (Grover)
  - dynamic: the seed contributes 2^256; the web response is seed-dependent, so
    a attacker-chosen touch still cannot be steered without the seed
"""

import math

YEAR = 3.156e7      # seconds
EXA = 1e18          # ops/s
UNI = 1.38e10       # universe age, years


def stack(parts):
    return sum(parts)


def years(bits):
    return (2.0 ** bits) / EXA / YEAR


ROWS = [
    ("normal 256-bit key",         [256],              [128]),
    ("armored (existing hash)",    [192.6, 194, 256],  [192.6, 176, 128]),
    ("dynamic (new, in-web key)",  [256, 192.6, 194, 256], [256, 192.6, 176, 128]),
]

if __name__ == "__main__":
    print(f"{'key':30s} {'layer bits':>26s} {'classical':>10s} {'quantum':>10s}")
    for name, c, q in ROWS:
        C, Q = stack(c), stack(q)
        print(f"{name:30s} {'+'.join(map(str, c)):>26s} 2^{C:>6.1f} 2^{Q:>6.1f}")
    print()
    print("time to crack at 1 exaop/s (classical / quantum), in years:")
    for name, c, q in ROWS:
        C, Q = stack(c), stack(q)
        yc, yq = years(C), years(Q)
        print(f"  {name:30s} {yc:.2e} yr ({yc/UNI:.1e} universes)  |  "
              f"{yq:.2e} yr ({yq/UNI:.1e} universes)")
