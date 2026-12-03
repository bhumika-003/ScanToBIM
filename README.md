# ScanToBIM
# Scan2BIM-Trust

Explainable, audit-ready Scan-to-BIM for industrial plants.

## Problem

Converting raw 3D laser scans into CAD/BIM models takes ~90% of total Scan-to-BIM effort. Existing commercial tools reach only ~62% precision on pipe extraction and give opaque outputs, so engineers must manually verify every pipe, valve and joint.

## Our Solution

We automate feature extraction and replace blind manual checking with:

- **4 explainable trust signals** per object
- **P&ID cross-checking** to catch missing or wrong components
- **Targeted rescan advice** (*proposed / our design*)

## Pipeline

```
Mech CAD parts + layout rules
        │
        ▼
 sim_data (CSIT 1)  ──labeled synthetic scans──▶  ml_engine (CSIT 2)
        │                                               │
        └──────────── pid.json ───────────┐             │ objects.json
                                          ▼             ▼
                                   verification_ui (CSIT 3)
                                          │
                                          ▼
                       Trust-flagged digital twin (Streamlit)
```

## Repo Structure

| Folder | Owner | Purpose |
|---|---|---|
| `mech_assets/` | Mech | CAD parts (pipes, elbows, valves, flanges, I-beams) and OISD layout rules |
| `sim_data/` | CSIT 1 | Blender scenes, HELIOS++ scan simulation, labeled point clouds, synthetic P&IDs |
| `ml_engine/` | CSIT 2 | PointNet++/KP-FCNN segmentation, ensemble disagreement, clustering, shape fitting |
| `verification_ui/` | CSIT 3 | Trust signals, P&ID graph matching, rescan advice, Streamlit dashboard |
| `samples/` | All | Tiny mock files so everyone can work in parallel |
| `docs/` | All | `architecture.md`, `data_contracts.md` |
| `data/` | – | Large scans (gitignored) |

## Data Contracts

| Handshake | File | Contents |
|---|---|---|
| CSIT 1 → 2 | `scene_xx.las` | Points with per-point `object_id` and `class` |
| CSIT 2 → 3 | `objects.json` | `id`, `class`, `probs`, `centerline`, `radius`, `length`, point indices |
| CSIT 1 → 3 | `pid.json` | `nodes` (valve/pipe IDs), `edges` (flow connections) |

Full spec: [`docs/data_contracts.md`](docs/data_contracts.md)

## Trust Signals

1. **Classification Certainty**: probability from the neural network
2. **Geometric Fit Quality**: RMSE between scan points and fitted CAD shape
3. **Surface Coverage %**: share of the object's surface backed by laser points
4. **Boundary Occlusion Proximity**: penalty for line-of-sight shadows

Objects are colour-coded: green = auto-approve, yellow/red = flagged for review.

## Getting Started

```bash
git clone https://github.com/<org>/scan2bim-trust.git
cd scan2bim-trust
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Run the dashboard on sample data
streamlit run verification_ui/app.py
```

## Team Workflow

- `main` is protected; merge via pull request only
- Branch naming: `sim/<task>`, `ml/<task>`, `ui/<task>`
- One GitHub issue per duty, assigned to its owner
- Never commit large point clouds; share via Drive or use Git LFS for small samples
- Any change to a data contract needs a PR reviewed by both sides of the handshake

## Tech Stack

Python · Blender · HELIOS++ · Open3D · PyTorch · scikit-learn · NetworkX · Streamlit

## Status

| Module | Status |
|---|---|
| Data contracts + samples | ⬜ |
| Synthetic data pipeline | ⬜ |
| Segmentation model | ⬜ |
| Trust signal engine | ⬜ |
| P&ID graph cross-check | ⬜ |
| Streamlit dashboard | ⬜ |

## Team

| Role | Name |
|---|---|
| Mechanical | |
| CSIT 1 (Sim & Data) | |
| CSIT 2 (ML) | |
| CSIT 3 (Verification & UI) | |

## License

MIT
