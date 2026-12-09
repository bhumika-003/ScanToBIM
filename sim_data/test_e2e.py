import glob
import json
import os
import numpy as np
import open3d as o3d


def evaluate_scene(npz_path):
    base = npz_path[:-4]
    gt = json.load(open(f"{base}_gt.json"))
    pid_path = os.path.join(os.path.dirname(base), f"pid_{os.path.basename(base)}.json")
    pid = json.load(open(pid_path))
    sc = json.load(open(f"{base}_scanners.json"))

    data = np.load(npz_path)
    xyz = data["xyz"]
    oid = data["object_id"]

    pid_node_ids = {n["id"] for n in pid["nodes"]}
    scanner_pos = np.array(sc["scanners"][0]["pos"], dtype=float)

    print(f"\n=== E2E REPORT: {gt['scene_id']} (Total pts: {len(xyz)}) ===")
    for obj in gt["objects"]:
        obj_id = obj["object_id"]
        pts = xyz[oid == obj_id]
        n_pts = len(pts)
        in_pid = obj_id in pid_node_ids

        if not in_pid:
            status = "IGNORE_STRUCTURAL"
            reason = f"Non-P&ID structural confuser ({obj['cls']}, {n_pts} pts)"
        elif n_pts < 25:
            status = "RESCAN"
            target = np.array(obj["pos"], dtype=float)
            lateral = np.array([0.0, 1.8 if target[1] >= 0 else -1.8, 0.2])
            suggested = np.round(scanner_pos + lateral, 2).tolist()
            reason = f"Severe occlusion ({n_pts} pts) but required by P&ID -> move scanner near {suggested}"
        else:
            pcd = o3d.geometry.PointCloud()
            pcd.points = o3d.utility.Vector3dVector(pts)
            labels = np.array(pcd.cluster_dbscan(eps=0.35, min_points=5))
            n_clusters = len([c for c in set(labels) if c != -1])

            centered = pts - pts.mean(axis=0)
            _, _, vh = np.linalg.svd(centered, full_matrices=False)
            proj = centered @ vh[0]
            radial = np.linalg.norm(centered - np.outer(proj, vh[0]), axis=1)
            radial_std = float(np.std(radial))

            if n_clusters > 1:
                status = "CHECK"
                reason = f"Split into {n_clusters} clusters ({n_pts} pts) -> verify continuity via P&ID"
            elif n_pts < 90 or radial_std > 0.045:
                status = "CHECK"
                reason = f"Low coverage or high noise ({n_pts} pts, radial_std={radial_std:.3f}m)"
            else:
                status = "ACCEPT"
                reason = f"Clean fit ({n_pts} pts, radial_std={radial_std:.3f}m)"

        print(f"  [{status:17s}] {obj['name']:26s} | {reason}")


def main():
    files = sorted(glob.glob("sim_data/scenes/*.npz"))
    if not files:
        print("No scenes found. Run: python3 sim_data/make_scene.py --scene all")
        return
    for f in files:
        if os.path.basename(f).startswith(("basic_", "case")):
            evaluate_scene(f)


if __name__ == "__main__":
    main()
