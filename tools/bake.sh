#!/bin/bash
# Rebuilds the island from layout.py. Usage: tools/bake.sh ASSETS WORK
#   ASSETS holds the Poly Haven downloads listed in the README (tex/, sky/, model/); WORK is a scratch folder.
# Needs: pip install numpy scipy scikit-image opencv-python fast-simplification embreex trimesh
set -e; cd "$(dirname "$0")/.."; A=$1; T=$2; mkdir -p "$T"
python tools/island.py "$A/tex" "$T/rock.npz" 0.18 & python tools/stonework.py "$A/tex" "$T/stone.npz" & python tools/cypress.py public/isle "$T/trees.npz" & wait
python tools/light.py "$A" "$T" public/isle 384
python tools/walk.py "$T/isle.npz" public/isle "$T/walk.png"
