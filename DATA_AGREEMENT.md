# Scan-to-BIM Synthetic Dataset Agreement (`sim_data`)

This document defines the data contract between the **Synthetic Raycasting & Scene Engine (`sim_data`)**, the **3D Perception / PointNet++ Training Pipeline**, and downstream **P&ID Topology & Uncertainty / Rescan Modules**.

---

## 1. Directory & File Naming Convention

All generated scenes live under `sim_data/scenes/` using explicit split prefixes so training, validation, and testing stay cleanly separated with zero leakage:

- **Training split:** `sim_data/scenes/train_<index>_<scenario>.npz` (plus matching `_gt.json` and `_scanners.json`)
- **Validation split:** `sim_data/scenes/val_<index>_<scenario>.npz` (plus matching `_gt.json` and `_scanners.json`)
- **Test split:** `sim_data/scenes/test_<index>_<scenario>.npz` (plus matching `_gt.json` and `_scanners.json`)

Example for one scene (`train_001_clear`):
- `sim_data/scenes/train_001_clear.npz`
- `sim_data/scenes/train_001_clear_gt.json`
- `sim_data/scenes/train_001_clear_scanners.json`

---

## 2. Coordinate System & Units

- **Spatial unit:** Meters (`m`). All mechanical `.STL` meshes exported in millimeters (`mm`) are scaled by `0.001` at scene generation time.
- **Coordinate frame:** Right-handed 3D Cartesian coordinates `(x, y, z)` in meters; rotations are specified in Euler roll-pitch-yaw (`rpy_deg`) in degrees unless otherwise noted.

---

## 3. Point Cloud Contract (`.npz`)

Each `.npz` file contains NumPy arrays representing surface ray-hit points from one or more simulated laser scanners:

| Key | Shape | Dtype | Description |
| :--- | :--- | :--- | :--- |
| `points` | `(N, 3)` | `float32` | 3D Cartesian coordinates `(x, y, z)` in meters (`N` varies per scene). |
| `object_id` | `(N,)` | `int32` | Ground-truth instance ID matching `object_id` in `<scene_id>_gt.json`. |
| `class_id` | `(N,)` | `int32` | Ground-truth semantic class ID (see Section 4). |
| `scanner_id` | `(N,)` | `int32` | Optional index (`0, 1, ...`) indicating which scanner captured each hit (when multi-scanner provenance is recorded). |

### Important Point Cloud Nuances
- **Variable point counts (`N`):** Point count depends on scanner angular resolution (`step_deg`), field of view, distance, and occlusion. Zero-point (`0 pts`) objects can occur in `_gt.json` when a part is completely occluded.
- **Partial & zero coverage:** Some objects may have very few points (e.g., grazing/partial occlusion) or `0` points (full occlusion). Models and evaluation scripts must handle sparse or missing object point sets gracefully.

---

## 4. Semantic Class Mapping (`class_id`)

Standardize `class_id` across scene generation, dataset loaders, and PointNet++ training:

| `class_id` | Canonical `cls` Name | Typical Assets / Geometry | Notes |
| :---: | :--- | :--- | :--- |
| `0` | `beam` / `blocker` | Cylindrical posts, structural columns, beams, obstacles | Used for occlusion, look-alike confusers, and background context. |
| `1` | `pipe` | `pipe1.STL` and straight/segmented pipe runs | Core piping element; may appear split across occluders or at range. |
| `2` | `elbow` | `elbow.STL` and angled/curved pipe joints | High-risk fitting; prone to full or partial shadow occlusion. |
| `3` | `strainer` | `Y strainer.STL` and inline fittings/valves | Distinct branching silhouette; critical for P&ID/process checks. |

> If additional CAD parts are added later, assign new sequential integers (`4, 5, ...`) and update both the generator and this table in the same commit.

---

## 5. Ground-Truth & Scanner Metadata Schemas (`.json`)

### `<scene_id>_gt.json`
```json
{
  "scene_id": "train_001_clear",
  "split": "train",
  "scenario": "clear",
  "objects": [
    {
      "object_id": 1,
      "name": "y_strainer_01",
      "cls": "strainer",
      "class_id": 3,
      "kind": "obj",
      "path": "mech_cad/mech_CAD/Y strainer.STL",
      "scale": 0.001,
      "rpy_deg": [0.0, 0.0, 30.0],
      "pos": [2.0, -0.20, 1.0]
    },
    {
      "object_id": 2,
      "name": "elbow_01",
      "cls": "elbow",
      "class_id": 2,
      "kind": "obj",
      "path": "mech_cad/mech_CAD/elbow.STL",
      "scale": 0.001,
      "rpy_deg": [0.0, 0.0, 0.0],
      "pos": [2.0, 0.25, 1.0]
    }
  ],
  "edges": [
    {
      "from": 2,
      "to": 4,
      "relation": "connected"
    }
  ]
}
```

### `<scene_id>_scanners.json`
```json
{
  "scene_id": "train_001_clear",
  "scanners": [
    {
      "id": "scan_01",
      "pos": [0.0, 0.0, 1.0],
      "yaw_range_deg": [-25.0, 25.0],
      "pitch_range_deg": [-15.0, 15.0],
      "step_deg": 0.4,
      "noise_std_m": 0.003
    }
  ]
}
```

---

## 6. Dataset Splits & Scenario Coverage

To achieve strong generalization within a tight build window:

1. **Recommended Base Scene Counts:**
   - **Train:** ~60–100 scenes
   - **Validation:** ~15–20 scenes
   - **Test:** ~15–25 scenes (held-out scenes, including challenging stress cases)
2. **Scenario Mix:**
   - **Baseline / Clear:** Unobstructed multi-part layouts with clean point coverage for initial convergence.
   - **Hidden / Occluded Elbows:** Columns/blockers casting shadows over elbows (`0` or sparse points), plus multi-scanner recovery scenes.
   - **Look-Alikes:** Structural columns/beams placed near pipes/fittings to test class discrimination.
   - **Far / Noisy Scans:** Greater sensor distance, coarser angular sampling, and elevated range noise.
   - **Split Pipe Runs & Dense Clusters:** Partially occluded continuous runs and congested multi-part assemblies with class-imbalance awareness.
3. **Training Augmentations (ML Side):**
   - Apply on-the-fly point sampling (e.g., `1024` or `2048` points per instance/patch), random rotations/yaw jitter, Gaussian point jitter, and random point dropout/occlusion masks during training, paired with class-balanced sampling or loss weighting.

---

## 7. Handoff Checklist for Teammates

- **Scene / Data Lead:** Push clean generator script, `.STL` assets, starter scenes (`train_*`, `val_*`, `test_*`), and this agreement; avoid committing temporary scratch scripts (`run_*.py`).
- **ML / Perception Lead:** Load `.npz` + `_gt.json` using the `class_id` table above, verify split separation (`train` vs. `val` vs. `test`), and log metrics overall and on low-point/occluded objects.
- **Topology / Uncertainty / Rescan Lead:** Consume predicted parts, point counts/coverage, fit residuals, `edges`, and `_scanners.json` poses to drive `ACCEPT` / `CHECK` / `RESCAN` decisions and rescan placement.