"""E1  5G NR numerology: subcarrier spacing, slot length, cyclic prefix and resource blocks (Module 6, CO6).
Values follow 3GPP TS 38.211 (numerology) and TS 38.101-1/-2 (maximum transmission bandwidth).   Requires: matplotlib."""
import matplotlib.pyplot as plt

kappa_Ts = 1/(480e3*4096)                           # basic time unit Tc = 1/(480 kHz x 4096) = 0.509 ns
print(f"{'mu':>3s} {'SCS (kHz)':>9s} {'slots/ms':>8s} {'slot (us)':>9s} {'symbol (us)':>11s} {'normal CP (us)':>15s} {'used in':>22s}")
rows = []
for mu in range(0, 7):
    scs = 15*2**mu; slot = 1000/2**mu
    Tu = 2048*64*kappa_Ts/2**mu                      # useful symbol 1/SCS
    cp = 144*64*kappa_Ts/2**mu                       # normal CP (first symbol of each 0.5 ms is 16*64*Tc longer)
    use = {0: 'FR1 (LTE-like)', 1: 'FR1 (n78 in India)', 2: 'FR1/FR2', 3: 'FR2 data', 4: 'FR2 SSB', 5: 'FR2-2 (Rel-17)', 6: 'FR2-2 (Rel-17)'}[mu]
    rows.append((mu, scs, slot, Tu*1e6, cp*1e6))
    print(f"{mu:3d} {scs:9d} {2**mu:8d} {slot:9.2f} {Tu*1e6:11.3f} {cp*1e6:15.3f} {use:>22s}")
# maximum transmission bandwidth configuration N_RB (TS 38.101-1 Table 5.3.2-1, FR1; 38.101-2 FR2)
NRB = {(15, 5): 25, (15, 10): 52, (15, 20): 106, (15, 50): 270, (30, 20): 51, (30, 40): 106, (30, 50): 133, (30, 100): 273,
       (60, 50): 65, (60, 100): 135, (60, 200): 264, (120, 100): 66, (120, 200): 132, (120, 400): 264}
print(f"\n{'SCS':>4s} {'BW (MHz)':>8s} {'N_RB':>5s} {'occupied (MHz)':>15s} {'spectrum used':>14s}")
for (scs, bw), n in NRB.items():
    occ = n*12*scs/1e3
    print(f"{scs:4d} {bw:8d} {n:5d} {occ:15.2f} {occ/bw:14.1%}")
fig, ax = plt.subplots(1, 2, figsize=(13, 4.4))
mus = [r[0] for r in rows]
ax[0].bar([str(15*2**m) for m in mus], [r[2] for r in rows], color='C0'); ax[0].set(yscale='log', xlabel='subcarrier spacing (kHz)', ylabel='slot length (µs)', title='Each step doubles the spacing and halves the slot')
ax[1].bar([str(15*2**m) for m in mus], [r[4] for r in rows], color='C1'); ax[1].set(yscale='log', xlabel='subcarrier spacing (kHz)', ylabel='normal CP (µs)', title='…and halves the cyclic prefix (delay-spread tolerance)')
for a in ax: a.grid(alpha=.35, axis='y', which='both')
fig.tight_layout(); fig.savefig('m6_e1_numerology.png', dpi=110)
