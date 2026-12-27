"""Build the two web pages: cad/out/site/ (CAD viewer) and cad/out/simsite/ (flight simulator)."""
import json, shutil
from pathlib import Path
d = Path(__file__).parent; out = d/"out"; sim = d.parent/"sim"
site, fly = out/"site", out/"simsite"; site.mkdir(exist_ok=True); fly.mkdir(exist_ok=True)
rep = json.loads((out/"report.json").read_text())
name = dict(blade="Blades", fan="Wing fans", boot="Foot nozzles", drive="Hinges, arms", rib="Ribs", spar="Spars", cover="Spar covers", back="Back plate, sockets", pack="Pack shell", battery="Batteries", board="Flight computers", esc="Speed controllers", chute="Parachute pod", servo="Servos, springs", leg="Landing legs", figure="Figure")
rows = sorted(([name.get(k, k[0].upper()+k[1:]), round(v)] for k, v in rep["groups"].items()), key=lambda r: -r[1])
kg = f"{rep['total_g']/1000:.1f}"
h = (d/"viewer.html").read_text().replace("/*W*/", json.dumps(rows)[1:-1]).replace("/*TW*/", f"{rep['thrust_to_weight']:.2f}").replace("/*KG*/", kg)
h = h.replace("Where the weight goes", f"Where the {kg} kg goes")
(site/"index.html").write_text(h); shutil.copy(out/"mesh.json", site/"mesh.json"); shutil.copy(d.parent/"viewer/dist/studio.js", site/"studio.js")
fem = d.parent/"fem/out/web"; page = (sim/"page.html").read_text()
for k, f in (("RESULTS", sim/"results.json"), ("METALS", fem/"metals.json"), ("ROBUST", sim/"robust.json"), ("FLOWN", sim/"metals.json"), ("ENGINES", sim/"engines.json"), ("FAILURES", sim/"failures.json")): page = page.replace(f"/*{k}*/", f.read_text())
(fly/"index.html").write_text(page)
for f in (out/"mesh.json", out/"sim.json", sim/"physics.js", d.parent/"viewer/dist/scene.js", *fem.glob("*.bin")): shutil.copy(f, fly/f.name)
