#!/usr/bin/env bash
# Rebuild everything that is not kept in git.   ./build.sh          CAD, bending models, 3D views, web pages
#                                                ./build.sh tests    the same, then all flight studies
# JOBS=8 ./build.sh limits how many things run at once. The default is all cores but two.
set -euo pipefail; cd "$(dirname "$0")"
studies=(); [ "${1:-}" = tests ] && studies=(failures robust engines metals deadfan experiments)
n=0; total=$((7+${#studies[@]})); now="starting"
step(){ n=$((n+1)); now=$1; echo; echo "[$n/$total] $(date +%H:%M:%S)  $1"; }
# say something every 30 s, so a quiet step does not look stuck
(while sleep 30 >/dev/null 2>&1; do echo "      ... still working, $((SECONDS/60)) min $((SECONDS%60)) s since the start"; done) & beat=$!
finish(){ code=$?; kill "$beat" 2>/dev/null || true; [ "$code" = 0 ] || { echo; echo "STOPPED at step $n of $total: $now (exit code $code)"; }; }
trap finish EXIT; trap 'exit 130' INT TERM

step "Setting up Python in .venv"
.venv/bin/python -m pip --version >/dev/null 2>&1 || python3 -m venv --clear .venv    # also repairs a half-made one
step "Installing the CAD library (a large download the first time)"
.venv/bin/python -m pip install -r requirements.txt | grep -v "already satisfied" || true
.venv/bin/python -c "import cadquery, scipy"
mkdir -p cad/out fem/out
step "Building the CAD model"
.venv/bin/python cad/wingsuit.py > cad/out/build.log          # also adds the airflow results to sim.json
step "Working out how the blades bend: 6 materials at 3 thicknesses"
.venv/bin/python fem/wing.py all; .venv/bin/python fem/web.py
step "Building the 3D views"
(cd viewer && npm ci && npm run build)
step "Checking the simulator: every line should say ok"
node sim/test.js
for s in ${studies[@]+"${studies[@]}"}; do step "Flight study: $s (prints its results at the end)"; node "sim/$s.js"; done
step "Building the web pages"
.venv/bin/python cad/site.py
echo; echo "ALL DONE in $((SECONDS/60)) min $((SECONDS%60)) s"
echo "Pages: cad/out/site/index.html (CAD) and cad/out/simsite/index.html (simulator)."
echo "View them with: python3 -m http.server -d cad/out 8000"
