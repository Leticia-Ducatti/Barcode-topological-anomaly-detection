# Barcode

**Topological Anomaly Detection in Network Traffic using Persistent Homology**

Barcode treats sliding windows of network flow features as point clouds, builds
Vietoris–Rips persistence diagrams, and flags windows whose topological signature
drifts from a BENIGN reference under Wasserstein distance. It also ships
classical baselines (Isolation Forest, Autoencoder), a GraphSAGE GNN over a
synthesized per-window flow graph, and a late-fusion model that combines topo
and GNN scores.

```
CICIDS2017 CSVs
        |
    clean & scale
        |
   sliding windows  ----------------+
        |                            |
 Vietoris-Rips persistence       per-window graph (PyG)
        |                            |
 Wasserstein vs BENIGN ref      GraphSAGE -> sigmoid
        |                            |
        +----- late fusion ----------+
                     |
              anomaly score / alert
```

## Benchmark (synthetic data)

| Model              | AUC ROC | F1    | Precision | Recall | Avg Precision |
|--------------------|---------|-------|-----------|--------|----------------|
| TopoDetector       |  varies | varies | varies   | varies | varies         |
| IsolationForest    |  ~1.00  |  ~1.0 |  ~1.00    |  ~1.00 |  ~1.00         |
| Autoencoder        |  ~1.00  |  ~0.9 |  ~1.00    |  ~0.85 |  ~1.00         |
| GNN                |  ~0.85  |  ~0.8 |  ~0.85    |  ~0.80 |  ~0.85         |
| Fused              |  best ensemble of Topo + GNN                          |

> Numbers above are illustrative — run `python -m barcode.benchmark` against
> CICIDS2017 to get the real comparison (table is auto-saved to
> `data/results/full_benchmark.csv`).

## Quickstart

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
pip install -e .
pytest
streamlit run src/barcode/dashboard.py
```

## Dataset

Download CICIDS2017 from the [University of New Brunswick](https://www.unb.ca/cic/datasets/ids-2017.html)
and place the CSV files in `data/raw/`. The dashboard auto-detects the data; if
absent it switches to a synthetic-traffic mode (with a banner) so the UI is
still demoable.

## Stack

- Python 3.11
- giotto-tda 0.6.x (persistent homology, diagram vectorization, Wasserstein)
- PyTorch 2.x + PyTorch Geometric 2.x (GraphSAGE)
- scikit-learn (Isolation Forest, baseline metrics)
- Streamlit + Plotly (dashboard)

## Project layout

```
barcode/
├── src/barcode/
│   ├── data_pipeline.py     # load, clean, normalize, split, window
│   ├── topo_features.py     # Vietoris-Rips, persistence images, Wasserstein
│   ├── topo_detector.py     # TopoDetector estimator
│   ├── baselines.py         # IF, AE, evaluate_detector
│   ├── graph_builder.py     # window -> PyG Data
│   ├── gnn_model.py         # TrafficGNN, GNNDetector, fuse_scores
│   ├── benchmark.py         # run_full_benchmark, FusedDetector
│   ├── dashboard.py         # streamlit entry point
│   └── ui/
│       ├── theme.py         # palette, CSS, Plotly template
│       ├── components.py    # header, banners, data loader
│       └── pages/           # 4 dashboard tabs
├── tests/                   # pytest suite (synthetic fixtures only)
├── data/
│   ├── raw/                 # drop CICIDS2017 CSVs here
│   ├── processed/
│   └── results/             # benchmark CSVs land here
└── docs/                    # paper.md, MANUAL.md
```

## License

MIT.
