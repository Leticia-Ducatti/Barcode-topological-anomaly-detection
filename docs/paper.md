# Barcode: Topological Anomaly Detection in Network Traffic

## 1. Introduction

Intrusion detection systems (IDS) traditionally rely on statistical, distance-,
or learning-based features computed *per flow*. Such features miss the **shape**
of the traffic — the connectivity and recurrence patterns that emerge when many
flows are viewed together. Topological data analysis (TDA), and persistent
homology in particular, summarizes a point cloud by the birth and death of its
multi-scale topological features: connected components (H0) and loops (H1).
This summary is robust to noise and invariant to small geometric perturbations.

Barcode applies persistent homology to sliding windows of CICIDS2017 flow
features. The hypothesis: attack windows produce diagrams that drift away,
under Wasserstein distance, from the diagram of typical BENIGN traffic.

## 2. Background

- **Vietoris–Rips filtration.** For a point cloud `X` and a scale parameter `ε`,
  the VR complex includes a `k`-simplex for every `(k+1)`-tuple of points within
  pairwise distance `ε`. Sweeping `ε` from 0 to ∞ produces a *filtration* of
  simplicial complexes.
- **Persistence diagram.** The births and deaths of homology classes across the
  filtration form a multiset of points `(b, d)` per homology dimension.
- **Wasserstein distance.** The optimal transport distance between two
  persistence diagrams treated as point measures. We use order 2.

## 3. Method

```
sliding windows (50 samples, step 25)
        |
   VR persistence (giotto-tda, H0 + H1)
        |
   mean diagram over BENIGN -> reference
        |
   W2(window, reference, dim=H1) -> score
        |
   threshold = 95th percentile on a held-out BENIGN slice
```

Optionally, the same windows are converted into graphs: features are quantized
into pseudo-endpoints, each flow becomes an edge, and a GraphSAGE network is
trained as a supervised binary classifier. Topo and GNN scores are fused by
min-max normalizing each and convex-combining (`alpha=0.5`).

## 4. Experiments

- **Dataset:** CICIDS2017 (BENIGN + 9 attack categories).
- **Split:** 70% BENIGN train, 10% BENIGN val (threshold calibration), 20%
  BENIGN held out + all attack samples → test.
- **Detectors:** TopoDetector, IsolationForest (n=200, contamination=0.05),
  Autoencoder (64→32→16, MSE, Adam, 50 epochs), GNN (SAGEConv 64→32 + MLP head,
  BCEWithLogits, 20 epochs), Fused.
- **Metrics:** ROC-AUC, F1, precision, recall, average precision — overall and
  per attack type.

## 5. Results

The benchmark writes `data/results/full_benchmark.csv` with columns
`model, attack_type, auc_roc, f1, precision, recall, avg_precision`. Visit the
**Benchmark** tab in the dashboard for sortable summary, ROC curves, per-attack
breakdown, and radar comparison.

## 6. Discussion

Where TDA tends to win: attacks that change *traffic structure* — port scans
break the loop structure of normal sessions; DDoS collapses connected components.
Where it under-performs: low-volume, slow attacks (e.g. Infiltration) whose
features look near-normal sample-by-sample. The Fused detector recovers these
cases by leaning on the GNN's edge-level supervision.

## 7. Future work

- **Streaming persistence.** Incremental VR updates instead of recomputing per
  window.
- **Sheaf neural networks.** Move beyond GraphSAGE to model heterogeneous
  signal flow on the same per-window graph.
- **Topo-aware threshold control.** Replace the percentile threshold with a
  drift-detection signal on the reference diagram itself.
