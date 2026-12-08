Scan2BIM-Trust

An end-to-end prototype pipeline that converts synthetic industrial plant laser scans into 3D CAD/BIM components (pipe, elbow, valve, column, beam), cross-checks them against a P&ID graph, computes trust and multi-seed disagreement signals, and recommends optimal rescan positions.

Team Structure & Responsibilities

Mech (CAD, Specs & Engineering Review): Models ~10 standard industrial parts in SolidWorks, exports clean .obj meshes in metres via Blender, documents the part size catalog (catalog.md) and layout rules, provides a sample P&ID node-and-edge graph (pid_area.json), benchmarks a manual CAD modeling session (manual_timing.md), and reviews final pipeline flags (review_notes.md). (No VS Code or Python required—CSIT teammates assist with formatting/Git pushes if needed.)

CSIT 1 (Simulation & Synthetic Data): Maintains sim_data/make_scene.py, loads Mech's .obj meshes and catalog specs into an Open3D ray-casting simulator, models distance-dependent range noise and occlusions, and publishes frozen demo/hand-off files into samples/.

CSIT 2 (Machine Learning Pipeline): Loads scene_xx.npz point clouds, computes 3D geometric features and multi-seed model disagreement, clusters/fits instances, and outputs objects.json.

CSIT 3 (Verification, Rescan & Dashboard): Consumes CSIT 1's ground truth, P&ID graph, and scanner positions alongside CSIT 2's objects.json to run trust checks, flag high-priority components (elbows, valves, flanges), compute rescan viewpoints, and serve the Streamlit dashboard.

Repository Structure

scan2bim-trust/
├── README.md
├── .gitignore
├── mech_cad/                     # MECH: CAD meshes, catalog, P&ID, timing & review notes
│   ├── parts/                    # Clean, scaled .obj meshes exported via Blender (in metres)
│   ├── catalog.md                # Standard part sizes & realistic spacing/clearance rules
│   ├── pid_area.json             # Sample area P&ID node-and-edge graph
│   ├── manual_timing.md          # Stopwatch time for manual CAD modeling benchmark
│   └── review_notes.md           # Engineering validation of final trust & rescan flags
├── sim_data/                     # CSIT 1: Ray-casting simulator & scene generation
│   ├── make_scene.py
│   └── scenes/                   # Local generated scenes (large .npz files gitignored)
├── ml_pipeline/                  # CSIT 2: Segmentation, clustering, shape fitting & disagreement
│   └── ...
├── trust_dashboard/              # CSIT 3: Trust scoring, P&ID verification, rescan & Streamlit UI
│   └── ...
└── samples/                      # Shared frozen hand-off contracts & demo files
    ├── scene_01.npz
    ├── scene_01_gt.json
    ├── pid_01.json
    └── scanner_positions.json


Data Contracts & Conventions

Class IDs:

0: pipe

1: elbow

2: valve

3: column

4: beam

Units & IDs:

All spatial coordinates, radii, lengths, and .obj meshes must be in metres (m).

String IDs (e.g., "P1", "E1", "V1", "C1", "B1") are used in PLANT, scene_xx_gt.json, and pid_xx.json.

Integer indices (0..N-1 matching PLANT order) are stored in the object_id array inside scene_xx.npz.

Module Hand-Off Files:

Mech → CSIT 1: mech_cad/parts/*.obj, mech_cad/catalog.md, mech_cad/pid_area.json

CSIT 1 → CSIT 2: scene_xx.npz (arrays: xyz, object_id, cls, scanner)

CSIT 1 → CSIT 3: scene_xx_gt.json, pid_xx.json, scanner_positions.json

CSIT 2 → CSIT 3: objects.json (predicted IDs, class probabilities, centerlines, dimensions, point indices)

All → Mech: Final flags and dashboard outputs reviewed in mech_cad/review_notes.md

GitHub Workflow & Team Rules

Stay in Your Assigned Folder:

Mech: mech_cad/

CSIT 1: sim_data/ (and publishing agreed demo files to samples/)

CSIT 2: ml_pipeline/

CSIT 3: trust_dashboard/

Treat samples/ as a Frozen Contract: Do not rename keys, change file formats, or alter class ID mappings inside samples/ without notifying all teammates first.

Keep Heavy Files Out of Git: Large generated .npz point clouds and raw CAD project backups stay out of Git via .gitignore; commit only lightweight .obj meshes and verified samples/ files.

Use Role Branches & Prefixed Commits: Work on dedicated feature branches (e.g., mech/cad-and-specs, csit1/obj-raycast, csit2/model-seeds, csit3/trust-ui) and prefix commit messages with your role (e.g., mech: add scaled .obj valves and catalog.md).

No VS Code / Git Barrier for Mech: Mech can share .obj, .md, .json, or office files directly with any CSIT teammate at each checkpoint to place into mech_cad/ and push to GitHub.
