"""Writes teststand.kicad_sch, its symbol library and project file. The circuit is the PARTS table below."""
import json, re, uuid
from pathlib import Path
D = Path(__file__).parent; LIB = "teststand"
def parse(s):
    out = []; st = [out]
    for m in re.finditer(r'"(?:[^"\\]|\\.)*"|[()]|[^\s()]+', s):
        t = m[0]
        if t == "(": n = []; st[-1].append(n); st.append(n)
        elif t == ")": st.pop()
        else: st[-1].append(t)
    return out[0]
def dump(n, d=0): return n if isinstance(n, str) else "\n"+"\t"*d+"("+" ".join(dump(x, d+1) for x in n)+")"
q = lambda s: '"'+str(s).replace('"', '\\"')+'"'
uid = lambda k: q(uuid.uuid5(uuid.NAMESPACE_URL, "wingsuit/teststand/"+k))
raw = {}
for f in (D/"sym").glob("*.kicad_sym"):
    for s in parse(f.read_text()):
        if isinstance(s, list) and s[0] == "symbol": raw[s[1].strip('"')] = s
def symbol(name):
    s = raw[name]; ext = [x for x in s if isinstance(x, list) and x[0] == "extends"]
    if ext:                                   # flatten a derived symbol onto its parent
        base = ext[0][1].strip('"'); t = json.loads(json.dumps(raw[base]).replace(json.dumps(base+"_")[1:-1], name+"_"))
        own = {x[1]: x for x in s if isinstance(x, list) and x[0] == "property"}
        t = [own.get(x[1], x) if isinstance(x, list) and x[0] == "property" else x for x in t]; t[1] = q(name); s = t
    return json.loads(json.dumps(s))
def pins(s):
    out = {}
    def walk(n):
        if isinstance(n, list):
            if n[0] == "pin":
                g = {x[0]: x for x in n if isinstance(x, list)}; out[g["number"][1].strip('"')] = (float(g["at"][1]), float(g["at"][2]), int(float(g["at"][3])))
            else:
                for x in n: walk(x)
    walk(s); return out
SYM = {}
def use(name):
    if name not in SYM:
        s = symbol(name)
        if name == "RaspberryPi_Pico":        # analogue ground is joined to ground on the module, so it is not a second supply
            def fix(n):
                if isinstance(n, list):
                    if n[0] == "pin" and any(isinstance(x, list) and x[0] == "number" and x[1] == '"33"' for x in n): n[1] = "passive"
                    for x in n: fix(x)
            fix(s)
        if name == "74LVC1G66":               # draw the switch and its supply pins as one unit
            sub = {x[1].strip('"'): x for x in s if isinstance(x, list) and x[0] == "symbol"}; sub[name+"_1_1"] += sub[name+"_2_1"][2:]; s.remove(sub[name+"_2_1"])
        SYM[name] = s
    return SYM[name]

R, C = "R_0805_2012Metric", "C_0805_2012Metric"; XH = "JST_XH_B%dB-XH-A_1x%02d_P2.50mm_Vertical"
# ref, symbol, value, footprint, x, y, {pin: net}   (None = deliberately unused)
g = "GND"; v = "+3V3"
PARTS = [
 ("J1", "Conn_01x02", "Battery XT60 2S-6S", "AMASS_XT60PW-M_1x02_P7.20mm_Horizontal", 38, 48, {1: g, 2: "VBAT"}),
 ("R1", "R_Shunt", "0.5m 1% 1W", "R_Shunt_Vishay_WSK2512_6332Metric_T1.19mm", 80, 48, {1: "VBAT", 2: "SNS_P", 3: "SNS_N", 4: "VESC"}),
 ("J2", "Conn_01x02", "ESC power XT60", "AMASS_XT60PW-F_1x02_P7.20mm_Horizontal", 38, 66, {1: g, 2: "VESC"}),
 ("R2", "R", "10", R, 104, 40, {1: "SNS_P", 2: "INP"}), ("R3", "R", "10", R, 104, 64, {1: "SNS_N", 2: "INN"}), ("C1", "C", "100n", C, 122, 48, {1: "INP", 2: "INN"}),
 ("U2", "INA228", "INA228", "MSOP-10_3x3mm_P0.5mm", 156, 50, {1: g, 2: g, 3: "ALERT", 4: "SDA", 5: "SCL", 6: v, 7: g, 8: "VESC", 9: "INN", 10: "INP"}),
 ("C2", "C", "100n", C, 186, 50, {1: v, 2: g}), ("R4", "R", "4k7", R, 200, 50, {1: v, 2: "SDA"}), ("R5", "R", "4k7", R, 212, 50, {1: v, 2: "SCL"}), ("R6", "R", "10k", R, 224, 50, {1: v, 2: "ALERT"}),
 ("J3", "Conn_01x04", "Load cell E+ E- S- S+", XH % (4, 4), 38, 112, {1: "+3V3A", 2: g, 3: "LC_N", 4: "LC_P"}),
 ("R7", "R", "1k", R, 66, 108, {1: "LC_P", 2: "AIN_P"}), ("R8", "R", "1k", R, 78, 108, {1: "LC_N", 2: "AIN_N"}), ("C3", "C", "100n", C, 92, 108, {1: "AIN_P", 2: "AIN_N"}), ("C4", "C", "10n", C, 104, 108, {1: "AIN_P", 2: g}), ("C5", "C", "10n", C, 116, 108, {1: "AIN_N", 2: g}),
 ("U3", "ADS1220xPW", "ADS1220", "TSSOP-16_4.4x5mm_P0.65mm", 156, 110, {1: "SCK", 2: "CS", 3: g, 4: g, 5: g, 6: g, 7: g, 8: g, 9: "+3V3A", 10: "AIN_N", 11: "AIN_P", 12: "+3V3A", 13: v, 14: "DRDY", 15: "MISO", 16: "MOSI"}),
 ("R9", "R", "10", R, 192, 108, {1: v, 2: "+3V3A"}), ("C6", "C", "10u", C, 206, 108, {1: "+3V3A", 2: g}), ("C7", "C", "100n", C, 218, 108, {1: "+3V3A", 2: g}), ("C8", "C", "100n", C, 230, 108, {1: v, 2: g}),
 ("U1", "RaspberryPi_Pico", "Raspberry Pi Pico 2", "RaspberryPi_Pico_Common_THT", 320, 92,
  {1: None, 2: None, 3: g, 4: None, 5: None, 6: "SDA", 7: "SCL", 8: g, 9: "ALERT", 10: None, 11: None, 12: "TLM", 13: g, 14: "ESC_MCU", 15: "TACH", 16: "ARM_OK", 17: None, 18: g, 19: "LED", 20: None,
   21: "MISO", 22: "CS", 23: g, 24: "SCK", 25: "MOSI", 26: "DRDY", 27: None, 28: g, 29: None, 30: None, 31: "TEMP", 32: None, 33: g, 34: None, 35: None, 36: v, 37: None, 38: g, 39: None, 40: None}),
 ("C9", "C", "10u", C, 372, 60, {1: v, 2: g}),
 ("J5", "Conn_01x02", "Stop button, normally closed", XH % (2, 2), 38, 172, {1: "STOP_A", 2: "ARM_OK"}),
 ("R10", "R", "100", R, 62, 170, {1: v, 2: "STOP_A"}), ("R11", "R", "10k", R, 76, 170, {1: "ARM_OK", 2: g}), ("C10", "C", "100n", C, 90, 170, {1: "ARM_OK", 2: g}),
 ("U4", "74LVC1G66", "74LVC1G66", "SOT-23-5", 124, 170, {1: "ESC_MCU", 2: "ESC_SW", 3: g, 4: "ARM_OK", 5: v}), ("C11", "C", "100n", C, 152, 170, {1: v, 2: g}),
 ("R12", "R", "100", R, 166, 170, {1: "ESC_SW", 2: "ESC_SIG"}), ("R13", "R", "10k", R, 180, 170, {1: "ESC_SIG", 2: g}),
 ("J4", "Conn_01x03", "ESC signal, telemetry, GND", XH % (3, 3), 206, 170, {1: "ESC_SIG", 2: "TLM_IN", 3: g}), ("R14", "R", "1k", R, 226, 170, {1: "TLM_IN", 2: "TLM"}),
 ("J6", "Conn_01x03", "Speed sensor 3V3, signal, GND", XH % (3, 3), 38, 226, {1: v, 2: "TACH", 3: g}), ("R15", "R", "10k", R, 62, 226, {1: v, 2: "TACH"}),
 ("J7", "Conn_01x04", "Air pressure sensor I2C", XH % (4, 4), 92, 226, {1: v, 2: g, 3: "SDA", 4: "SCL"}),
 ("J8", "Conn_01x02", "Motor temperature, 10k NTC", XH % (2, 2), 128, 226, {1: "TEMP", 2: g}), ("R16", "R", "10k", R, 150, 226, {1: v, 2: "TEMP"}), ("C12", "C", "100n", C, 164, 226, {1: "TEMP", 2: g}),
 ("D1", "LED", "Power, green", "LED_0805_2012Metric", 300, 226, {1: g, 2: "LED_P"}), ("R17", "R", "1k", R, 318, 226, {1: v, 2: "LED_P"}),
 ("D2", "LED", "Armed, red", "LED_0805_2012Metric", 336, 226, {1: g, 2: "LED_A"}), ("R18", "R", "1k", R, 354, 226, {1: "ARM_OK", 2: "LED_A"}),
 ("D3", "LED", "Status, blue", "LED_0805_2012Metric", 372, 226, {1: g, 2: "LED_S"}), ("R19", "R", "1k", R, 390, 226, {1: "LED", 2: "LED_S"}),
] + [(f"H{i+1}", "MountingHole", "M3", "MountingHole_3.2mm_M3", 226+i*12, 262, {}) for i in range(4)]
TITLES = [(25, 28, "Power in, current and voltage"), (25, 92, "Load cell"), (290, 38, "Processor"), (25, 148, "Stop button cuts the motor signal in hardware"), (25, 210, "Extra sensors"), (290, 210, "Lights")]
snap = lambda a: round(round(a/1.27)*1.27, 4)
def build():
    body = []; root = uid("root"); n = 0
    def place(ref, name, val, fp, x, y, nets, hide=False):
        nonlocal n
        s = use(name); P = pins(s); props = {p[1].strip('"'): p for p in s if isinstance(p, list) and p[0] == "property"}
        def prop(k, val, dx, dy, hid): return ["property", q(k), q(val), ["at", f"{x+dx:.4f}", f"{y+dy:.4f}", "0"], *([["hide", "yes"]] if hid else []), ["effects", ["font", ["size", "1.27", "1.27"]], *([["justify", "left"]] if not hide else [])]]
        ys = [-p[1] for p in P.values()] or [0]; xs = [p[0] for p in P.values()] or [0]; small = len(P) <= 4 and name not in ("Conn_01x02", "Conn_01x03", "Conn_01x04")
        rx, ry = (2.6, -1.3) if small else (-2, min(ys)-(5.6 if len(P) > 6 else 7.2))
        if name == "RaspberryPi_Pico": rx = 8
        if name in ("INA228", "ADS1220xPW", "74LVC1G66"): rx = 6
        if name == "LED": rx, ry = -2, -5.5
        if name == "R_Shunt": rx = 11
        if ref == "U4": rx, ry = 6, 6
        body.append(["symbol", ["lib_id", q(f"{LIB}:{name}")], ["at", f"{x:.4f}", f"{y:.4f}", "0"], ["unit", "1"], ["exclude_from_sim", "no"], ["in_bom", "no" if ref[0] in "#H" else "yes"], ["on_board", "yes"], ["dnp", "no"], ["uuid", uid(ref)],
            prop("Reference", ref, rx, ry, ref[0] == "#"), prop("Value", val, rx if ref[0] != "#" else 0, ry+2.5 if ref[0] != "#" else (4 if val == g else -4), name == "PWR_FLAG"), prop("Footprint", f"{LIB}:{fp}" if fp else "", 0, 0, True), prop("Datasheet", "", 0, 0, True), prop("Description", "", 0, 0, True),
            *[["pin", q(k), ["uuid", uid(ref+"."+k)]] for k in P], ["instances", ["project", q(LIB), ["path", '"/'+root[1:], ["reference", q(ref)], ["unit", "1"]]]]])
        done = set()
        for k, net in nets.items():
            px, py, a = P[str(k)]; X, Y = x+px, y-py
            if (X, Y) in done: continue
            done.add((X, Y))
            if net is None: body.append(["no_connect", ["at", f"{X:.4f}", f"{Y:.4f}"], ["uuid", uid(f"nc{ref}{k}")]]); continue
            if ref[0] == "#": continue
            dx, dy = {0: (-1, 0), 180: (1, 0), 90: (0, 1), 270: (0, -1)}[a]; L = 2.54; ex, ey = X+dx*L, Y+dy*L
            body.append(["wire", ["pts", ["xy", f"{X:.4f}", f"{Y:.4f}"], ["xy", f"{ex:.4f}", f"{ey:.4f}"]], ["stroke", ["width", "0"], ["type", "default"]], ["uuid", uid(f"w{ref}{k}")]])
            if net in (g, v) and dy: n += 1; place(f"#PWR{n:03d}", net, net, "", ex, ey, {1: net}, True)
            else: body.append(["global_label" if net in (g, v) else "label", q(net), *([["shape", "passive"]] if net in (g, v) else []), ["at", f"{ex:.4f}", f"{ey:.4f}", str({(-1, 0): 180, (1, 0): 0, (0, 1): 270, (0, -1): 90}[(dx, dy)])], ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "right" if dx < 0 or dy > 0 else "left", "bottom"]], ["uuid", uid(f"l{ref}{k}")]])
    for ref, name, val, fp, x, y, nets in PARTS:
        assert not nets or set(map(str, nets)) == set(pins(use(name))), (ref, set(pins(use(name))) ^ set(map(str, nets)))
        place(ref, name, val, fp, snap(x), snap(y), nets)
    x, y = snap(244), snap(104); place("#FLG01", "PWR_FLAG", "PWR_FLAG", "", x, y, {1: "x"}, True)
    body.append(["wire", ["pts", ["xy", f"{x:.4f}", f"{y:.4f}"], ["xy", f"{x:.4f}", f"{y+2.54:.4f}"]], ["stroke", ["width", "0"], ["type", "default"]], ["uuid", uid("wflg")]])
    body.append(["label", '"+3V3A"', ["at", f"{x:.4f}", f"{y+2.54:.4f}", "270"], ["effects", ["font", ["size", "1.27", "1.27"]], ["justify", "right", "bottom"]], ["uuid", uid("lflg")]])
    for i, (x, y, t) in enumerate(TITLES): body.append(["text", q(t), ["exclude_from_sim", "no"], ["at", str(x), str(y), "0"], ["effects", ["font", ["size", "3", "3"], ["thickness", "0.5"], ["bold", "yes"]], ["justify", "left"]], ["uuid", uid(f"t{i}")]])
    libs = []
    for k, s in SYM.items(): s = json.loads(json.dumps(s)); s[1] = q(f"{LIB}:{k}"); libs.append(s)
    sch = ["kicad_sch", ["version", "20250114"], ["generator", '"eeschema"'], ["generator_version", '"9.0"'], ["uuid", root], ["paper", '"A3"'], ["title_block", ["title", '"Fan test stand"'], ["date", '"2026-12-24"'], ["rev", '"A"']], ["lib_symbols", *libs], *body, ["sheet_instances", ["path", '"/"', ["page", '"1"']]], ["embedded_fonts", "no"]]
    (D/"teststand.kicad_sch").write_text(dump(sch).strip()+"\n")
    (D/"teststand.kicad_sym").write_text(dump(["kicad_symbol_lib", ["version", "20241209"], ["generator", '"kicad_symbol_editor"'], ["generator_version", '"9.0"'], *SYM.values()]).strip()+"\n")
    (D/"sym-lib-table").write_text(f'(sym_lib_table (version 7) (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{LIB}.kicad_sym")(options "")(descr "")))\n')
    (D/"fp-lib-table").write_text(f'(fp_lib_table (version 7) (lib (name "{LIB}")(type "KiCad")(uri "${{KIPRJMOD}}/{LIB}.pretty")(options "")(descr "")))\n')
PRO = {"board": {"design_settings": {"rules": {"min_clearance": 0.15, "min_track_width": 0.2, "min_copper_edge_clearance": 0.4, "min_via_diameter": 0.6, "min_through_hole_diameter": 0.3}}},
       "meta": {"filename": "teststand.kicad_pro", "version": 3}, "net_settings": {"classes": [{"name": "Default", "clearance": 0.2, "track_width": 0.25, "via_diameter": 0.7, "via_drill": 0.35}], "meta": {"version": 4}}, "schematic": {"meta": {"version": 1}}, "sheets": []}
if __name__ == "__main__":
    build(); (D/"teststand.kicad_pro").write_text(json.dumps(PRO, indent=1)+"\n")
