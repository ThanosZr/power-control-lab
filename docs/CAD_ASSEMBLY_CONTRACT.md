# CAD-T014 — Assembly document, instances and rigid transforms

Revision 0.18 · 29/11/2026 · D042 · isolated C4 slice · Work Mode / SOL.

The certified T013 parent is `a9b21155d1fa4f42d89155a004ccc36cd4398cd6`, tree `af1a316fcfd1312c66648e4348f6b644e25a8c2d`, [CI 46109448535](https://github.com/ThanosZr/power-control-lab/actions/runs/46109448535) (actual run head/tree, four successful jobs, UI checkout SHA and explicit real T013 native/browser PASS). New branch `lab-cad-0.14.0-assemblies`. Pinned 5.0.7 source `dab82e5ff2e6da4bde09e4a38aab32edfffe6d51`; no PCL integration or main/base change. Both actual private gates remain open; isolated public/synthetic work only.

## Versioned definition and placement contract

Assembly schema **1** is a separate document kind, not a renumbering of the part feature schemas 1–5. An ordered flat list of independent part definitions embeds the existing native feature documents. Instances refer to a part by stable ID and store only a proper rigid transform. A part can have no references, or several independently placed references. No cross-part feature references, subassemblies, mates, implicit alignment, scaling, reflection, or shear. This slice does not compute collisions/intersections or constrain a free instance; an unconstrained pose has six rigid DOF (no mate solver yet).

```json
{
  "kind": "cad-assembly",
  "schema": 1,
  "units": "mm",
  "parts": [{"id": "Pin", "document": {
    "schema": 5, "units": "mm", "features": [
      {"id": "profile", "op": "sketch", "model": {
        "schema": 1, "points": [{"id":"p","x":0,"y":0}],
        "lines": [], "circles": [{"id":"c","center":"p","radius":5}],
        "constraints": [{"id":"fixed","type":"fixed","point":"p","x":0,"y":0},
                        {"id":"radius","type":"radius","circle":"c","value":5}]
      }},
      {"id": "solid", "op": "extrude", "profile": "profile", "depth_mm": 20}
    ], "output": "solid"
  }}],
  "instances": [{"id": "PinA", "part": "Pin", "transform": {
    "translation_mm": [0, 0, 0], "quaternion_xyzw": [0, 0, 0, 1]
  }}]
}
```

The example above is a valid minimal assembly with one native pin. The executable sample supplies a native 30×20×10 mm block and native radius-5, length-20 mm pin. A second block reference is translated by (68,10,0) mm and rotated +90° about Z. Expected block volume = 6000 mm³, pin = 500π mm³, rotated block centroid = (58,25,5) mm. Exact native assembly definition results are distinct from any display triangulation.

- Right-handed coordinates, active rotations of column vectors, quaternion XYZW. World point = R(q)·local point + t. Norm 1 within 1e-9; only tolerated rounding is normalized. `q` and `-q` represent the same pose. Translation norm ≤ 100000 mm. No invalid matrices accepted from the document. Exposed resolved matrix is column-major homogeneous 4×4, matching WebGL, and is derived, not serialized in the saved document. `compose(parent, local)` and `inverse()` independently tested against analytic examples and native OCP reference transformation (`gp_Trsf`, `BRepBuilderAPI_Transform`, BRep validity and volume properties). Composition that exceeds document bounds is rejected.
- IDs unique within their respective part or instance namespace (bounded 64-character ASCII identifier). Strict fields, schema/units, no dangling part references, no nullable/implicit pose. Empty assembly legal. Limits: 8 part definitions, 64 instances, 48 total feature entries, 64 KiB saved assembly, one 60 s operation budget, 8 MiB encoded unique intermediate result cache, 2 MiB unique display geometry, 1 million placed display triangles, existing per-recipe native limits. These are logical payload/complexity limits, not observed physical RAM/GPU capacity.
- Part feature outputs remain exact native single solids; the underlying T013 worker solves/validates/replays real native recipes. Volume and centroid are native per part, transformed centroid is computed by the rigid placement. The reported `instance_volume_sum_mm3` sums each occurrence, not a Boolean union or mass. Assemblies may overlap. No transformed BRep copies are stored per occurrence; exact native mass-property reference test independently verifies rigid placement. No STEP assembly export or collision claim.

## Revision, reuse and UI contract

`Assembly` reuses T009 optimistic transaction and T011 loopback command/cancel protocol. Validation precedes native regeneration; immutable committed cache is detached from candidate writes; cancellation/deadline arrives at the actual child worker. Publish only after revision CAS and cancellation recheck. Failed or stale edits preserve definitions, native results, placements and undo/redo. Save stores document only; open regenerates native geometry and clears history. Undo/redo bounded by T009's 12 checkpoints. `regeneration.rebuilt/reused` is per part definition for the last committed change; `feature_regeneration` is the last native build of that definition. An unchanged no-op preserves revision/state.

Part definition cache uses full canonical part JSON, with reuse across equivalent definitions and incremental T013 feature cache within changed definitions. Output geometry identity is inherited from resolved native recipe. One mesh per unique output key in snapshot, instance records contain key, transform matrix and native-derived world centroid. Move, rotate, add, duplicate, remove or rebind an instance without calling native regeneration for unchanged definitions. Editing one definition updates all its references atomically and reuses other native definitions. No implicit mutation of its references' poses. The loopback-only demo does not write files on the server; Save downloads the JSON and Open uses a user-selected file. A JSON inspector accepts the existing part feature definitions; this is not yet the unified sketch/part/assembly editor.

Run from repository root in the pinned native environment:

```sh
python -m pip install -r experiments/cad_t007/requirements-native.txt
python -m experiments.cad_t014.server
```

Use the printed loopback URL. Left drag orbit; shift/right drag pan; wheel zoom; F fit; click mesh or instance tree to select. Inspect/modify translation and quaternion (or convert axis/angle), add/duplicate/remove/rebind instances, edit or clone definitions via JSON, undo/redo, save/open. An invalid quaternion or native definition is rejected without losing the last valid scene.

## GPU-first isolated renderer

The new `scene.mjs`/`renderer.mjs` reuse the pure T006 camera, native mesh validation and triangle hit routine, leaving the old viewport and tests byte-identical. CPU prepares geometry once per native output key. One retained VAO and three static vertex/normal/index buffers per visible key; one separate dynamic instance buffer with four instanced matrix columns and selection flag, 68 bytes per instance. `drawElementsInstanced` submits one draw per distinct visible mesh; GLSL rotates normals and positions. No Three.js. Only changed instance batches update with `bufferSubData`; reallocates dynamic capacity geometrically only when needed. Camera orbit, pan and zoom alter uniforms, not geometry or poses; event-driven rendering. Conservative transformed bounding spheres and scene origin rebasing support fit and Float32 coordinates. Picking inverse-transforms the world ray into each candidate's local mesh, tests nearest positive distance with stable instance ID, and uses spheres to prune; no CPU-transformed per-instance mesh copies. Graphics context loss/restore and release clean up GPU resources. In test, 64 occurrences of one mesh submit one draw per frame; one geometry upload, no new uploads for camera movement, only pose updates on placement/selection. These are structural call counts, not frame-time or physical-GPU throughput measurements.

## Verification

```sh
python -m unittest experiments.cad_t014.test_assembly -v
node --test experiments/cad_t014/test_scene.mjs
PYTHON=python node experiments/cad_t014/test_browser.cjs
```

The dedicated existing Playwright CI job adds a CAD-conditional T014 step without deleting or weakening any preceding checks. Real browser test uses the actual OCCT loopback server, checks actual instanced draws and GL errors, picks the rotated occurrence by projected screen center, moves and rotates it without geometry uploads, validates rollback, duplicates/adds/removes, edits shared native definition, verifies native volume for all references, cancellation, undo/redo, save/open and screenshot `ui-out/cad_t014_assemblies.png`. Chromium available only as broken local wrapper (actual executable absent); CI is required for real-browser PASS. No claim of local browser pass, hardware GPU throughput, integration or final exact-SHA certification based on the parent. Local Python T014 12/12 (15.099 s, including actual loopback HTTP and legacy schemas 1–4), earlier isolated CAD Python 70/70 (425.624 s), Node 26/26 (5 new and 21 prior). Actual native mesh projection/picking of BlockB locally cross-checked with the pure camera function. Entire pinned engine/runtime tree unchanged; full PCL checks and CODEMAP/API are CI gates, not claimed as local reruns. Actual CI must be checked by final SHA and dedicated native/browser logs.

## D036 and later Opus/Fable optimization review (not delegated)

1. The stable assembly/part/instance identity and explicit local-to-world SE(3) convention are the intended boundary for subsequent mates, frame ports, Motion Simulation, time-scaled playback and Digital Twin. Define subassembly DAG scope, stable occurrence paths, grounded frames/DoF, joint coordinates, contact/friction and independent pose streams before dynamics. Distinguish design revisions from simulation timestamps, do not mutate CAD history for every physics frame. Add physical mass/inertia, spatial transforms, frame conventions and actual mechanics only with independent analytic/native verification. D036 retains GPU-first portable multiphysics including ROM/FRM vs FEA, CPU reference/fallback, electrical/mechanical/thermal coupling and measured real-time targets; renderer is independent of live/pre-rendered physics.
2. Profile repeated part buffers and CPU/GPU upload bytes, draw calls, 1/10/64/1000+ occurrences, warm/cold rebuild, p50/p95 pose edit, selection, pan/zoom, frame pacing, context restore and peak CPU/GPU memory across real vendors. Current 64-instance bounded prototype has structural proof, not a performance extrapolation. Compare WebGL2 to WebGPU/wgpu portable pipeline, storage buffers, indirect/culling paths and batched per-frame updates without changing exact geometry.
3. Cache byte accounting is encoded result size, not RSS. Native worker still replays bounded part feature recipes and caches display outputs, not durable exact BRep handles. Investigate worker-owned BRep/cache lifecycle, reference count/LRU, dependency invalidation by kernel version/tolerance/material, parallelism for independent part definitions, resource reservations and cancellation arbitration with existing PCL solver. Do not reuse wrong topology or native kernel state.
4. Optimize large assembly transport: revisioned geometry dictionary/deltas, binary typed buffers/transferables, spatial index/BVH for picking, partial pose/selection buffer updates, per-instance bounds/culling and multi-LOD meshes; keep exact properties independent of LOD. Current snapshot repeats geometry over HTTP and selection updates a whole changed instance batch; avoid geometry reparse/unnecessary copy even when native/GPU reuse already works. Check context loss, disposal, late packets, precision at long ranges and concurrent edits under genuine pressure.
5. Mates/grounding next (separate authorization and design/validation), not delivered here: constraint graph, analytic Jacobians, rank/singularities/overconstraint diagnostics, stable topology references, normalized units/scales and deterministic rollback. Physics and AI-assisted acceleration require verified reference models and error bounds. No PCL integration or private-gate bypass. C1 integration, STEP UI/assembly exchange, general topology naming and general multi-body patterns still open.
