import argparse
import json
import os
import numpy as np
import open3d as o3d

PALETTE = np.array([
    [0.15, 0.55, 0.95],  # blue
    [0.95, 0.35, 0.15],  # orange-red
    [0.15, 0.80, 0.40],  # green
    [0.95, 0.72, 0.10],  # amber
    [0.70, 0.30, 0.90],  # purple
    [0.10, 0.78, 0.82],  # cyan
    [0.90, 0.30, 0.60],  # magenta
    [0.45, 0.48, 0.52],  # slate grey
])


def main():
    parser = argparse.ArgumentParser(description="View simulated ScanToBIM point cloud")
    parser.add_argument("npz_path")
    parser.add_argument("--color-by", choices=["object_id", "scanner"], default="object_id")
    parser.add_argument("--no-scanners", action="store_true", help="Hide scanner position markers")
    parser.add_argument("--show-rays", action="store_true", help="Draw sample sightlines from scanner to points")
    args = parser.parse_args()

    d = np.load(args.npz_path)
    xyz = d["xyz"]
    pcd = o3d.geometry.PointCloud()
    pcd.points = o3d.utility.Vector3dVector(xyz)

    if args.color_by == "scanner" and "scanner" in d:
        uniq = {s: i for i, s in enumerate(np.unique(d["scanner"]))}
        idx = np.array([uniq[s] for s in d["scanner"]])
    else:
        idx = (d["object_id"].astype(int) - 1) % len(PALETTE)

    pcd.colors = o3d.utility.Vector3dVector(np.take(PALETTE, idx, axis=0))
    geometries = [pcd, o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.8)]

    sc_path = f"{args.npz_path[:-4]}_scanners.json"
    if not args.no_scanners and os.path.exists(sc_path):
        sc_data = json.load(open(sc_path))
        for i, sc in enumerate(sc_data.get("scanners", [])):
            pos = np.array(sc["pos"], dtype=float)
            print(f"Scanner '{sc.get('id', f'scan_{i}')}' position: {pos.tolist()}")

            marker = o3d.geometry.TriangleMesh.create_sphere(radius=0.14)
            marker.translate(pos)
            marker.paint_uniform_color([0.1, 0.1, 0.1])
            marker.compute_vertex_normals()

            cam_axes = o3d.geometry.TriangleMesh.create_coordinate_frame(size=0.45)
            cam_axes.translate(pos)
            geometries.extend([marker, cam_axes])

            if args.show_rays and len(xyz) > 0:
                pts_sc = xyz[d["scanner"] == sc["id"]] if "scanner" in d else xyz
                if len(pts_sc) > 0:
                    sample_idx = np.linspace(0, len(pts_sc) - 1, min(40, len(pts_sc)), dtype=int)
                    sampled_pts = pts_sc[sample_idx]
                    n_s = len(sampled_pts)
                    line_pts = np.vstack([np.repeat(pos[None, :], n_s, axis=0), sampled_pts])
                    lines = [[k, n_s + k] for k in range(n_s)]
                    ls = o3d.geometry.LineSet(
                        points=o3d.utility.Vector3dVector(line_pts),
                        lines=o3d.utility.Vector2iVector(lines),
                    )
                    ls.paint_uniform_color([0.85, 0.2, 0.2])
                    geometries.append(ls)

    o3d.visualization.draw_geometries(geometries, window_name=f"ScanToBIM - {args.npz_path}")


if __name__ == "__main__":
    main()
