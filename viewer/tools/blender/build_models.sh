#!/usr/bin/env bash
# Rebuild the web models from the final .blend (run on the PC that has Blender and the model; never touches the .blend).
#   bash tools/blender/build_models.sh "C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_9_full/human_skeleton_full.blend"
# Steps: Blender headless export (size-tiered decimation, ~860k tris) -> gltfpack meshopt (-kn -ke keeps one node per bone)
#        -> split into CC BY / CC BY-SA files with tools/split_glb.mjs.
set -euo pipefail
BLEND="$1"; BLENDER="${BLENDER:-D:/blender.exe}"
cd "$(dirname "$0")/../.."
mkdir -p build
"$BLENDER" -b "$BLEND" --python tools/blender/export_glb.py -- build/raw.glb ALL
npx --yes gltfpack@0.25.0 -i build/raw.glb -o build/full.glb -cc -kn -ke
npx --yes gltfpack@0.25.0 -i build/raw.glb -o build/full_lite.glb -cc -kn -ke -si 0.5
node tools/build_data.mjs
node tools/split_glb.mjs build/full.glb public/models/skeleton
node tools/split_glb.mjs build/full_lite.glb public/models/skeleton_lite
node tools/compare_glb.mjs build/full.glb public/models/skeleton.glb public/models/skeleton_bysa.glb
