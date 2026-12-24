#!/usr/bin/env bash
# Rebuild the vessel viewer's model and data from the vessel .blend (never touches the .blend).
#   bash tools/blender/build_vessels.sh "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_11_vessels/human_skeleton_vessels.blend"
set -euo pipefail
BLEND="$1"; BLENDER="${BLENDER:-D:/blender.exe}"
cd "$(dirname "$0")/../.."
mkdir -p build
"$BLENDER" -b --factory-startup "$BLEND" --python tools/blender/export_vessels.py -- build/vessels_raw.glb
npx --yes gltfpack@0.25.0 -i build/vessels_raw.glb -o public/models/vessels.glb -cc -kn -ke
npx --yes gltfpack@0.25.0 -i build/vessels_raw.glb -o public/models/vessels_lite.glb -cc -kn -ke -si 0.5
node tools/build_vessel_data.mjs
