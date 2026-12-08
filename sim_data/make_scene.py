from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
import open3d as o3d


def rotation_matrix_from_rpy_deg(rpy_deg: tuple[float, float, float]) -> np.ndarray:
    """Return a 3x3 rotation matrix from roll, pitch, yaw in degrees (XYZ order)."""
    rx, ry, rz = [math.radians(a) for a in rpy_deg]

    cx, sx = math.cos(rx), math.sin(rx)
    cy, sy = math.cos(ry), math.sin(ry)
    cz, sz = math.cos(rz), math.sin(rz)

    rot_x = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]], dtype=np.float64)
    rot_y = np.array([[cy, 0.0, sy], [0.0, 1.0, 0.0], [-sy, 0.0, cy]], dtype=np.float64)
    rot_z = np.array([[cz, -sz, 0.0], [sz, cz, 0.0], [0.0, 0.0, 1.0]], dtype=np.float64)

    return rot_z @ rot_y @ rot_x


def build_primitive_mesh(obj: dict) -> o3d.geometry.TriangleMesh:
    """Create a positioned/oriented Open3D TriangleMesh from a primitive spec."""
    kind = obj["kind"]
    pos = np.asarray(obj["pos"], dtype=np.float64)
    rpy = tuple(obj.get("rpy_deg", (0.0, 0.0, 0.0)))

    if kind == "cylinder":
        mesh = o3d.geometry.TriangleMesh.create_cylinder(
            radius=float(obj["radius"]),
            height=float(obj["height"]),
            resolution=int(obj.get("resolution", 32)),
        )
    elif kind == "box":
        size = obj["size"]
        mesh = o3d.geometry.TriangleMesh.create_box(
            width=float(size[0]),
            height=float(size[1]),
            depth=float(size[2]),
        )
        # Center box around its origin before applying rotation/translation
        mesh.translate(-np.asarray(size, dtype=np.float64) * 0.5)
    elif kind == "sphere":
        mesh = o3d.geometry.TriangleMesh.create_sphere(
            radius=float(obj["radius"]),
            resolution=int(obj.get("resolution", 24)),
        )
    elif kind == "torus":
        mesh = o3d.geometry.TriangleMesh.create_torus(
            torus_radius=float(obj["major_radius"]),
            tube_radius=float(obj["minor_radius"]),
            radial_resolution=int(obj.get("radial_resolution", 24)),
            tubular_resolution=int(obj.get("tubular_resolution", 24)),
        )
    elif kind == "obj":
        mesh_path = Path(obj["mesh_path"])
        mesh = o3d.io.read_triangle_mesh(str(mesh_path))
        if mesh.is_empty():
            raise ValueError(f"Loaded empty mesh from {mesh_path}")
        scale = float(obj.get("scale", 1.0))
        if scale != 1.0:
            mesh.scale(scale, center=(0.0, 0.0, 0.0))
    else:
        raise ValueError(f"Unsupported object kind: {kind}")

    rot = rotation_matrix_from_rpy_deg(rpy)
    mesh.rotate(rot, center=(0.0, 0.0, 0.0))
    mesh.translate(pos)
    mesh.compute_vertex_normals()
    return mesh


def generate_scan_rays(
    origin: np.ndarray,
    yaw_range_deg: tuple[float, float] = (-75.0, 75.0),
    pitch_range_deg: tuple[float, float] = (-35.0, 35.0),
    step_deg: float = 0.6,
) -> np.ndarray:
    """Generate ray origins and unit directions (N, 6) from a single scanner position."""
    yaws = np.deg2rad(np.arange(yaw_range_deg[0], yaw_range_deg[1] + 1e-9, step_deg))
    pitches = np.deg2rad(np.arange(pitch_range_deg[0], pitch_range_deg[1] + 1e-9, step_deg))
    pitch_grid, yaw_grid = np.meshgrid(pitches, yaws, indexing="ij")

    yaw_flat = yaw_grid.ravel()
    pitch_flat = pitch_grid.ravel()

    # +X forward, +Y left, +Z up
    dx = np.cos(pitch_flat) * np.cos(yaw_flat)
    dy = np.cos(pitch_flat) * np.sin(yaw_flat)
    dz = np.sin(pitch_flat)
    dirs = np.stack([dx, dy, dz], axis=1)
    dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)

    origins = np.broadcast_to(origin.astype(np.float32), dirs.shape).copy()
    return np.hstack([origins, dirs.astype(np.float32)]).astype(np.float32)


def simulate_scene(
    scene_id: str,
    objects: list[dict],
    edges: list[dict],
    scanners: list[dict],
    seed: int = 42,
    out_dir: str = "sim_data/scenes",
    step_deg: float = 0.6,
    noise_std_m: float = 0.003,
    max_range_m: float = 12.0,
) -> dict:
    """Cast rays into a multi-object scene and save .npz + JSON artifacts."""
    rng = np.random.default_rng(seed)
    out_path = Path(out_dir)
    out_path.mkdir(parents=True, exist_ok=True)

    scene = o3d.t.geometry.RaycastingScene()
    id_to_meta: dict[int, dict] = {}

    for idx, obj in enumerate(objects, start=1):
        geom_id = int(obj.get("id", idx))
        mesh = build_primitive_mesh(obj)
        t_mesh = o3d.t.geometry.TriangleMesh.from_legacy(mesh)
        # Open3D assigns geometry_ids sequentially (0, 1, 2, ...) in insertion order
        o3d_geom_id = scene.add_triangles(t_mesh)
        id_to_meta[int(o3d_geom_id)] = {
            "object_id": geom_id,
            "name": obj["name"],
            "cls": obj["cls"],
            "kind": obj["kind"],
            "pos": obj["pos"],
            "rpy_deg": obj.get("rpy_deg", [0.0, 0.0, 0.0]),
        }

    all_xyz: list[np.ndarray] = []
    all_obj_id: list[np.ndarray] = []
    all_cls: list[np.ndarray] = []
    all_scanner: list[np.ndarray] = []

    scanner_records: list[dict] = []

    for s_idx, sc in enumerate(scanners):
        s_id = str(sc.get("id", f"scanner_{s_idx:02d}"))
        pos = np.asarray(sc["pos"], dtype=np.float64)
        scanner_records.append(
            {
                "id": s_id,
                "pos": [float(x) for x in pos],
                "yaw_range_deg": list(sc.get("yaw_range_deg", [-75.0, 75.0])),
                "pitch_range_deg": list(sc.get("pitch_range_deg", [-35.0, 35.0])),
                "step_deg": float(sc.get("step_deg", step_deg)),
            }
        )

        rays = generate_scan_rays(
            origin=pos,
            yaw_range_deg=tuple(sc.get("yaw_range_deg", [-75.0, 75.0])),
            pitch_range_deg=tuple(sc.get("pitch_range_deg", [-35.0, 35.0])),
            step_deg=float(sc.get("step_deg", step_deg)),
        )
        ans = scene.cast_rays(o3d.core.Tensor(rays, dtype=o3d.core.Dtype.Float32))

        t_hit = ans["t_hit"].numpy()
        geom_hit = ans["geometry_ids"].numpy()

        valid = np.isfinite(t_hit) & (t_hit > 0.0) & (t_hit <= max_range_m) & (geom_hit != o3d.t.geometry.RaycastingScene.INVALID_ID)
        if not np.any(valid):
            continue

        t_valid = t_hit[valid].astype(np.float64)
        # Add Gaussian range noise along ray direction
        noisy_t = np.maximum(0.0, t_valid + rng.normal(0.0, noise_std_m, size=t_valid.shape))

        origins_v = rays[valid, :3].astype(np.float64)
        dirs_v = rays[valid, 3:6].astype(np.float64)
        pts = (origins_v + dirs_v * noisy_t[:, None]).astype(np.float32)

        hit_ids = geom_hit[valid].astype(int)
        obj_ids = np.array([id_to_meta[g]["object_id"] for g in hit_ids], dtype=np.int32)
        cls_arr = np.array([id_to_meta[g]["cls"] for g in hit_ids], dtype=str)
        sc_arr = np.full(len(pts), s_id, dtype=str)

        all_xyz.append(pts)
        all_obj_id.append(obj_ids)
        all_cls.append(cls_arr)
        all_scanner.append(sc_arr)

    if all_xyz:
        xyz = np.vstack(all_xyz)
        object_id = np.concatenate(all_obj_id)
        cls = np.concatenate(all_cls)
        scanner = np.concatenate(all_scanner)
    else:
        xyz = np.zeros((0, 3), dtype=np.float32)
        object_id = np.zeros((0,), dtype=np.int32)
        cls = np.zeros((0,), dtype="<U1")
        scanner = np.zeros((0,), dtype="<U1")

    npz_path = out_path / f"{scene_id}.npz"
    np.savez_compressed(
        npz_path,
        xyz=xyz,
        object_id=object_id,
        cls=cls,
        scanner=scanner,
    )

    gt_payload = {
        "scene_id": scene_id,
        "seed": seed,
        "noise_std_m": noise_std_m,
        "objects": [
            {
                "object_id": meta["object_id"],
                "name": meta["name"],
                "cls": meta["cls"],
                "kind": meta["kind"],
                "pos": meta["pos"],
                "rpy_deg": meta["rpy_deg"],
                "point_count": int(np.sum(object_id == meta["object_id"])),
            }
            for meta in id_to_meta.values()
        ],
    }
    gt_path = out_path / f"{scene_id}_gt.json"
    gt_path.write_text(json.dumps(gt_payload, indent=2))

    pid_payload = {
        "scene_id": scene_id,
        "nodes": [
            {"id": meta["object_id"], "name": meta["name"], "cls": meta["cls"]}
            for meta in id_to_meta.values()
        ],
        "edges": edges,
    }
    pid_path = out_path / f"pid_{scene_id.split('_')[-1]}.json"
    pid_path.write_text(json.dumps(pid_payload, indent=2))

    scanners_path = out_path / "scanner_positions.json"
    scanners_path.write_text(json.dumps({"scene_id": scene_id, "scanners": scanner_records}, indent=2))

    summary = {
        "npz": str(npz_path),
        "gt": str(gt_path),
        "pid": str(pid_path),
        "scanners": str(scanners_path),
        "total_points": int(len(xyz)),
        "per_object_points": {
            meta["name"]: int(np.sum(object_id == meta["object_id"]))
            for meta in id_to_meta.values()
        },
    }
    return summary


# Placeholder trial scene data (replace or expand as Mech parts and real specs arrive)
trial_objects = [
    {
        "id": 1,
        "name": "header_pipe_01",
        "cls": "pipe",
        "kind": "cylinder",
        "radius": 0.12,
        "height": 3.0,
        "pos": [3.5, 0.0, 1.4],
        "rpy_deg": [90.0, 0.0, 0.0],
    },
    {
        "id": 2,
        "name": "elbow_01",
        "cls": "elbow",
        "kind": "torus",
        "major_radius": 0.25,
        "minor_radius": 0.10,
        "pos": [3.5, 1.5, 1.4],
        "rpy_deg": [0.0, 0.0, 0.0],
    },
    {
        "id": 3,
        "name": "gate_valve_01",
        "cls": "valve",
        "kind": "sphere",
        "radius": 0.22,
        "pos": [3.5, 0.4, 1.4],
    },
    {
        "id": 4,
        "name": "support_column_01",
        "cls": "column",
        "kind": "cylinder",
        "radius": 0.18,
        "height": 2.8,
        "pos": [4.6, -0.8, 1.4],
        "rpy_deg": [0.0, 0.0, 0.0],
    },
    {
        "id": 5,
        "name": "cross_beam_01",
        "cls": "beam",
        "kind": "box",
        "size": [0.25, 2.6, 0.25],
        "pos": [4.2, 0.2, 2.3],
        "rpy_deg": [0.0, 12.0, -15.0],
    },
]

trial_edges = [
    {"from": 1, "to": 3, "relation": "inline_valve"},
    {"from": 3, "to": 2, "relation": "connects_to_elbow"},
    {"from": 1, "to": 4, "relation": "supported_by"},
    {"from": 1, "to": 5, "relation": "supported_by"},
]

trial_scanners = [
    {
        "id": "scan_01",
        "pos": [0.0, 0.0, 1.5],
        "yaw_range_deg": [-65.0, 65.0],
        "pitch_range_deg": [-30.0, 35.0],
        "step_deg": 0.6,
    }
]


if __name__ == "__main__":
    result = simulate_scene(
        scene_id="trial_01",
        objects=trial_objects,
        edges=trial_edges,
        scanners=trial_scanners,
        seed=42,
        out_dir="sim_data/scenes",
    )
    print(json.dumps(result, indent=2))