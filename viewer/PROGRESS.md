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
- [x] e2e run 1: 12/18; run 2: 15/18 (fixed panel overlap via camera view offset, quiz reveal, Esc, target size, contrast, SW Vary)
- [x] 3-agent fact-check done (A anatomy, B licensing, C plan+code). Fixes applied:
  - articulations now from geometry (tools/contacts.mjs, 6 mm, same-digit rule), symmetric; concept art lists extended
  - SW precache built from files on disk (closeBundle); content hash version; 127.0.0.1 allowed; first-visit model caching
  - GLB asset.copyright with full credit + URIs; HipBone UBERON 0001272; LICENSE + public/licenses; CREDITS.txt feet
  - credits.html: limitations split donor/model + completed from HANDOFF §9; feet x0.962; hand/foot rescale; sesamoids procedural; lite numbers
  - quiz asks only clickable bones; dblclick blocked in quiz; labels limit 60; selected+faded material; drawer inert; search fixes; +Z anterior test
- Deviations kept (documented): concepts.json has no landmarks/ossification/clinical fields with per-field sources (PLAN asked); not deployed; no real-phone test
- [x] e2e run 3: 18/18; run 4 (after phone bottom-sheet pan): 18/18. Unit 17/17.
- [x] commit + push to claude/laughing-ramanujan-rswkya

## Open (needs the user / their PC)
- Update the CREDITS text block inside the .blend (patch6.py source) to name the feet as CC BY-SA, like CREDITS.txt now does.
- Test on a real mid-range phone (only emulated here, software GPU).
- Hosting (2026-12-04): built site pushed to branch `gh-pages` (dist + .nojekyll). Making the repo public and enabling
  Pages are blocked from the cloud session (settings API refused), so the user does: Settings > General > Change visibility
  > Public, then Settings > Pages > Deploy from branch `gh-pages` / root. URL: https://yaya9982.github.io/bones_viewer/
  To redeploy: `npm run build`, copy dist/ (+ .nojekyll) to the gh-pages branch, push.
  claude.ai artifacts can't host it (.glb not a served type).
- Optional: rebuild hands/feet from BP3D 4.0 OBJs so only CC8-10 stay BY-SA; add landmarks/ossification/clinical content with sources.
