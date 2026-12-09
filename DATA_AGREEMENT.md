# ScanToBIM Data Agreement (Baseline: Segmentation, Geometry & Uncertainty)

## 1. Scope & Execution Order
This contract governs data exchange for the baseline pipeline in strict order:
1. **PointNet++ Semantic Segmentation** (point-wise class predictions and confidence)
2. **Geometric Parameter Estimation** (primitive parameters and fit quality per object/segment)
3. **Uncertainty Estimation & Decision** (coverage, occlusion, boundary risk, and `ACCEPT` / `CHECK` / `RESCAN` routing)

Out-of-scope items (Point Transformer V3, CAD/BIM mesh or IFC export, and additional part classes beyond `0..4`) are excluded from this baseline contract.

---

## 2. Class ID Mapping (`CLS_TO_ID`)
All point and object class labels use integer IDs `0` through `4`:
- `0`: Background / beam / column (non-piping / structural context)
- `1`: Pipe
- `2`: Elbow
- `3`: Valve
- `4`: Strainer

---

## 3. Scene Input Contract (Immutable Dataset Format)
Each scene consists of:
- **`<scene>.npz`**:
  - `points`: float array of shape `(N, 3)` representing `[x, y, z]` in meters.
  - `object_id`: integer array of shape `(N,)` identifying the instance/object ID per point (`0` for background if used).
  - `class_id`: integer array of shape `(N,)` with values in `{0, 1, 2, 3, 4}`.
  - `scanner_id`: array/ID of shape `(N,)` indicating scan source/viewpoint.
- **`<scene>_gt.json`**: Ground-truth metadata for objects in the scene (`object_id`, `class_id`, names/labels, point counts, and reference geometry/metadata).
- **`pid_<scene>.json`**: Expected and/or reconstructed piping graph nodes and directed connections (`from`, `to`, metadata) for connectivity checks.

---

## 4. Stage 1 Contract: PointNet++ Semantic Segmentation Output
For each point `i` in `0 .. N-1` (and aggregated per `object_id` / segment):
- `pred_class_id` (`int` in `0..4`): Predicted class ID from PointNet++.
- `class_probs` (`float` array of shape `(5,)`): Softmax probabilities across classes `0..4`.
- `classification_confidence` (`float` in `[0.0, 1.0]`): Confidence associated with `pred_class_id` (e.g., max probability or aggregated object confidence).

---

## 5. Stage 2 Contract: Geometric Parameter Estimation Output
For each segmented/grouped object (`object_id` or candidate instance):
- `primitive_type` (`str`): Fitted geometric primitive family (e.g., `cylinder`/`line` for pipe, `arc`/`torus`/`bend` for elbow, `primitive`/`bbox` for valve/strainer, `none` for background).
- `geometry_params` (`dict`): Estimated primitive parameters in meters/radians (e.g., `position`/`center`, `axis`/`direction`, `radius`, `length`/`extents`, `bend_angle` where applicable).
- `geometric_fit` (`float` in `[0.0, 1.0]`): Normalized fit quality score (`1.0` = tight fit to points, `0.0` = poor fit), accompanied by raw residual error in meters where available.

---

## 6. Stage 3 Contract: Uncertainty Signals & Routing Decision
All uncertainty signals below are normalized to `[0.0, 1.0]` unless explicitly converted for display:
- `surface_coverage` (`float` in `[0.0, 1.0]`): Fraction of expected object surface observed (`1.0` = full coverage, `0.0` = no coverage).
- `occlusion` (`float` in `[0.0, 1.0]`): Degree of blockage/shadowing (`0.0` = unoccluded, `1.0` = heavily occluded).
- `boundary_proximity` (`float` in `[0.0, 1.0]`): Normalized scan/frustum boundary risk (`0.0` = well inside scan bounds, `1.0` = clipped at/near scan boundary; higher value = higher risk).
- `pid_consistent` (`bool` or `float` in `[0.0, 1.0]`): Whether the object and its connections agree with `pid_<scene>.json` (when graph checks are active).

### Decision Output (`decision`)
Every evaluated object produces one automated decision:
- `RESCAN`: Insufficient scan data (`surface_coverage` too low, `occlusion` too high, or severe `boundary_proximity` clipping).
- `CHECK`: Ambiguous or uncertain result requiring verification (moderate `classification_confidence`, moderate/low `geometric_fit`, class look-alike risk, or P&ID mismatch) when scan coverage is sufficient.
- `ACCEPT`: Sufficient scan coverage, strong `classification_confidence`, clean `geometric_fit`, and P&ID consistency.

Manual engineer actions (`Accepted`, `Rejected`, `Pending`, or manual edits) must be stored separately from automated `decision` values.

---

## 7. Units, Join Keys & Compatibility Rules
- **Coordinate units:** Meters (`m`); angles in radians (`rad`) or degrees (`deg`) explicitly named in parameter keys.
- **Primary join key:** `object_id` links `.npz` point masks, `_gt.json` records, geometric fit records, uncertainty outputs, and dashboard rows.
- **Scale rule:** Internal pipeline and engine modules use `[0.0, 1.0]` floats; UI/CSV layers may format `[0.0, 1.0]` as `0–100%` without mutating underlying engine values.
