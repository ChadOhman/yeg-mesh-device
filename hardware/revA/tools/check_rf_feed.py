"""Check the antenna feed on paper: solve the impedance of its cross-sections, then the return loss.

Needs only numpy. Takes about a minute:
    "C:/Program Files/KiCad/9.0/bin/python.exe" tools/check_rf_feed.py

The impedances come from a 2D electrostatic finite-difference solution, Z0 = 1 / (c sqrt(C C0)), with
the copper thickness, the solder mask, the coplanar ground and the JLC04161H-7628 layers in it. The return
loss chains the pieces as ideal lines, with L3 as an ideal 100 nH shunt. Left out: losses, the step from
pad to track, the radio's castellated pad and the inside of the SMA jack. So it ranks layouts and catches
gross errors; the VNA on the first board has the last word.
"""
import cmath
import math

import numpy as np

EPS0, C0 = 8.854e-12, 299792458.0
H_PP, T_CU, T_MASK, H_ALL = 0.2104, 0.035, 0.02, 1.55      # mm: prepreg, copper, mask, F.Cu to B.Cu
E_PP, E_CORE, E_MASK = 4.4, 4.6, 3.8


def capacitance(eps, fixed, volt):
    """Red-black over-relaxation. eps is per cell, fixed and volt per node. F/m."""
    v = volt.copy()
    e = np.pad(eps, 1, mode="edge")
    a, b, c, d = e[:-1, :-1], e[:-1, 1:], e[1:, :-1], e[1:, 1:]
    n, s, w, r = (a + b) / 2, (c + d) / 2, (a + c) / 2, (b + d) / 2
    total, free = n + s + w + r, ~fixed
    jj, ii = np.indices(v.shape)
    over = 2 / (1 + math.sin(math.pi / max(v.shape)))
    masks = [free & ((ii + jj) % 2 == k) for k in (0, 1)]
    for it in range(6000):
        worst = 0
        for k in masks:
            p = np.pad(v, 1, mode="edge")
            res = (n * p[:-2, 1:-1] + s * p[2:, 1:-1] + w * p[1:-1, :-2] + r * p[1:-1, 2:]) / total - v
            v[k] += over * res[k]
            worst = max(worst, abs(res[k]).max())
        if it % 50 == 0 and worst < 2e-6:
            break
    gx, gy = np.diff(v, axis=1), np.diff(v, axis=0)
    return EPS0 * (eps * ((gx[:-1] ** 2 + gx[1:] ** 2) / 2 + (gy[:, :-1] ** 2 + gy[:, 1:] ** 2) / 2)).sum()


def section(width, gap, dx, half, pin=0.0, mask=True, cleared=None):
    """(Z0, effective permittivity) of a coplanar strip. pin: a square pin soldered on it (mm).
    cleared: half-width of the opening in In1 and In2 under it; None leaves both planes solid."""
    def n(mm):
        return int(round(mm / dx))
    y0, deep, nx = n(2.0), n(H_ALL), 2 * n(half) + 1
    cx, ny = nx // 2, y0 + deep + 1
    eps, fixed, volt = np.ones((ny - 1, nx - 1)), np.zeros((ny, nx), bool), np.zeros((ny, nx))
    eps[y0:] = E_CORE
    eps[y0:y0 + n(H_PP)] = eps[y0 + deep - n(H_PP):] = E_PP
    if mask:
        eps[y0 - n(T_CU + T_MASK):y0] = E_MASK
    cu = slice(y0 - n(T_CU), y0 + 1)
    for h, rows in ((n(width / 2), cu), (n(pin / 2), slice(y0 - n(T_CU + pin), y0 + 1)))[:2 if pin else 1]:
        fixed[rows, cx - h:cx + h + 1] = True
        volt[rows, cx - h:cx + h + 1] = 1
    g = n(width / 2 + gap)
    fixed[cu, :cx - g + 1] = fixed[cu, cx + g:] = True
    fixed[0], fixed[-1], fixed[:, 0], fixed[:, -1] = True, True, True, True
    for y in (y0 + n(H_PP), y0 + deep - n(H_PP)):
        k = 0 if cleared is None else n(cleared)
        fixed[y, :cx - k + 1] = fixed[y, cx + k:] = True
    c, c_air = capacitance(eps, fixed, volt), capacitance(np.ones_like(eps), fixed, volt)
    return 1 / (C0 * math.sqrt(c * c_air)), c / c_air


def line(z_eps, mm, f):
    z, e = z_eps
    t = 2 * math.pi * f * math.sqrt(e) / C0 * mm * 1e-3
    return np.array([[cmath.cos(t), 1j * z * cmath.sin(t)], [1j * cmath.sin(t) / z, cmath.cos(t)]])


def shunt(y):
    return np.array([[1, 0], [y, 1]])


def return_loss(*parts):
    m = np.linalg.multi_dot(parts) if len(parts) > 1 else parts[0]
    (a, b), (c, d) = m
    return -20 * math.log10(abs((a + b / 50 - c * 50 - d) / (a + b / 50 + c * 50 + d)))


def main():
    trace = section(0.29, 0.25, 0.01, 1.5)
    pad = section(1.5, 0.25, 0.025, 3.0, pin=0.95, mask=False, cleared=1.1)
    solid = section(1.5, 0.25, 0.025, 3.0, pin=0.95, mask=False)
    for name, (z, e) in (("feed track, 0.29 mm with 0.25 mm gaps", trace),
                         ("J5 signal pad with the pin on it, In1 and In2 cleared", pad),
                         ("the same pad if In1 were left solid", solid)):
        print(f"{name:56s} {z:5.1f} ohm, eps_eff {e:.2f}")
    f = 915e6
    w = 2 * math.pi * f
    l3, corner = shunt(1 / (1j * w * 100e-9)), shunt(1j * w * 0.02e-12)      # 0.02 pF per 45 degree corner
    old = [line(trace, 1.6, f), corner, line(trace, 2.4, f), corner, l3, line(trace, 6.8, f)]
    straight = [line(trace, 4.0, f), l3, line(trace, 6.8, f)]
    rows = [("L3 alone", [l3]), ("before 29 Dec 2026: 10.8 mm, corners left out", straight),
            ("before 29 Dec 2026: 10.8 mm, two 45 degree corners", old)]
    rows += [(f"  and {pf} pF for the old jack's through-hole pad", old + [shunt(1j * w * pf * 1e-12)]) for pf in (0.3, 0.6)]
    rows += [(n, [line(trace, 1.1, f), l3, line(trace, 1.3, f), line(p, 4.1, f)])
             for n, p in (("now: straight, side-mount jack", pad), ("now, if In1 were left solid under the pad", solid))]
    for name, parts in rows:
        print(f"{name:56s} return loss {return_loss(*parts):5.1f} dB at 915 MHz")


if __name__ == "__main__":
    main()
