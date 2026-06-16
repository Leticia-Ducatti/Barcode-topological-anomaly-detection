"""Benchmark page: model comparison table, ROC, per-attack metrics, radar."""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from sklearn.metrics import roc_curve

from barcode.baselines import (
    AutoencoderDetector,
    IsolationForestDetector,
    evaluate_detector,
)
from barcode.benchmark import benchmark_models, make_window_labels
from barcode.gnn_model import GNNDetector
from barcode.topo_detector import TopoDetector
from barcode.ui.components import header, load_or_synthesize, param_strip, sidebar_section
from barcode.ui.theme import PALETTE, apply_plotly_template


@st.cache_data(show_spinner="Running benchmark...")
def _run_benchmark(_X, _y, _atypes, window_size: int, step: int) -> dict:
    rng = np.random.default_rng(0)
    benign = np.flatnonzero(_y == 0)
    benign = rng.permutation(benign)
    n_train = int(0.7 * len(benign))
    n_val = int(0.1 * len(benign))
    train_idx = benign[:n_train]
    val_idx = benign[n_train : n_train + n_val]
    benign_test = benign[n_train + n_val :]
    attack = np.flatnonzero(_y == 1)
    # IMPORTANT: keep test rows in contiguous BENIGN / attack blocks rather than
    # shuffling. Window-based detectors (Topo, GNN) aggregate per-sample labels
    # into per-window labels with the "any attack in window" rule, which collapses
    # to all-positive when attack/BENIGN rows are interleaved — making AUC undefined.
    # Sample-based detectors (IF, AE) are order-invariant, so this ordering is safe.
    test_idx = np.concatenate([benign_test, attack])

    split = {
        "X_train": _X[train_idx],
        "X_val": _X[val_idx],
        "X_test": _X[test_idx],
        "y_test": _y[test_idx],
        "attack_types_test": _atypes[test_idx],
    }

    detectors = {
        "TopoDetector": TopoDetector(window_size=window_size, step=step, n_jobs=1),
        "IsolationForest": IsolationForestDetector(n_estimators=100),
        "Autoencoder": AutoencoderDetector(n_epochs=10, batch_size=128, device="cpu"),
        "GNN": GNNDetector(window_size=window_size, step=step, n_epochs=5, device="cpu"),
    }
    df = benchmark_models(detectors, split, window_size=window_size, step=step)

    # Also collect ROC curve data per model.
    roc_data: dict[str, dict] = {}
    for name, det in detectors.items():
        scores = det.score_samples(split["X_test"])
        if isinstance(det, (TopoDetector, GNNDetector)):
            win_y, _ = make_window_labels(split["y_test"], None, window_size, step)
            y_eval = win_y[: len(scores)]
        else:
            y_eval = split["y_test"][: len(scores)]
        if len(np.unique(y_eval)) >= 2:
            fpr, tpr, _ = roc_curve(y_eval, scores)
            roc_data[name] = {"fpr": fpr, "tpr": tpr,
                              "auc": float(df[(df["model"] == name) & (df["attack_type"] == "overall")]["auc_roc"].iloc[0])}
    return {"results": df, "roc": roc_data}


def _format_summary(df: pd.DataFrame) -> pd.DataFrame:
    overall = df[df["attack_type"] == "overall"].copy()
    overall = overall.drop(columns=["attack_type"]).set_index("model")
    return overall.round(3)


def render() -> None:
    header("Benchmark", "Model comparison on the test split — AUC, F1, precision, recall.")

    def _commit_benchmark(w: int, s: int) -> None:
        st.session_state["benchmark_committed"] = {
            "window_size": int(w),
            "step": int(s),
        }

    data = load_or_synthesize()
    with st.sidebar:
        sidebar_section("Benchmark controls", "Evaluation run")
        window_size = st.slider("Window size", 20, 100, 50, step=10, key="benchmark_window_size")
        step = st.slider("Step", 10, 50, 25, step=5, key="benchmark_step")
        metric_choice = st.selectbox(
            "Metric (bar chart)",
            ["auc_roc", "f1", "precision", "recall", "avg_precision"],
            key="benchmark_metric",
        )
        st.button(
            "Run benchmark",
            key="benchmark_run",
            type="primary",
            on_click=_commit_benchmark,
            args=(int(window_size), int(step)),
        )

    pending = {"window_size": int(window_size), "step": int(step)}

    # The metric selector is cheap (chart redraw only), so it always reflects
    # current sidebar state. Window size / step are expensive (refit Topo + GNN),
    # so they only commit when Run-benchmark is clicked.
    if "benchmark_committed" not in st.session_state:
        st.session_state["benchmark_committed"] = pending

    committed = st.session_state["benchmark_committed"]
    param_strip(
        active={**committed, "metric (live)": metric_choice},
        pending=pending,
    )

    bench = _run_benchmark(
        data["X"], data["y"], data["attack_types"],
        committed["window_size"], committed["step"],
    )
    results = bench["results"]
    window_size = committed["window_size"]
    step = committed["step"]

    # --- Summary table ---
    st.markdown("##### Overall metrics")
    summary = _format_summary(results)

    def highlight(col: pd.Series) -> list[str]:
        # Skip NaN, mark best=success, worst=danger.
        valid = col.dropna()
        if valid.empty:
            return ["" for _ in col]
        best, worst = valid.max(), valid.min()
        styles = []
        for v in col:
            if pd.isna(v):
                styles.append("")
            elif v == best:
                styles.append(f"color: {PALETTE['success']}; font-weight: 600;")
            elif v == worst:
                styles.append(f"color: {PALETTE['danger']};")
            else:
                styles.append("")
        return styles

    styled = summary.style.apply(highlight, axis=0).format("{:.3f}", na_rep="—")
    st.dataframe(styled, use_container_width=True)

    # --- ROC curves ---
    st.markdown("##### ROC curves")
    fig = go.Figure()
    for name, payload in bench["roc"].items():
        fig.add_trace(go.Scatter(
            x=np.asarray(payload["fpr"], dtype=float),
            y=np.asarray(payload["tpr"], dtype=float),
            mode="lines",
            name=f"{name} (AUC={float(payload['auc']):.3f})",
            line={"width": 2},
        ))
    fig.add_trace(go.Scatter(x=[0, 1], y=[0, 1], mode="lines",
                              line={"dash": "dash", "color": PALETTE["muted"], "width": 1},
                              name="random", showlegend=False))
    fig.update_layout(height=420, xaxis_title="False positive rate", yaxis_title="True positive rate",
                      xaxis_range=[0, 1], yaxis_range=[0, 1])
    apply_plotly_template(fig)
    st.plotly_chart(fig, use_container_width=True)

    # --- Per-attack-type breakdown ---
    st.markdown("##### Per-attack-type breakdown")
    per_atype = results[results["attack_type"] != "overall"].copy()
    if per_atype.empty:
        st.info("No per-attack-type rows produced — likely a single-class test set.")
    else:
        fig = go.Figure()
        for model in per_atype["model"].unique():
            sub = per_atype[per_atype["model"] == model]
            fig.add_trace(go.Bar(
                x=[str(a) for a in sub["attack_type"].tolist()],
                y=[float(v) if not pd.isna(v) else 0.0 for v in sub[metric_choice].tolist()],
                name=str(model),
            ))
        fig.update_layout(
            barmode="group", height=380,
            yaxis_title=str(metric_choice), xaxis_title="attack type",
        )
        apply_plotly_template(fig)
        st.plotly_chart(fig, use_container_width=True)

    # --- Radar (overall metrics) ---
    st.markdown("##### Radar — overall metrics")
    metric_axes = ["auc_roc", "f1", "precision", "recall", "avg_precision"]
    fig = go.Figure()
    for model in summary.index:
        row = [float(v) for v in summary.loc[model, metric_axes].fillna(0.0).tolist()]
        fig.add_trace(go.Scatterpolar(
            r=row + [row[0]],
            theta=list(metric_axes) + [metric_axes[0]],
            fill="toself",
            name=str(model),
            opacity=0.5,
        ))
    fig.update_layout(polar={"radialaxis": {"range": [0, 1], "color": PALETTE["text2"]}},
                      height=420)
    apply_plotly_template(fig)
    st.plotly_chart(fig, use_container_width=True)
