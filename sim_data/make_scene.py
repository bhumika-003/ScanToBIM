import argparse
import json
import os
import numpy as np
import open3d as o3d

CLS_TO_ID = {
    "background": 0,
    "beam": 0,
    "column": 0,
    "pipe": 1,
    "elbow": 2,
    "valve": 3,
    "strainer": 4,
}


def rpy_to_matrix(rpy_deg):
    rx, ry, rz = np.deg2rad(rpy_deg)
    cx, sx = np.cos(rx), np.sin(rx)
    cy, sy = np.cos(ry), np.sin(ry)
    cz, sz = np.cos(rz), np.sin(rz)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rz @ Ry @ Rx


def build_mesh(obj, cad_dir="mech_cad/parts"):
    kind = obj["kind"]
    if kind == "cylinder":
        mesh = o3d.geometry.TriangleMesh.create_cylinder(
            radius=obj.get("radius", 0.1),
            height=obj.get("height", 2.0),
            resolution=obj.get("resolution", 32),
        )
    elif kind == "sphere":
        mesh = o3d.geometry.TriangleMesh.create_sphere(
            radius=obj.get("radius", 0.15),
            resolution=obj.get("resolution", 24),
        )
    elif kind == "box":
        w, d, h = obj.get("size", [0.4, 0.4, 2.0])
        mesh = o3d.geometry.TriangleMesh.create_box(width=w, height=d, depth=h)
        mesh.translate([-w / 2.0, -d / 2.0, -h / 2.0])
    elif kind == "torus":
        mesh = o3d.geometry.TriangleMesh.create_torus(
            torus_radius=obj.get("torus_radius", 0.25),
            tube_radius=obj.get("tube_radius", 0.08),
            radial_resolution=24,
            tubular_resolution=20,
        )
    elif kind == "obj":
        path = obj.get("path") or os.path.join(cad_dir, obj["file"])
        mesh = o3d.io.read_triangle_mesh(path)
        if obj.get("scale", 1.0) != 1.0:
            mesh.scale(obj["scale"], center=(0.0, 0.0, 0.0))
    else:
        raise ValueError(f"Unsupported object kind: {kind}")

    R = rpy_to_matrix(obj.get("rpy_deg", [0.0, 0.0, 0.0]))
    mesh.rotate(R, center=(0.0, 0.0, 0.0))
    mesh.translate(obj.get("pos", [0.0, 0.0, 0.0]))
    mesh.compute_vertex_normals()
    return mesh


def simulate_scene(
    scene_id,
    objects,
    edges,
    scanners,
    noise_std_m=0.003,
    noise_per_m=0.0,
    seed=42,
    out_dir="sim_data/scenes",
    pid_name=None,
):
    os.makedirs(out_dir, exist_ok=True)
    rng = np.random.default_rng(seed)

    ray_scene = o3d.t.geometry.RaycastingScene()
    geom_to_obj = {}

    for obj in objects:
        legacy_mesh = build_mesh(obj)
        t_mesh = o3d.t.geometry.TriangleMesh.from_legacy(legacy_mesh)
        geom_id = ray_scene.add_triangles(t_mesh)
        geom_to_obj[int(geom_id)] = obj

    all_xyz, all_oid, all_cls, all_scan = [], [], [], []

    for sc in scanners:
        origin = np.array(sc["pos"], dtype=np.float32)
        step = float(sc.get("step_deg", 0.6))
        yaws = np.deg2rad(np.arange(sc["yaw_range_deg"][0], sc["yaw_range_deg"][1] + 1e-6, step))
        pitches = np.deg2rad(np.arange(sc["pitch_range_deg"][0], sc["pitch_range_deg"][1] + 1e-6, step))

        yy, pp = np.meshgrid(yaws, pitches, indexing="xy")
        yy = yy.ravel()
        pp = pp.ravel()

        dx = np.cos(pp) * np.cos(yy)
        dy = np.cos(pp) * np.sin(yy)
        dz = np.sin(pp)
        dirs = np.stack([dx, dy, dz], axis=-1).astype(np.float32)
        origins = np.repeat(origin[None, :], len(dirs), axis=0)

        rays = o3d.core.Tensor(np.hstack([origins, dirs]), dtype=o3d.core.Dtype.Float32)
        ans = ray_scene.cast_rays(rays)

        t_hit = ans["t_hit"].numpy()
        geom_ids = ans["geometry_ids"].numpy()

        valid = np.isfinite(t_hit) & (geom_ids != o3d.t.geometry.RaycastingScene.INVALID_ID)
        t_valid = t_hit[valid]
        dirs_valid = dirs[valid]
        gids_valid = geom_ids[valid]

        sigma = noise_std_m + noise_per_m * t_valid
        noisy_t = t_valid + rng.normal(0.0, sigma, size=len(t_valid))
        pts = origin[None, :] + dirs_valid * noisy_t[:, None]

        oids = np.array([geom_to_obj[int(g)]["object_id"] for g in gids_valid], dtype=np.int32)
        clss = np.array([geom_to_obj[int(g)]["cls"] for g in gids_valid])
        sids = np.array([sc["id"]] * len(pts))

        all_xyz.append(pts.astype(np.float32))
        all_oid.append(oids)
        all_cls.append(clss)
        all_scan.append(sids)

    xyz = np.vstack(all_xyz) if all_xyz else np.zeros((0, 3), dtype=np.float32)
    object_id = np.concatenate(all_oid) if all_oid else np.zeros((0,), dtype=np.int32)
    cls = np.concatenate(all_cls) if all_cls else np.array([], dtype="<U16")
    scanner = np.concatenate(all_scan) if all_scan else np.array([], dtype="<U16")

    points = xyz.astype(np.float32)
    object_id = object_id.astype(np.int32)
    class_id = np.array([CLS_TO_ID.get(str(c), 0) for c in cls], dtype=np.int32)
    scanner_id = scanner

    npz_path = os.path.join(out_dir, f"{scene_id}.npz")
    np.savez(
        npz_path,
        points=points,
        object_id=object_id,
        class_id=class_id,
        scanner_id=scanner_id,
        xyz=xyz,
        cls=cls,
        scanner=scanner,
    )

    gt_objects = []
    for obj in objects:
        entry = dict(obj)
        entry["point_count"] = int(np.sum(object_id == obj["object_id"]))
        gt_objects.append(entry)

    gt_path = os.path.join(out_dir, f"{scene_id}_gt.json")
    with open(gt_path, "w") as f:
        json.dump(
            {
                "scene_id": scene_id,
                "seed": seed,
                "noise_std_m": noise_std_m,
                "noise_per_m": noise_per_m,
                "objects": gt_objects,
            },
            f,
            indent=2,
        )

    pid_file = pid_name or f"pid_{scene_id}.json"
    pid_path = os.path.join(out_dir, pid_file)
    nodes = [
        {"id": o["object_id"], "name": o["name"], "cls": o["cls"]}
        for o in objects
        if o["cls"] in {"pipe", "elbow", "valve", "flange"}
    ]
    with open(pid_path, "w") as f:
        json.dump({"scene_id": scene_id, "nodes": nodes, "edges": edges}, f, indent=2)

    sc_path = os.path.join(out_dir, f"{scene_id}_scanners.json")
    with open(sc_path, "w") as f:
        json.dump({"scene_id": scene_id, "scanners": scanners}, f, indent=2)

    return {"npz": npz_path, "gt": gt_path, "pid": pid_path, "scanners": sc_path, "total_points": len(xyz)}


# --- Original trial objects preserved for compatibility ---
trial_objects = [
    {"object_id": 1, "name": "header_pipe_01", "cls": "pipe", "kind": "cylinder", "radius": 0.11, "height": 3.4, "pos": [3.5, 0.0, 1.4], "rpy_deg": [90.0, 0.0, 0.0]},
    {"object_id": 2, "name": "elbow_01", "cls": "elbow", "kind": "torus", "torus_radius": 0.25, "tube_radius": 0.11, "pos": [3.5, 1.85, 1.4], "rpy_deg": [0.0, 0.0, 0.0]},
    {"object_id": 3, "name": "gate_valve_01", "cls": "valve", "kind": "sphere", "radius": 0.18, "pos": [3.5, 0.4, 1.4], "rpy_deg": [0.0, 0.0, 0.0]},
    {"object_id": 4, "name": "support_column_01", "cls": "column", "kind": "cylinder", "radius": 0.16, "height": 3.2, "pos": [4.2, -1.1, 1.6], "rpy_deg": [0.0, 0.0, 0.0]},
    {"object_id": 5, "name": "cross_beam_01", "cls": "beam", "kind": "box", "size": [0.22, 3.8, 0.24], "pos": [4.0, 0.0, 2.3], "rpy_deg": [0.0, 0.0, 0.0]},
]
trial_edges = [
    {"from": 1, "to": 3, "relation": "inline_valve"},
    {"from": 3, "to": 2, "relation": "connects_to_elbow"},
    {"from": 1, "to": 4, "relation": "supported_by"},
    {"from": 1, "to": 5, "relation": "supported_by"},
]
trial_scanners = [
    {"id": "scan_01", "pos": [0.0, 0.0, 1.5], "yaw_range_deg": [-65.0, 65.0], "pitch_range_deg": [-30.0, 35.0], "step_deg": 0.6}
]


SCENES = {
    # Baseline: Clean unobstructed industrial plant pipe run
    "basic_clean": {
        "noise_std_m": 0.002,
        "noise_per_m": 0.0001,
        "objects": [
            {"object_id": 1, "name": "main_pipe_01", "cls": "pipe", "kind": "cylinder", "radius": 0.12, "height": 3.6, "pos": [3.4, 0.0, 1.5], "rpy_deg": [90.0, 0.0, 0.0]},
            {"object_id": 2, "name": "inline_valve_01", "cls": "valve", "kind": "sphere", "radius": 0.19, "pos": [3.4, -0.3, 1.5], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 3, "name": "elbow_01", "cls": "elbow", "kind": "torus", "torus_radius": 0.26, "tube_radius": 0.12, "pos": [3.4, 1.95, 1.5], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 4, "name": "rack_beam_01", "cls": "beam", "kind": "box", "size": [0.22, 4.2, 0.22], "pos": [3.4, 0.0, 1.22], "rpy_deg": [0.0, 0.0, 0.0]},
        ],
        "edges": [
            {"from": 1, "to": 2, "relation": "inline_valve"},
            {"from": 1, "to": 3, "relation": "connects_to_elbow"},
        ],
        "scanners": [
            {"id": "scan_01", "pos": [0.0, 0.0, 1.6], "yaw_range_deg": [-55.0, 55.0], "pitch_range_deg": [-25.0, 30.0], "step_deg": 0.5}
        ],
    },

    # Case 1: Hidden elbow shadowed directly behind a thick structural column
    "case1_hidden_elbow": {
        "noise_std_m": 0.003,
        "noise_per_m": 0.0002,
        "objects": [
            {"object_id": 1, "name": "header_pipe_01", "cls": "pipe", "kind": "cylinder", "radius": 0.11, "height": 3.0, "pos": [3.8, -0.5, 1.5], "rpy_deg": [90.0, 0.0, 0.0]},
            {"object_id": 2, "name": "hidden_elbow_01", "cls": "elbow", "kind": "torus", "torus_radius": 0.25, "tube_radius": 0.11, "pos": [4.2, 1.15, 1.5], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 3, "name": "blocker_column_01", "cls": "column", "kind": "cylinder", "radius": 0.34, "height": 3.6, "pos": [2.4, 0.66, 1.6], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 4, "name": "branch_pipe_02", "cls": "pipe", "kind": "cylinder", "radius": 0.11, "height": 2.2, "pos": [5.4, 1.15, 1.5], "rpy_deg": [0.0, 90.0, 0.0]},
        ],
        "edges": [
            {"from": 1, "to": 2, "relation": "connects_to_elbow"},
            {"from": 2, "to": 4, "relation": "connects_to_pipe"},
        ],
        "scanners": [
            {"id": "scan_01", "pos": [0.0, 0.0, 1.5], "yaw_range_deg": [-60.0, 60.0], "pitch_range_deg": [-30.0, 35.0], "step_deg": 0.55}
        ],
    },

    # Case 2: Look-alikes (round columns next to vertical pipes, beams next to horizontal pipes)
    "case2_lookalikes": {
        "noise_std_m": 0.003,
        "noise_per_m": 0.0002,
        "objects": [
            {"object_id": 1, "name": "vertical_riser_pipe_01", "cls": "pipe", "kind": "cylinder", "radius": 0.13, "height": 3.2, "pos": [3.6, -0.7, 1.6], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 2, "name": "lookalike_round_column_01", "cls": "column", "kind": "cylinder", "radius": 0.15, "height": 3.4, "pos": [3.6, -0.1, 1.6], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 3, "name": "horiz_process_pipe_02", "cls": "pipe", "kind": "cylinder", "radius": 0.10, "height": 3.4, "pos": [3.8, 0.6, 2.1], "rpy_deg": [90.0, 0.0, 0.0]},
            {"object_id": 4, "name": "lookalike_beam_01", "cls": "beam", "kind": "box", "size": [0.20, 3.4, 0.20], "pos": [3.8, 0.6, 1.75], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 5, "name": "control_valve_01", "cls": "valve", "kind": "sphere", "radius": 0.17, "pos": [3.6, -0.7, 1.4], "rpy_deg": [0.0, 0.0, 0.0]},
        ],
        "edges": [
            {"from": 1, "to": 5, "relation": "inline_valve"},
            {"from": 1, "to": 3, "relation": "connects_to_pipe"},
        ],
        "scanners": [
            {"id": "scan_01", "pos": [0.0, 0.0, 1.5], "yaw_range_deg": [-60.0, 60.0], "pitch_range_deg": [-30.0, 40.0], "step_deg": 0.55}
        ],
    },

    # Case 3: Far-distance high rack pipes with sparse points and distance-amplified noise
    "case3_far_noisy": {
        "noise_std_m": 0.004,
        "noise_per_m": 0.0012,
        "objects": [
            {"object_id": 1, "name": "high_rack_pipe_01", "cls": "pipe", "kind": "cylinder", "radius": 0.11, "height": 5.0, "pos": [10.5, 0.0, 3.8], "rpy_deg": [90.0, 0.0, 0.0]},
            {"object_id": 2, "name": "high_rack_pipe_02", "cls": "pipe", "kind": "cylinder", "radius": 0.09, "height": 5.0, "pos": [10.8, 0.0, 4.25], "rpy_deg": [90.0, 0.0, 0.0]},
            {"object_id": 3, "name": "far_valve_01", "cls": "valve", "kind": "sphere", "radius": 0.18, "pos": [10.5, 0.8, 3.8], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 4, "name": "far_elbow_01", "cls": "elbow", "kind": "torus", "torus_radius": 0.25, "tube_radius": 0.11, "pos": [10.5, 2.6, 3.8], "rpy_deg": [0.0, 0.0, 0.0]},
        ],
        "edges": [
            {"from": 1, "to": 3, "relation": "inline_valve"},
            {"from": 3, "to": 4, "relation": "connects_to_elbow"},
        ],
        "scanners": [
            {"id": "scan_01", "pos": [0.0, 0.0, 1.5], "yaw_range_deg": [-35.0, 35.0], "pitch_range_deg": [0.0, 35.0], "step_deg": 0.9}
        ],
    },

    # Case 4: Partially occluded long pipe split into two visible segments by a crossing beam/duct
    "case4_split_pipe": {
        "noise_std_m": 0.003,
        "noise_per_m": 0.0002,
        "objects": [
            {"object_id": 1, "name": "long_transfer_pipe_01", "cls": "pipe", "kind": "cylinder", "radius": 0.11, "height": 5.2, "pos": [4.4, 0.0, 1.6], "rpy_deg": [90.0, 0.0, 0.0]},
            {"object_id": 2, "name": "occluding_duct_beam_01", "cls": "beam", "kind": "box", "size": [0.45, 0.85, 2.6], "pos": [2.7, 0.0, 1.6], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 3, "name": "end_valve_01", "cls": "valve", "kind": "sphere", "radius": 0.18, "pos": [4.4, 2.2, 1.6], "rpy_deg": [0.0, 0.0, 0.0]},
        ],
        "edges": [
            {"from": 1, "to": 3, "relation": "inline_valve"},
        ],
        "scanners": [
            {"id": "scan_01", "pos": [0.0, 0.0, 1.6], "yaw_range_deg": [-65.0, 65.0], "pitch_range_deg": [-25.0, 30.0], "step_deg": 0.5}
        ],
    },

    # Case 5: Dense / tangled multi-pipe cluster + large background structure causing class imbalance
    "case5_dense_cluster": {
        "noise_std_m": 0.0035,
        "noise_per_m": 0.0003,
        "objects": [
            {"object_id": 1, "name": "manifold_pipe_01", "cls": "pipe", "kind": "cylinder", "radius": 0.09, "height": 3.4, "pos": [3.5, 0.0, 1.35], "rpy_deg": [90.0, 0.0, 0.0]},
            {"object_id": 2, "name": "manifold_pipe_02", "cls": "pipe", "kind": "cylinder", "radius": 0.09, "height": 3.4, "pos": [3.75, 0.0, 1.62], "rpy_deg": [90.0, 0.0, 0.0]},
            {"object_id": 3, "name": "cross_pipe_03", "cls": "pipe", "kind": "cylinder", "radius": 0.08, "height": 2.4, "pos": [3.62, 0.35, 1.48], "rpy_deg": [0.0, 90.0, 0.0]},
            {"object_id": 4, "name": "cluster_valve_01", "cls": "valve", "kind": "sphere", "radius": 0.15, "pos": [3.5, -0.35, 1.35], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 5, "name": "cluster_elbow_01", "cls": "elbow", "kind": "torus", "torus_radius": 0.22, "tube_radius": 0.09, "pos": [3.75, 1.75, 1.62], "rpy_deg": [0.0, 0.0, 0.0]},
            {"object_id": 6, "name": "massive_plant_wall_01", "cls": "beam", "kind": "box", "size": [0.35, 6.0, 4.0], "pos": [5.2, 0.0, 2.0], "rpy_deg": [0.0, 0.0, 0.0]},
        ],
        "edges": [
            {"from": 1, "to": 4, "relation": "inline_valve"},
            {"from": 2, "to": 5, "relation": "connects_to_elbow"},
            {"from": 1, "to": 3, "relation": "branch_tee"},
        ],
        "scanners": [
            {"id": "scan_01", "pos": [0.0, -0.8, 1.5], "yaw_range_deg": [-65.0, 65.0], "pitch_range_deg": [-30.0, 35.0], "step_deg": 0.55},
            {"id": "scan_02", "pos": [0.2, 1.1, 1.7], "yaw_range_deg": [-65.0, 65.0], "pitch_range_deg": [-30.0, 35.0], "step_deg": 0.55},
        ],
    },
}


def main():
    parser = argparse.ArgumentParser(description="Generate synthetic ScanToBIM scenes")
    parser.add_argument("--scene", default="all", help="Scene name from SCENES or 'all'")
    parser.add_argument("--out-dir", default="sim_data/scenes", help="Output directory")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    names = list(SCENES.keys()) if args.scene == "all" else [args.scene]
    for idx, name in enumerate(names):
        cfg = SCENES[name]
        res = simulate_scene(
            scene_id=name,
            objects=cfg["objects"],
            edges=cfg["edges"],
            scanners=cfg["scanners"],
            noise_std_m=cfg.get("noise_std_m", 0.003),
            noise_per_m=cfg.get("noise_per_m", 0.0),
            seed=args.seed + idx,
            out_dir=args.out_dir,
        )
        print(f"[{name}] total_points={res['total_points']} -> {res['npz']}")


if __name__ == "__main__":
    main()