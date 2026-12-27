# Metal wingsuit

A 2 ft tall flying model of a metal wing suit: ten overlapping metal blades, eighteen small electric fans under them and two in the feet. It exists as a CAD model, a wing bending model and a flight simulator. Nothing has been built or flown.

![The CAD model in level flight](docs/cad.jpg)

`./build.sh` makes everything that is not kept in git. It needs Python 3 with venv, Node 22 or so, npm and an internet connection. `./build.sh tests` runs all the flight studies too.

## Results

All from the CAD and the simulator. Treat performance as good to about 25%: the simulator has ideal sensors and textbook air loads, and the thrust of a real fan has not been measured.

| | |
| --- | --- |
| Take-off weight | 6.47 kg |
| Full thrust, assuming 625 g per fan | 12.4 kgf, 1.9 times the weight |
| Span, wing area | 1.48 m, 0.42 m² |
| Slowest balanced cruise | 19 to 20 m/s |
| Endurance | about 2.3 min in hover, 8.5 min in calm cruise |
| Range in calm air | about 8 km on a full battery, with take-off and landing |
| Wind | 70 of 70 flights landed in up to 8 m/s, 4 of 10 at 10 m/s |

![The flight simulator, in the browser](docs/simulator.jpg)

### When something breaks

One fault a flight, in 4 m/s wind with gusts, four flights at each of four moments: hovering at 3 m, climbing, cruising and landing. From `node sim/failures.js`.

| Fault | Landed | Parachute | Verdict |
| --- | --- | --- | --- |
| Any one fan dead (`sim/deadfan.js`, cruise only) | 80/80 | | Fine, if the computer is told. Also 4/4 with three or four dead on one wing |
| One of 4 batteries, shared between wings | 16/16 | 0 | The chosen layout |
| One of 4 batteries, all its fans on one wing | 4/16 | 0 | Only the hover survives. Each battery must feed both wings |
| One of 2 batteries, shared between wings | 4/16 | 6 | Why there are four |
| One of 2 batteries, one per wing | 0/16 | 8 | Never wire it this way |
| One blade jams shut | 16/16 | 0 | Fine |
| One blade servo runs away, then is switched off | 16/16 | 0 | The spring closes it |
| One blade jams where it is | 13/16 | 0 | Three climbs were still in the air or crashed when time ran out |
| One blade jams fully open | 8/16 | 8 | Lands from the hover and the approach. Climb and cruise need the parachute, even when the computer is told |
| All front blades on one wing jam shut | 0/16, or 15/16 if told | 5 | Why each blade now has its own servo |
| All front blades on one wing jam open | 5/16, also if told | 10 | Same |
| One foot nozzle jams straight, or where it is | 16/16 | 0 | Fine |
| One foot servo runs away, then is switched off | 15/16 | 1 | The spring centres it |
| One foot nozzle jams at 30°, computer not told | 1/16 | 12 | The other nozzle cannot steer against it |
| One foot nozzle jams at 20° or 30°, computer told | 16/16 | 0 | It switches that nozzle's fan off and steers with the other. Needs a position sensor on each nozzle |
| Both foot nozzles jam straight | 0/16, or 4/16 if told | 10 | Needs two separate failures, now that each has its own servo |
| Both foot nozzles jam at 30° | 0/16 | 12 | Same |
| Computer stops for 0.3 s or less | 16/16 | 0 | A fast switch-over is enough |
| Computer stops for 1 s | 14/16 | 2 | |
| Computer stops for 2 s, or for good | 0/16 | 12 | The other four crash in the 3 m hover, too low for the parachute |
| All fans stop, computer still on | 0/16 | 12 | Same |

## CAD

The model is Python code. No CAD program is needed.

```sh
python3 -m venv .venv && .venv/bin/pip install cadquery
.venv/bin/python cad/wingsuit.py            # writes cad/out/: STEP files, mesh, weight report
.venv/bin/python cad/wingsuit.py check 30   # looks for collisions with the blades open 30 degrees
(cd viewer && npm ci && npm run build) # bundles the 3D views
.venv/bin/python cad/site.py                # builds the web pages: cad/out/site/ and cad/out/simsite/
```

`cad/out/wingsuit.step` is the whole assembly and `cad/out/parts/` has single parts. Both open in Fusion, FreeCAD or SolidWorks. `cad/out/` is generated, so git ignores it. `cad/viewer.html` is the template for the 3D viewer page and `viewer/src/studio.js` draws it. `cad/figure.py` makes the smooth figure you see. Weight and balance use a simpler solid.

`site.py` needs the results from the bending model and the flight studies below.

## Wing bending

```sh
.venv/bin/python fem/test_shell.py           # checks the bending elements against textbook cases
.venv/bin/python fem/wing.py al6061 0.4      # one metal and thickness: weight, bending, stress, flutter speed
.venv/bin/python fem/wing.py all             # all six materials at three thicknesses, a few minutes
.venv/bin/python fem/web.py                  # packs the results for the simulator
```

The wing is modelled as thin shells and beams, with air loads from a vortex lattice (`fem/vlm.py`). Flutter speeds leave out wake effects and the mass of the moving air, so they are rough.

## Test stand

Sized for one 50 mm fan, the size now in the CAD. Holds the fan on a load cell and measures thrust, current, voltage, speed and temperature. Fan and load cell sizes come from shop listings, so measure the real parts and change the numbers at the top of `stand/stand.py` before printing.

```sh
.venv/bin/python stand/stand.py            # writes stand/out/: STEP assembly and STL files to print
.venv/bin/python stand/stand.py check 20   # looks for collisions with the test blade tilted 20 degrees
cd pcb/teststand
python3 make_sch.py                        # writes the KiCad schematic from the parts table in the script
python3 make_pcb.py                        # places and routes the board, about 30 s. Needs KiCad 10
python3 ../../stand/site.py                # builds the web page: stand/out/site/
```

Running `make_pcb.py` replaces the board file, so copy it first if you have edited it by hand in KiCad. Order the board in 2 oz copper. The parts in `pcb/teststand/sym` and `teststand.pretty` come from the KiCad 10.0.8 libraries (CC-BY-SA 4.0 with the KiCad exception).

![The test stand](docs/stand.jpg)

## Simulator

Physics and autopilot are plain JavaScript in `sim/physics.js`. They read weight, balance and fan positions from `cad/out/sim.json`, so build the CAD first.

```sh
node sim/test.js          # physics checks and full flights
node sim/experiments.js   # flap, solar and wind tests
node sim/metals.js        # flies every blade material with the wings bending
node sim/engines.js       # 50 mm fans, 40 mm fans, or 40 mm plus hidden lift jets
node sim/robust.js        # flies aircraft that differ from what the autopilot expects
node sim/deadfan.js       # stops fans in cruise
node sim/failures.js      # breaks batteries, servos and the computer in flight
node sim/checks/range.js  # one-off checks: range, cruise power, strong wind, jammed foot nozzle, bigger wings
.venv/bin/python cad/site.py && python3 -m http.server -d cad/out/simsite 8080   # fly it in a browser
```

## Farline

![Seven, the winged robot](docs/seven.jpg)

Seven, a robot with the same folding blades, stars in a short ink-style film drawn with three.js. The code is in `farline/`, and the models are in `farline/out/` as `.glb` files. Seven is also the subject of a [live path tracer on an FPGA](https://github.com/dbrad03/FPGA-GGX-Sampler). `farline/render.mjs` makes the film; it needs Playwright and ffmpeg.

## Safety

Twenty fans and a large lithium battery can cut and burn. Test one fan at a time in a guarded stand, tether every early flight, and keep people clear. Nothing here is designed to carry a person.
