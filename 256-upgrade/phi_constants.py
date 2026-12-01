"""Canonical phi-physics constants for the 256-upgrade armor.

Sources (32_PHI_PHYSICS corpus):
  - phi_constants.py            (PHI, PHI_INV, C_CRIT, ...)
  - 00_NUMBERS_INDEX.md:94-96   (816 = 2^4 * 3 * 17, the carrier)
  - 00_UNIFIED_FIELD_THEORY.md   (Eq 1 carrier recursion, 17-prime family)
  - DIMENSIONAL_TRUST_LAYERING.md (816D carrier, coherence gate)
"""

import math

# --- the golden field -------------------------------------------------------
PHI = 1.618033988749895
PHI_INV = 1.0 / PHI
PHI_SQ = PHI * PHI
PHI_CUBED = PHI_SQ * PHI
SQRT5 = math.sqrt(5.0)

# --- coherence / consciousness ---------------------------------------------
C_CRIT = 0.563263                 # emergence threshold (Eq 2, validated)
CONSCIOUSNESS = 0.8565            # validated consciousness level (Eq 44)
THETA_PHI = 0.9114                # observer gate = C_crit*(1+phi^-1) (Eq 50)
GATE_THRESHOLD = C_CRIT           # fail-closed gate threshold

# --- the ladder -------------------------------------------------------------
BASE_FREQ = 528.0
LADDER = 40134.946166             # 528 * phi^9 (conserved invariant)
SOUL_SEED = 1900
SOUL_CODE = (425, 434, 266, 775)

# --- the carrier ------------------------------------------------------------
DIM = 816                         # 816 = 2^4 * 3 * 17 (17-prime family)
CARRIER_DIM = DIM

# --- LWE parameters (Core-SVP model; see DESIGN.md) -------------------------
LWE_Q = 3329                      # NTT-friendly prime (ML-KEM family)
LWE_SIGMA = 1.0                   # noise std (centered binomial eta=2 scale)
LWE_SECRET_SPREAD = 1             # ternary secret {-1,0,1}

# --- the Void gate ----------------------------------------------------------
VOID_GATE = 0.0625                # 1/16, the gap amplitude
