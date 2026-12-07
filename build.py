#!/usr/bin/env python3
"""Generate rack-power-board.kicad_pcb (KiCad 9): 12V and 54V from separate PSUs -> 4x fused 12V + 5V (Pololu), plus fused 54V passthrough."""
import pcbnew
from pcbnew import VECTOR2I, FromMM as MM

import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "tools", "agent-tools"))   # git submodule Gultak/agent-tools
from pcbtools.boardkit import BoardKit
from pcbtools import dru
OUT = os.path.join(HERE, "rack-power-board.kicad_pcb")
OX, OY = 30.0, 30.0          # sheet offset
W, H = 83.2, 80.0           # board size (mm)

b = pcbnew.BOARD()
b.SetCopperLayerCount(2)
ds = b.GetDesignSettings()
ds.m_TrackMinWidth = MM(0.25)
ds.m_MinClearance = MM(0.3)
ds.m_CopperEdgeClearance = MM(0.8)   # > mask setback, so no bare copper at the edge
k = BoardKit(b, OX, OY, lib="rack_power")
FAB, OZ = "jlcpcb", 2          # JLCPCB, 2 oz outer copper: DRC rules (see FAB RULES below)
k.silk_min = dru.SILK[FAB]      # silkscreen text >= 1.0 mm high, 0.15 mm stroke
P, net = k.P, k.net


# netclasses: power default wide
nc = ds.m_NetSettings.GetDefaultNetclass()
nc.SetClearance(MM(0.3))
nc.SetTrackWidth(MM(0.5))

# ---------- outline ----------
RF = 1.5                     # corner fillet radius (mm)
MASK_SETBACK = 0.5           # solder mask pulled back from the board edge (no chipping when routed)


def rounded_rect(layer, w, h, r, width):
    """rectangle 0..w x 0..h with filleted corners, as segments + arcs on one layer"""
    import math
    s45 = r * (1 - math.sqrt(0.5))
    for a, c in (((r, 0), (w - r, 0)), ((w, r), (w, h - r)), ((w - r, h), (r, h)), ((0, h - r), (0, r))):
        k.seg(layer, P(*a), P(*c), width)
    for (sx, sy), (mx, my), (ex, ey) in (
            ((0, r), (s45, s45), (r, 0)), ((w - r, 0), (w - s45, s45), (w, r)),
            ((w, h - r), (w - s45, h - s45), (w - r, h)), ((r, h), (s45, h - s45), (0, h - r))):
        a = pcbnew.PCB_SHAPE(b)
        a.SetShape(pcbnew.SHAPE_T_ARC)
        a.SetArcGeometry(P(sx, sy), P(mx, my), P(ex, ey))
        a.SetLayer(layer); a.SetWidth(MM(width))
        b.Add(a)


rounded_rect(pcbnew.Edge_Cuts, W, H, RF, 0.1)
# mask opening: a 2 x setback wide stroke centred on the edge leaves a 0.5 mm mask-free strip inside it
for _ml in (pcbnew.F_Mask, pcbnew.B_Mask):
    rounded_rect(_ml, W, H, RF, 2 * MASK_SETBACK)

# ---------- footprints ----------
place, pads, setnet, padpos = k.place, k.pads, k.setnet, k.padpos
track, via, stitch, text, custom_fp = k.track, k.via, k.stitch, k.text, k.custom_fp
near, refat, zone = k.near, k.refat, k.zone


# ======================= PLACEMENT =======================
VH2 = ("Connector_JST", "JST_VH_B2P-VH_1x02_P3.96mm_Vertical")
VH6 = ("Connector_JST", "JST_VH_B6P-VH_1x06_P3.96mm_Vertical")
HDR = ("Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical")

# --- outputs: 2-pin 5.08 mm screw terminals (Phoenix MKDS-1,5 footprint), wire entry at the board edge.
#     Bottom edge, left to right: 5V, 12V x4.  Left edge, as low as the corner hole allows: 54V 1, 54V 2.
TB2 = ("TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal")
JY = 75.3                         # bottom row pin line: body front flush with the board edge
TP = 10.3                         # block pitch (bodies are 10.16 wide)
JX = {"J8": 26.8}
for i, ref in enumerate(("J4", "J5", "J6", "J7")):
    JX[ref] = 26.8 + TP * (i + 1)
C = {k: v + 2.54 for k, v in JX.items()}       # block centre
LX = 5.0                          # left-edge column: pin line (body front flush with the left edge)
LY = {"J2": 53.8, "J3": 64.1}     # pin 1 (top) of each left-edge block; pin 2 is 5.08 below
JNET = {"J2": ("OUT54_1", "GND54"), "J3": ("OUT54_2", "GND54"),
        "J4": ("OUT12_1", "GND"), "J5": ("OUT12_2", "GND"), "J6": ("OUT12_3", "GND"),
        "J7": ("OUT12_4", "GND"), "J8": ("+5V", "GND")}
JSHORT = {"J2": "54V1", "J3": "54V2", "J4": "12V1", "J5": "12V2", "J6": "12V3", "J7": "12V4", "J8": "5V"}
JVAL = {"J2": "54V OUT1", "J3": "54V OUT2", "J4": "12V OUT1", "J5": "12V OUT2",
        "J6": "12V OUT3", "J7": "12V OUT4", "J8": "5V OUT"}

def tight_courtyard(m):
    """Library courtyard is 11.2 mm wide; blocks sit side by side at 10.3 mm (bodies 10.16 mm),
    so replace it with one hugging the body."""
    k.replace_courtyard(m, (-2.6, -5.3, 7.68, 4.7))

J = {}
for ref, x in JX.items():
    m = place(*TB2, ref, x, JY, 0, "5.08mm screw terminal 2p")
    J[ref] = m
for ref, y in LY.items():
    m = place(*TB2, ref, LX, y, 270, "5.08mm screw terminal 2p")
    J[ref] = m
for ref, m in J.items():
    setnet(m, 1, JNET[ref][0]); setnet(m, 2, JNET[ref][1])
    m.Reference().SetVisible(False)
    tight_courtyard(m)

# --- inputs, JST VH 6-pin, pins 1-3 = +, 4-6 = -, pin 1 at the top:
#     J1 54 V on the left edge (top end, just below J9), J10 12 V on the right edge (top end)
J1X, J1Y = 6.1, 15.3
J10X, J10Y = W - 5.8, 10.0
J1 = place(*VH6, "J1", J1X, J1Y, 270, "JST B6P-VH")
J10 = place(*VH6, "J10", J10X, J10Y, 270, "JST B6P-VH")
for n in (1, 2, 3): setnet(J1, n, "+54V"); setnet(J10, n, "+12V")
for n in (4, 5, 6): setnet(J1, n, "GND54"); setnet(J10, n, "GND")
J1.Reference().SetVisible(False); J10.Reference().SetVisible(False)

# --- 54 V output fuses (5x20, vertical, centred over their connector)
Ft = 42.0
FX54 = {"F3": 16.5, "F2": 26.8}   # F3 (left) feeds J3 (lower), F2 (right) feeds J2 (upper)
F = {}
for ref, jref in (("F2", "J2"), ("F3", "J3")):
    m = place("Fuse", "Fuseholder_Cylinder-5x20mm_Schurter_0031_8201_Horizontal_Open", ref, FX54[ref], Ft, 270, "5x20 T 2.5A")
    setnet(m, 1, "+54V"); setnet(m, 2, JNET[jref][0])
    F[ref] = m

# --- 12 V output fuses (ATM mini blade, vertical, centred over their connector)
Fy = 53.0                         # 3 mm above the original 56.0, clear of the terminal labels
for ref, jref in (("F4", "J4"), ("F5", "J5"), ("F6", "J6"), ("F7", "J7")):
    m = place("Fuse", "Fuseholder_Blade_Mini_Keystone_3568", ref, C[jref] + 1.7, Fy, 270, "ATM 5A")
    setnet(m, 1, "+12V"); setnet(m, 2, JNET[jref][0])
    F[ref] = m
# Pololu feed fuse, top edge next to J10 (pad 1 right = +12V, pad 2 left -> P1)
F8X, F8Y = 67.5, 9.5
m = place("Fuse", "Fuseholder_Blade_Mini_Keystone_3568", "F8", F8X, F8Y, 180, "ATM 5A")
setnet(m, 1, "+12V"); setnet(m, 2, "12V_PL"); F["F8"] = m

# --- 12 V bulk caps below J10
C5 = place("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm", "C5", 76.5, 38.0, 0, "470uF 25V polymer")
C6 = place("Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm", "C6", 76.5, 47.0, 0, "470uF 25V polymer")
for c in (C5, C6):
    setnet(c, 1, "+12V"); setnet(c, 2, "GND")

# --- Pololu D24V90F5, horizontal between the two inputs, soldered flat on 0.1" header pins
#     (end rows of 4 small holes) plus solid wire links through the large terminal-block holes.
#     Positions from Pololu's D24VxF5 dimension drawing (top view: u across 0..20.3, v along 0..40.6).
#     The FB/PG/EN column is at u = 19.03, v = 12.7..20.3, i.e. nearer the VIN end, so v = 0 is the
#     VIN end; GND is the large hole on the column side (u = 12.70) at both ends.
#     Rotated so the VOUT end is on the left and the FB/PG/EN column faces the front edge:
#     board x = PX0 + 40.6 - v, board y = PY0 + u.
PX0, PY0 = 31.0, 14.5
pcx, pcy = PX0 + 20.3, PY0 + 10.15
def pol(u, v):
    return (PX0 + 40.6 - v, PY0 + u)
POL = []                       # (net, u, v, pad, drill)
for vend, small_v, live in ((2.54, 5.08, "12V_PL"), (38.06, 35.52, "+5V")):
    POL += [(live, 7.62, vend, 2.8, 1.6), ("GND", 12.70, vend, 2.8, 1.6)]
    POL += [(live, 6.35, small_v, 1.8, 1.0), (live, 8.89, small_v, 1.8, 1.0),
            ("GND", 11.43, small_v, 1.8, 1.0), ("GND", 13.97, small_v, 1.8, 1.0)]
U2 = custom_fp("U2", "Pololu_D24V90F5_headers",
               [(i + 1, *pol(u, v), pd, dr) for i, (nm, u, v, pd, dr) in enumerate(POL)],
               outline=(PX0, PY0, PX0 + 40.6, PY0 + 20.3), silk_label=(pcx, pcy - 3), crtyd=False)
for i, (nm, u, v, pd, dr) in enumerate(POL):
    setnet(U2, i + 1, nm)
text("POLOLU D24V90F5", pcx, pcy, 1.2)
text("on 0.1in headers + wire links", pcx, pcy + 2, 0.9)
VOUT_L = pol(7.62, 38.06); VIN_L = pol(7.62, 2.54)
text("VOUT", VOUT_L[0] + 5.0, VOUT_L[1] - 3.2, 0.8); text("VIN", VIN_L[0] - 5.0, VIN_L[1] - 3.2, 0.8)
_c = pol(19.03, 16.5); text("FB PG EN pins this side", _c[0], _c[1] - 2.0, 0.8)
PY = PY0 + 20.3 + 3.7

# --- J9: 4-pin Molex 8981 on the top edge, far left (right-angle tab holes towards the edge)
MX, MY = 15.28, 8.0
J9 = custom_fp("J9", "Molex_8981_1x04_P5.08mm_Horizontal",
               [(i + 1, MX + 5.08 * i, MY, 3.0, 1.7) for i in range(4)]
               + [("MP", MX - 5.08, MY - 5.08, 3.0, 1.7), ("MP", MX + 15.24 + 5.08, MY - 5.08, 3.0, 1.7)],
               outline=(MX - 6.85, 0.4, MX + 15.24 + 6.85, MY + 4.5), silk_label=(MX + 15.24 + 8.4, 2.0))
for i, nm in enumerate(("+5V", "GND", "GND", "+5V")):
    setnet(J9, i + 1, nm)
setnet(J9, "MP", "GND")
text("5V AUX", MX + 7.62, MY + 3.0, 1.1, bold=True)

# --- LED headers (Dupont 2.54 mm): pin 1 = LED anode via resistor, pin 2 = cathode
R1 = place("Resistor_SMD", "R_2512_6332Metric", "R1", 5.5, 40.5, 0, "5.1k 1W")
D2 = place(*HDR, "D2", 4.5, 44.6, 0, "LED 54V header")
setnet(R1, 1, "+54V"); setnet(R1, 2, "LED54"); setnet(D2, 1, "LED54"); setnet(D2, 2, "GND54")
R2 = place("Resistor_SMD", "R_1206_3216Metric", "R2", 50.0, 47.0, 0, "1k")
D3 = place(*HDR, "D3", 54.5, 47.0, 90, "LED 12V header")
setnet(R2, 1, "+12V"); setnet(R2, 2, "LED12"); setnet(D3, 1, "LED12"); setnet(D3, 2, "GND")
R3 = place("Resistor_SMD", "R_1206_3216Metric", "R3", 35.3, 40.5, 270, "300R")
D4 = place(*HDR, "D4", 35.3, 45.1, 0, "LED 5V header")
setnet(R3, 1, "+5V"); setnet(R3, 2, "LED5"); setnet(D4, 1, "LED5"); setnet(D4, 2, "GND")

# --- M3 mounting holes
HOLES = ((4, 4), (W - 4, 4), (4, H - 4.5), (W - 4, H - 4.5))
for i, (x, y) in enumerate(HOLES):
    place("MountingHole", "MountingHole_3.2mm_M3", "H%d" % (1 + i), x, y, 0, "M3").Reference().SetVisible(False)

# ======================= ROUTING =======================
# fuse -> connector
for fref, jref in (("F4", "J4"), ("F5", "J5"), ("F6", "J6"), ("F7", "J7")):
    a = near(F[fref], 2, JX[jref]); c = padpos(J[jref], 1)
    track([a, c], JNET[jref][0], 3.0)
# 54 V: F3 (left) straight across to J3; F2 (right) up between the two holders and over to J2
track([padpos(F["F3"], 2), padpos(J["J3"], 1)], "OUT54_2", 2.0)
_a = padpos(F["F2"], 2); _x = (FX54["F3"] + FX54["F2"]) / 2
track([_a, (_x, _a[1] - (FX54["F2"] - _x)), (_x, 50.5), (7.5, 50.5), padpos(J["J2"], 1)], "OUT54_1", 2.0)
# blade holders: both pins of each clip are one contact
for fref in ("F4", "F5", "F6", "F7", "F8"):
    for num in (1, 2):
        ps = [padpos(F[fref], num, i) for i in range(len(pads(F[fref], num)))]
        track(ps, F[fref].FindPadByNumber(str(num)).GetNetname(), 2.0)
# F8 pad 2 -> Pololu VIN (large hole + two header pins), under the Pololu
f2 = (F8X - 9.92, F8Y)
_vs1, _vs2 = pol(6.35, 5.08), pol(8.89, 5.08)
track([f2, (f2[0], 12.5), (63.0, 17.9), (63.0, VIN_L[1]), VIN_L], "12V_PL", 2.0)
track([_vs1, _vs2], "12V_PL", 1.2)
# 5 V: Pololu VOUT large hole down to J8 pin 1 (inside the +5V pour)
track([(32.0, 42.0), (32.0, 68.5), (JX["J8"], JY)], "+5V", 3.0)   # VOUT reaches this through the +5V pour

# LED nets
track([padpos(R1, 2), padpos(D2, 1)], "LED54", 0.4)
track([padpos(R2, 2), padpos(D3, 1)], "LED12", 0.4)
track([padpos(R3, 2), padpos(D4, 1)], "LED5", 0.4)


# ======================= TEST-BENCH STATUS LEDS (Peter, 2026-12-07) =======================
# One small red 0603 LED per connector rail, ~1 mA, so the board shows on the bench which inputs
# are live and which output fuses have blown. Cathodes go to the bottom ground pour through a via
# beside the pad (never on it). The case-mounted LED headers D2-D4 stay as they are.
LED_FP = ("LED_SMD", "LED_0603_1608Metric")
R0603 = ("Resistor_SMD", "R_0603_1608Metric")
R1206 = ("Resistor_SMD", "R_1206_3216Metric")
def bench_led(dref, rref, rail, gnd, rfp, rval, rxy, rrot, dxy, drot, vxy, why):
    """R from `rail` to the LED anode, LED cathode -> via to the `gnd` pour"""
    r = place(*rfp, rref, rxy[0], rxy[1], rrot, rval)
    d = place(*LED_FP, dref, dxy[0], dxy[1], drot, "red")
    a = "LED_" + dref
    r.Reference().SetVisible(False); d.Reference().SetVisible(False)   # placed as plain silk text below
    setnet(r, 1, rail); setnet(r, 2, a); setnet(d, 2, a); setnet(d, 1, gnd)
    track([padpos(r, 2), padpos(d, 2)], a, 0.4)
    track([padpos(d, 1), vxy], gnd, 0.4); via(vxy[0], vxy[1], gnd)
    return r, d

# 12 V outputs: a row in the 1.9 mm strip between each holder (F4-F7) and its terminal label,
# R pin 1 joined to the fuse -> terminal track on its left
LY12 = 67.25
for i, (fref, jref) in enumerate((("F4", "J4"), ("F5", "J5"), ("F6", "J6"), ("F7", "J7"))):
    x0 = JX[jref]
    r, d = bench_led(f"D{10 + i}", f"R{9 + i}", JNET[jref][0], "GND", R0603, "10k",
                     (x0 + 3.6, LY12), 0, (x0 + 6.65, LY12), 180, (x0 + 8.55, LY12), "12 V output")
    track([(x0 + 1.8, LY12), padpos(r, 1)], JNET[jref][0], 0.6)
    # references in the gap right of the holder (rot 90), above the LED row
    text(f"R{9 + i} D{10 + i}", x0 + 7.7, 58.2, 1.0, rot=90)
# 54 V output 2 (J3 via F3): row under F3, R pin 1 up to F3's output pad
r, d = bench_led("D9", "R8", "OUT54_2", "GND54", R1206, "47k", (18.1, 67.7), 0, (22.0, 67.7), 180,
                 (23.9, 67.7), "54 V output 2")
track([padpos(F["F3"], 2), (padpos(r, 1)[0], 66.0), padpos(r, 1)], "OUT54_2", 0.6)
text("R8 D9", 18.1, 69.9, 1.0)
# 54 V output 1 (J2 via F2): left of F3, R pin 1 down to the OUT54_1 track at y 50.5
r, d = bench_led("D8", "R7", "OUT54_1", "GND54", R1206, "47k", (10.3, 46.5), 90, (8.1, 46.5), 90,
                 (8.1, 48.8), "54 V output 1")
track([padpos(r, 1), (padpos(r, 1)[0], 50.5)], "OUT54_1", 0.6)
text("R7", 10.3, 43.6, 1.0); text("D8", 8.1, 43.6, 1.0)
# 54 V input: in the +54V pour between "from LOP-300-54" and the URL column (R pin 1 sits in the pour)
r, d = bench_led("D5", "R4", "+54V", "GND54", R1206, "47k", (20.3, 30.0), 270, (20.3, 34.0), 90,
                 (20.3, 36.3), "54 V input")
text("R4", 18.6, 30.0, 1.0, rot=90); text("D5", 18.6, 34.0, 1.0, rot=90)
# 12 V input: in the +12V pour above R2/D3
r, d = bench_led("D6", "R5", "+12V", "GND", R0603, "10k", (54.0, 41.5), 0, (57.0, 41.5), 180,
                 (58.9, 41.5), "12 V input")
text("R5 D6", 55.5, 39.6, 1.0)
# 5 V (J8 / J9): in the +5V strip right of the 3 mm track, below TP5
r, d = bench_led("D7", "R6", "+5V", "GND", R0603, "3k3", (34.9, 55.3), 270, (34.9, 58.6), 90,
                 (34.9, 60.9), "5 V")
text("R6", 34.9, 63.0, 1.0); text("D7", 34.9, 64.6, 1.0)

# ======================= ZONES =======================
e = 0.6
X54 = 28.8          # the 54 V block is x < X54, y > Y54 (left column, below J9)
Y54 = 14.1
XB = 46.0           # +5V / +12V split under the Pololu
# top: +54V (J1 -> F2/F3 tops), +5V (J9, Pololu output side, J8 column), +12V (J10 -> F8, fuses, caps)
zone("+54V", pcbnew.F_Cu, [(e, Y54), (X54, Y54), (X54, Ft + 2.0), (e, Ft + 2.0)])
zone("+5V", pcbnew.F_Cu, [(e, e), (XB, e), (XB, 40.0), (37.2, 40.0), (37.2, H - e), (X54 + 1.5, H - e),
                         (X54 + 1.5, Y54 - 1.5), (e, Y54 - 1.5)])
zone("+12V", pcbnew.F_Cu, [(XB + 1.5, e), (W - e, e), (W - e, Fy + 3.0), (38.7, Fy + 3.0), (38.7, 41.5),
                          (XB + 1.5, 41.5)])
# bottom: GND54 under the 54 V block, GND everywhere else (1.5 mm gap)
zone("GND54", pcbnew.B_Cu, [(e, Y54), (X54, Y54), (X54, 71.5), (e, 71.5)], clearance=0.6)
zone("GND", pcbnew.B_Cu, [(e, e), (W - e, e), (W - e, H - e), (e, H - e), (e, 73.0), (X54 + 1.5, 73.0), (X54 + 1.5, Y54 - 1.5),
                         (e, Y54 - 1.5)], clearance=0.6)
# rev C (viability review R-m6): 0.6 mm pour-to-pad clearance on the bottom (IPC-2221 B2 for 54 V, uncoated)

# thermal relief on through-hole pads (easier hand soldering on 2 oz copper); SMD pads stay solid.
# 4 spokes x 1.0 mm of 2 oz copper: ~4 A each by IPC-2221 (10 C rise, long-trace basis), so >=8 A per pad
# even with only 2 spokes; the busiest pin (J10, 25 A over 3 pins) carries ~8.3 A. Spokes are only 0.5 mm long.
for z in b.Zones():
    if z.GetIsRuleArea():
        continue
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THT_THERMAL)
    z.SetThermalReliefGap(MM(0.5))
    z.SetThermalReliefSpokeWidth(MM(1.0))
# rev C (viability review R-m3): pads next to a pour edge get only 2 spokes. The input and Pololu power
# pads (up to ~8.3 A each) get 1.8 mm spokes, so 2 spokes still carry it and the relief stays.
for fp_, pads in ((J1, None), (J10, None), (U2, [i + 1 for i, p in enumerate(POL) if p[4] >= 1.6])):
    for pad in fp_.Pads():
        if pads is None or int(pad.GetNumber()) in pads:
            pad.SetLocalThermalSpokeWidthOverride(MM(1.8))

# copper keep-out rings around the mounting holes: 9 mm dia (screw head / washer)
for (hx, hy) in ((4, 4), (W - 4, 4), (4, H - 4.5), (W - 4, H - 4.5)):
    k.keepout_circle(hx, hy, 4.5)

# ======================= SILKSCREEN =======================
B = pcbnew.B_SilkS
# terminal labels go in the strip just behind the blocks (bodies hide anything under them)
for ref, x in JX.items():
    ly = JY - 6.2
    text("+", x, ly, 0.9, bold=True); text("-", x + 5.08, ly, 0.9, bold=True)
    text(JSHORT[ref], C[ref], ly, 0.8, bold=True)
    text("+", x, JY - 6.2, 1.0, layer=B, bold=True); text("-", x + 5.08, JY - 6.2, 1.0, layer=B, bold=True)
    text(JVAL[ref], C[ref], JY + 2.4, 0.9, layer=B, bold=True)
for ref, y in LY.items():
    lx = LX + 6.0
    text("+", lx, y, 0.9, bold=True); text("-", lx, y + 5.08, 0.9, bold=True)
    # inside the block outline, beside the screw pads (Peter, 2026-12-05: 1.0 mm, inside the part)
    text(JSHORT[ref], LX + 3.4, y + 2.54, 1.0, rot=90, bold=True)
    text("+", lx, y, 1.0, layer=B, bold=True); text("-", lx, y + 5.08, 1.0, layer=B, bold=True)
    text(JVAL[ref], lx + 1.6, y + 2.54, 0.9, rot=90, layer=B, bold=True)
for conn, labs, dx in ((J1, ("+54V", "+54V", "+54V", "GND", "GND", "GND"), 5.9),
                       (J10, ("+12V", "+12V", "+12V", "GND", "GND", "GND"), -4.2)):
    for i, lab in enumerate(labs):
        q = padpos(conn, i + 1); text(lab, q[0] + dx, q[1], 0.8)
text("54V IN", 15.0, 25.2, 1.1, rot=90, bold=True)
text("from LOP-300-54", 16.6, 25.2, 0.8, rot=90)
text("12V IN", 76.6, 33.0, 0.9, bold=True)
text("LOP-300-12", 66.0, 36.1, 0.8)

refat(R1, 10.6, 40.5, 90); refat(D2, 6.6, 46.0, 90)
text("+", 2.6, 44.6, 1.0, bold=True); text("54V", 2.4, 47.4, 0.8, rot=90)
refat(R2, 50.0, 45.1); refat(D3, 55.8, 49.4)
text("+", 54.5, 45.1, 1.0, bold=True); text("12V", 61.0, 47.0, 0.8)
refat(R3, 37.5, 40.5, 90); refat(D4, 37.5, 46.4, 90)
text("+", 33.6, 45.1, 1.0, bold=True); text("5V", 33.0, 48.2, 0.8, rot=90)
for ref in ("F2", "F3"):
    text("2.5A", FX54[ref], Ft + 5.8, 1.0, rot=90); refat(F[ref], FX54[ref], Ft + 16.5, 90, 1.0)
for ref, jref in (("F4", "J4"), ("F5", "J5"), ("F6", "J6"), ("F7", "J7")):
    text("5A", C[jref], Fy + 4.2, 0.9); refat(F[ref], C[jref], Fy + 6.9, 90, 0.8)
text("5A", F8X - 5.0, 3.2, 1.0)    # above the holder; the F8 reference stays below it
refat(C5, 72.6, 42.6); refat(C6, 80.9, 52.6)
# back-side title block: below the Pololu pads (they end at y ~29.4)
TY = 31.0
text("RACK POWER BOARD", 51.0, TY, 1.6, layer=B, bold=True)
text("12V + 54V in -> 12V x4 / 5V / 54V x2", 51.0, TY + 2.6, 1.0, layer=B)
text("2 layers, 2oz Cu, 1.6mm", 51.0, TY + 4.6, 1.0, layer=B)
text("F2/F3 T2.5A DC, F4-F8 ATM 5A", 49.8, TY + 6.6, 1.0, layer=B)

# ======================= TEST POINTS =======================
# bare 2 mm THT pads (probe or hook clip), one per rail; +5V sits on its 3 mm track and shares
# the GND point next to +12V (same GND net)
TP = ("TestPoint", "TestPoint_THTPad_D2.0mm_Drill1.0mm")
for i, (netname, x, y, lab, ldx) in enumerate((
        ("+54V", 21.0, 18.5, "+54V", 0), ("GND54", 21.0, 24.0, "GND54", 0),
        ("+12V", 64.5, 38.5, "+12V", 0), ("GND", 69.5, 38.5, "GND", 0),
        ("+5V", 34.2, 51.1, "+5V", 0))):
    tp = place(*TP, f"TP{i + 1}", x, y, val=lab)
    tp.SetExcludedFromBOM(True); tp.Reference().SetVisible(False); tp.Value().SetVisible(False)
    setnet(tp, "1", netname)
    text(lab, x + ldx, y + 2.2, 0.8)

# ======================= ID + URL =======================
URL = "github.com/Gultak/homelab-power-supply"
REV = "rev C 2026-12"
# top: three columns between the 54V input labels and the copper split (x 22-29.5, y 13-40)
text("RACK POWER BOARD " + REV.rsplit(" ", 1)[0], 27.7, 26.4, 1.0, rot=90, bold=True)   # date on the back only
text(URL.split("/", 2)[2], 26.0, 26.4, 1.0, rot=90)        # homelab-power-supply
text("/".join(URL.split("/")[:2]) + "/", 24.4, 26.4, 1.0, rot=90)   # github.com/Gultak/
text(REV, 51.0, TY + 8.6, 1.0, layer=B, bold=True)
text(URL, 51.0, TY + 10.4, 0.9, layer=B)

# ======================= FAB RULES =======================
# JLCPCB rules from labtroll/KiCad-DesignRules + 2 oz outer copper (0.2 mm track/space) into the .kicad_dru,
# plus this board's own 0.3 mm copper clearance (54 V; the fab rules alone would allow 0.127 mm track to track)
dru.write(os.path.join(HERE, "rack-power-board.kicad_dru"), FAB, OZ, extra="""
(rule "rack: 0.3 mm copper clearance (54 V)"
  (condition "A.Net != B.Net")
  (constraint clearance (min 0.3mm)))""")
print("library silk texts raised to the fab minimum:", dru.fab_silk(b, FAB, keep=k.small_texts))

b.Save(OUT)
print("saved", OUT)
