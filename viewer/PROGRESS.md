# Web viewer build: progress log

Task (user, 2026-12-03): implement research/PLAN.md, run tests, Claude makes all decisions, continue across context resets.

## Decisions
- Claude codes the whole app alone (one coherent codebase; cold-start subagents would re-derive the research).
  Subagents are used only for the project-rule 3-agent fact-check after the build.
- The .blend is not reachable from the cloud container, so the models come from the research PoC GLBs
  (`research/a3/poc/full.glb` 860k tris, `full_phone.glb` 430k), already gltfpack'd (meshopt, quantized).
  `tools/split_glb.mjs` splits them into a CC BY file and a CC BY-SA file (hands, feet, CC8_10) and adds extras.
  `tools/blender/` holds the export script for rebuilding from the .blend on the user's PC (not runnable here).
- Stack: Vite 6 + three 0.170 (vanilla, no framework), OrbitControls, no three-mesh-bvh (PLAN), self-hosted, no CDN.
- Content: `data/concepts.json` (hand-written, CC BY 4.0) + generated `public/data/structures.json` (ids from Wikidata, CC0).
- Feet are treated as CC BY-SA (HANDOFF §5) although CREDITS.txt only names hands + CC8-10: flag to user.

## Steps
- [x] scaffold viewer/ (npm, vite)
- [x] concepts.json (76 concepts) + build_data.mjs -> structures.json (287, 206 bones verified)
- [x] split_glb.mjs -> public/models/*.glb (lossless, FILTER encoder: 1.84 MB gz total vs 1.81 single file)
- [x] app: viewer, picking, panel, presets, hide/isolate/fade, search+tree, labels, quiz, credits, PWA
- [x] unit tests 14/14 pass
- [ ] e2e (tests/e2e/run.mjs) first run in progress
- [ ] 3-agent fact-check, fixes
- [ ] commit + push to claude/laughing-ramanujan-rswkya
- fact-check agents A (anatomy), B (licensing), C (plan+code) launched in background 14:33
