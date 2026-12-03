# Web skeleton viewer: research synthesis and plan (2026-12-03)

Sources:
- `a1.md`: engine and pipeline, with export experiments.
- `a2.md`: product, content and licensing, with an FMA/Wikidata mapping of the real object names.
- `a3/a3.md`: measurements, decimation tests and a working proof of concept in `a3/poc/`.

Each agent tagged its claims VERIFIED, MEASURED or UNVERIFIED.

## Where the three agree

**Stack:**
- Use **three.js** (MIT). Measured on a minimal app: 196 KB gzipped, against Babylon at 931 KB and PlayCanvas at 559 KB.
- **`<model-viewer>` is ruled out.** It has no per-bone pick or hide API (VERIFIED in its API docs).
- The proof of concept already runs: three.js, OrbitControls, raycast picking, highlight, info popup and region isolate.

**One object per bone:**
- Keep one node per bone in the GLB.
- With 287 draw calls the full body still ran at 60 fps under phone-like CPU and network throttling (MEASURED).
- **gltfpack must run with `-kn -ke`.** Without them it merges all bones into one mesh and clicking breaks (found by A1 and A3).

**Compression:** use **meshopt (`gltfpack -cc`) plus gzip**, not Draco.
- Full body: 2.64 MB, which gzips to 1.81 MB; the same body with Draco is 2.26 MB gzipped.
- Draco decodes about 7× slower (1.9 s against 0.28 s).

**Decimation:**
- The Blender file is far denser than its 2 mm MRI source: 26.9 M triangles, measured. The handoff said 25 M; corrected.
- About **860k triangles for the whole body** keeps the error at about 0.3 mm, with no canal or foramen closing (MEASURED).
- A phone version would be about 430k triangles.

**No joint movement in version 1:**
- Blender drivers don't export to glTF (VERIFIED, Blender manual).
- The bone nodes are kept, so motion can be added later by baking one animation clip per joint.

**Licensing:**
- Show a credits page, plus a source line in each info panel.
- Don't encrypt or DRM the meshes: CC BY 4.0 forbids it (VERIFIED).
- Keep the **CC BY-SA parts (hands, feet, costal cartilages 8-10) in their own GLB** under their own licence. The viewer code is very likely not affected by ShareAlike (inference; it depends on the country).

## Disagreements and how they were settled

| Point | A1 | A3 | Decision |
|---|---|---|---|
| Desktop triangle budget | 1-2 M | 860k | **860k.** A3 measured the error (0.3 mm); more triangles add nothing the 2 mm source can show. |
| Minimum triangles for tiny bones | 2,000 floor (a fingertip looked faceted at plain 0.03) | 600 for tiny bones (error 0.02-0.19 mm) | **1,000 for phalanges and carpals, 600 for ossicles and teeth.** In A1's renders the facets came from Blender's Collapse decimation. A3 used meshopt, whose 600-triangle renders look clean except for a slightly blunt phalanx tip. |
| One file or per-region files | Overview file plus a detail file loaded per region | One 2.6 MB file is enough | **One overview file** (it loads in 0.4 s on desktop and 3.4 s throttled) **plus one separate CC BY-SA file**. Per-region detail only if students ask for closer zoom. |
| Picking acceleration (three-mesh-bvh) | Use it | Not needed (3.5 ms desktop, 20-28 ms per tap throttled) | **Leave it out of v1**; add it if taps feel slow on real phones. |
| Camera framing | camera-controls library (`fitToBox`) | Plain OrbitControls with its own framing (works in the proof of concept) | **OrbitControls.** One less dependency. |
| Loading three.js | Vite bundle | CDN script tag in the proof of concept | **Vite bundle, self-hosted.** A2: no third-party CDN, for student privacy and offline use. |

Other things the research uncovered:
- **The content source in my brief was wrong.** OpenStax Anatomy & Physiology is **CC BY-NC-SA 4.0**, not CC BY (VERIFIED by A2 on both editions). Leave it out unless the site stays non-commercial.
- **Hosting:** A3 tested GitHub Pages and it works. The GLBs are well under the 100 MB per-file limit, so plain git commits are fine; Git LFS doesn't work with Pages.
  - Caveat from me (UNVERIFIED, from memory): Pages for a **private** repo needs a paid GitHub plan. `bones_viewer` is private, so either make the site repo public or use Cloudflare Pages, which A3 found also fine.

## Info pop-up content

Data files:
- `structures.json`: one record per Blender object. Fields: layer, region, side, FMA and Wikidata ids, mesh source and licence.
- `concepts.json`: one record shared by left and right. Fields: English and Latin names, description, landmarks, articulations, ossification and clinical notes, **each field with a source**.

Filling it:
- **228 of 287 objects map automatically** to FMA ids (A2's `a2/map_fma.py`).
- The ids, TA2 numbers, Latin names and Wikipedia links come from Wikidata (CC0) via `a2/wikidata_xref.py`.
- About 60 objects need manual entries: coccyx, manubrium, ossicles, sesamoids, discs and cartilages.

Writing the descriptions:
- Write them ourselves, or adapt Gray's Anatomy 1918 (public domain).
- Wikipedia text is CC BY-SA, so copying it would make the content file share-alike.

Still unverified: the licence terms of FMA and of TA2 (both sites were unreachable).

**Muscles and vessels later:** BodyParts3D already has them with FMA ids, so they will slot in as another `layer` value.

## MVP features (A2, checked against BioDigital and Visible Body)
1. Orbit, zoom and reset.
2. Region presets (skull, spine, thorax, arm, hand, pelvis, leg, foot) that isolate and frame the region.
3. Click a bone: it is highlighted and the info panel opens.
4. Hide, isolate, fade (x-ray) and show all.
5. Search in English and Latin, plus a bone tree. The tree is also the keyboard and screen-reader route.
6. Left/right aware labels toggle.
7. A "Find the bone" quiz, with progress kept only in the browser.
8. Credits page, offline caching (PWA), no analytics.

## Build plan
1. **Blender export script** (headless, reads the final .blend):
   - Write `bone_id`, `region`, `side` and `licence` custom properties onto each bone.
   - Decimate per tier.
   - Export one plain GLB for the CC BY parts and one for the CC BY-SA parts, with extras on and full collection hierarchy off. Exporting with full hierarchy duplicated every mesh (A1).
2. Run `gltfpack -cc -kn -ke` on both GLBs.
3. Build the `structures.json` and `concepts.json` generators from A2's scripts, then write the ~60 manual entries and the descriptions.
4. Vite app: three.js viewer, info panel, region presets, hide/isolate/fade, search and tree, credits.
5. Test:
   - picking on every bone (script);
   - load and fps under throttling;
   - **a real mid-range phone (not yet done)**;
   - keyboard and screen-reader checks.
6. Fact-check the build with 3 agents, per the project rule.
7. Deploy as a static site: public GitHub Pages or Cloudflare Pages.
