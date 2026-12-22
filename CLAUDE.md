# bones_viewer

Read **HANDOFF.md** first: it describes the whole human-skeleton project (206 separate bones in Blender, sources,
rigs/movements, tests, known limitations, gotchas).

- The working models (.blend, ~400 MB) are NOT in this repo. They live at
  `C:/Users/USER/Desktop/coding/claude_code_project/blender/testing_25_11_2026_*/`; the final one is
  `testing_25_11_2026_9_full/human_skeleton_full.blend`.
- `scripts/` is a snapshot copy of the build/rig/test scripts. The originals in the blender folders are the ones that
  run: they use absolute paths into those folders.
- Research rule: whenever the user asks for research, run 3 parallel subagents with differently worded prompts, tag
  claims VERIFIED/UNVERIFIED, settle disagreements against primary sources, fact-check builds with 3 more agents, and
  tell the user which disagreements were found and how they were resolved.
- Never touch the user's live Blender; build headless (`D:/blender.exe -b file --python script.py`) and save under new names.
- Muscle layer (2026-12-06): `models/human_skeleton_muscles.blend` (657 MB, gitignored) = skeleton + arm/leg/trunk muscles
  rigged to the bones. Status, test numbers and limitations: `muscles/PROGRESS.md`; renders in `muscles/renders/`;
  script snapshot in `scripts/10_muscles/` (originals run from `blender/testing_25_11_2026_10_muscles/`).
