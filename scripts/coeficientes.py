#!/usr/bin/env python3
"""Thrust, torque, CT, CP and FM from OpenFOAM 'forces' output, and comparison
with the UIUC wind-tunnel data and the APC prediction (datos/referencias_5000rpm.csv).

    python3 coeficientes.py <postProcessing/forces> --D 0.3048 --rpm 5000 [--prop 12x6E]

CT = T/(rho n^2 D^4)   CP = 2 pi Q/(rho n^2 D^5)   FM = sqrt(2/pi) CT^1.5/CP
Averaging window: iterations 701-1000. Convergence check: drift between the
means of 701-850 and 851-1000 must be below 0.5 % for thrust and torque.
"""
import argparse, csv, glob, math, os, re, sys

def read_forces(folder):
    files = sorted(glob.glob(os.path.join(folder, '**', 'forces*.dat'), recursive=True))
    if not files:
        sys.exit(f'No forces*.dat files under {folder}')
    data = {}
    num = r'([-+0-9.eE]+)'
    vec = rf'\(\s*{num}\s+{num}\s+{num}\s*\)'
    pat = re.compile(rf'^\s*{num}\s+\(\s*{vec}\s*{vec}\s*\)\s*\(\s*{vec}\s*{vec}\s*\)')
    for f in files:
        for line in open(f):
            if line.startswith('#'):
                continue
            m = pat.match(line)
            if not m:
                continue
            v = [float(x) for x in m.groups()]
            it = int(round(v[0]))
            fz = v[3] + v[6]           # pressure + viscous, axial (z)
            mz = v[9] + v[12]          # moment about the rotation axis
            data[it] = (fz, abs(mz))   # later restarts overwrite earlier values
    return data

def mean(d, a, b, k):
    vals = [d[i][k] for i in range(a, b + 1) if i in d]
    if not vals:
        sys.exit(f'No iterations between {a} and {b}')
    return sum(vals) / len(vals)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('folder')
    ap.add_argument('--D', type=float, default=0.3048)
    ap.add_argument('--rpm', type=float, default=5000)
    ap.add_argument('--rho', type=float, default=1.2)   # same rhoInf as system/forces
    ap.add_argument('--prop', default='12x6E')
    ap.add_argument('--window', type=int, nargs=2, default=(701, 1000))
    a = ap.parse_args()

    d = read_forces(a.folder)
    w0, w1 = a.window
    mid = (w0 + w1) // 2
    T, Q = mean(d, w0, w1, 0), mean(d, w0, w1, 1)
    dT = 100 * (mean(d, mid + 1, w1, 0) / mean(d, w0, mid, 0) - 1)
    dQ = 100 * (mean(d, mid + 1, w1, 1) / mean(d, w0, mid, 1) - 1)

    n = a.rpm / 60
    CT = T / (a.rho * n**2 * a.D**4)
    CP = 2 * math.pi * Q / (a.rho * n**2 * a.D**5)
    FM = math.sqrt(2 / math.pi) * CT**1.5 / CP

    print(f'APC {a.prop} | {a.rpm:.0f} rpm | window {w0}-{w1} ({len([i for i in d if w0 <= i <= w1])} it)')
    print(f'  T  = {T:.3f} N      Q  = {Q:.4f} N.m   P = {2*math.pi*n*Q:.1f} W')
    print(f'  CT = {CT:.4f}     CP = {CP:.4f}     FM = {FM:.3f}')
    ok = abs(dT) < 0.5 and abs(dQ) < 0.5
    print(f'  drift T {dT:+.2f} %  Q {dQ:+.2f} %  -> {"converged" if ok else "NOT converged (run more iterations)"}')

    ref = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'datos', 'referencias_5000rpm.csv')
    if os.path.exists(ref) and abs(a.rpm - 5000) < 1:
        for r in csv.DictReader(open(ref)):
            if r['helice'] == a.prop:
                for name, ct, cp in (('UIUC', r['UIUC_CT'], r['UIUC_CP']), ('APC ', r['APC_CT'], r['APC_CP'])):
                    ct, cp = float(ct), float(cp)
                    print(f'  vs {name}: CT {100*(CT/ct-1):+.1f} %   CP {100*(CP/cp-1):+.1f} %')

if __name__ == '__main__':
    main()
