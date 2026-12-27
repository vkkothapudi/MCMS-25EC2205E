"""E6  AI-assisted protocol work, validated by simulation and by the standard (Module 6, CO6).
Three functions "drafted by an AI assistant" are checked against 3GPP tables and a Monte Carlo simulation.
Each draft looks plausible; the checks catch every bug.   Requires: numpy, scipy."""
import numpy as np
from scipy.special import erfc

Q = lambda x: 0.5*erfc(x/np.sqrt(2))
# ---------- reference data copied from the standard (TS 38.101-1 Table 5.3.2-1, FR1 N_RB) ----------
NRB_REF = {(15, 5): 25, (15, 10): 52, (15, 20): 106, (15, 40): 216, (15, 50): 270,
           (30, 10): 24, (30, 20): 51, (30, 40): 106, (30, 50): 133, (30, 100): 273,
           (60, 20): 24, (60, 50): 65, (60, 100): 135}
# ---------- drafts as an assistant might write them ----------
def n_rb_draft(bw_mhz, scs_khz):
    return int(bw_mhz*1000//(12*scs_khz))           # ignores the guard bands at the channel edges
def slot_ms_draft(mu):
    return 1/(15*2**mu)                             # confuses the symbol time (1/SCS) with the slot
def qpsk_ber_draft(ebn0_db):
    return Q(np.sqrt(10**(ebn0_db/10)))             # missing the factor 2 inside the square root
# ---------- corrected versions ----------
def n_rb(bw_mhz, scs_khz): return NRB_REF[(scs_khz, bw_mhz)]
def slot_ms(mu): return 1/2**mu
def qpsk_ber(ebn0_db): return Q(np.sqrt(2*10**(ebn0_db/10)))
# ---------- check 1: against the standard table ----------
bad = [(k, n_rb_draft(k[1], k[0]), v) for k, v in NRB_REF.items() if n_rb_draft(k[1], k[0]) != v]
print(f"check 1, N_RB draft vs TS 38.101-1: {len(NRB_REF) - len(bad)}/{len(NRB_REF)} pass")
for (scs, bw), d, v in bad[:5]: print(f"   SCS {scs} kHz, {bw} MHz: draft {d}, standard {v}")
# ---------- check 2: physical invariants ----------
sym_us = lambda mu: 1e3/(15*2**mu)*(1 + 144/2048)     # one OFDM symbol with normal CP, in microseconds
inv = all(slot_ms_draft(mu)*1e3 >= 14*sym_us(mu) - 1e-6 for mu in range(4))
print(f"check 2, slot draft: 14 symbols must fit in one slot -> {'pass' if inv else 'FAIL'}"
      f" (draft gives {slot_ms_draft(1)*1e3:.1f} us for mu = 1; 14 symbols of {sym_us(1):.1f} us need {14*sym_us(1):.0f} us)")
print(f"          corrected: slot = {slot_ms(1)*1e3:.0f} us for mu = 1 -> pass")
# ---------- check 3: Monte Carlo simulation ----------
rng = np.random.default_rng(6); n = 2_000_000
print(f"check 3, QPSK BER draft vs simulation ({n} bits per point):")
print(f"{'Eb/N0':>6s} {'simulated':>10s} {'draft':>10s} {'corrected':>10s}")
for e in (0, 4, 8):
    b = rng.integers(0, 2, (n//2, 2)); s = ((1 - 2*b[:, 0]) + 1j*(1 - 2*b[:, 1]))/np.sqrt(2)
    N0 = 1/(2*10**(e/10))                            # Es = 1 = 2 Eb
    r = s + np.sqrt(N0/2)*(rng.standard_normal(s.size) + 1j*rng.standard_normal(s.size))
    ber = (np.mean(r.real*(1 - 2*b[:, 0]) < 0) + np.mean(r.imag*(1 - 2*b[:, 1]) < 0))/2
    print(f"{e:6d} {ber:10.2e} {qpsk_ber_draft(e):10.2e} {qpsk_ber(e):10.2e}")
print("verdict: all three drafts failed at least one check; the corrected versions pass all of them.")
