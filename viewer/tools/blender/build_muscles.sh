#!/usr/bin/env bash
# Rebuild the muscle viewer's model and data from the muscle .blend (never touches the .blend).
#   bash tools/blender/build_muscles.sh "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_10_muscles/human_skeleton_muscles.blend"
set -euo pipefail
BLEND="$1"; BLENDER="${BLENDER:-D:/blender.exe}"
cd "$(dirname "$0")/../.."
mkdir -p build
"$BLENDER" -b --factory-startup "$BLEND" --python tools/blender/export_muscles.py -- build/muscles_raw.glb
npx --yes gltfpack@0.25.0 -i build/muscles_raw.glb -o public/models/muscles.glb -cc -kn -ke
npx --yes gltfpack@0.25.0 -i build/muscles_raw.glb -o public/models/muscles_lite.glb -cc -kn -ke -si 0.5
node tools/build_muscle_data.mjs
