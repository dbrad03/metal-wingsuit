"""Build the test stand page in stand/out/site/.  Run stand.py and pcb/teststand/make_pcb.py first."""
import shutil, subprocess
from pathlib import Path
from PIL import Image
d = Path(__file__).parent; site = d/"out"/"site"; site.mkdir(parents=True, exist_ok=True); tmp = d/"out"/"board_raw.png"
subprocess.run(["kicad-cli", "pcb", "render", "--side", "top", "--quality", "basic", "--background", "transparent", "-w", "1500", "--height", "1060", "-o", str(tmp), str(d.parent/"pcb/teststand/teststand.kicad_pcb")], check=True, capture_output=True)
im = Image.open(tmp).convert("RGBA"); im = im.crop(im.getchannel("A").getbbox()); im.save(site/"board.png", optimize=True)
h = (d/"page.html").read_text().replace('width="1100" height="780"', f'width="{im.width}" height="{im.height}"'); (site/"index.html").write_text(h); shutil.copy(d/"out"/"mesh.json", site/"mesh.json")
