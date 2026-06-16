"""Attack Analysis page: per-attack feature distributions and signatures."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from barcode.data_pipeline import DEFAULT_FEATURES, extract_windows
from barcode.topo_features import (
    build_persistence_pipeline,
    compute_diagrams,
)
from barcode.ui.components import header, load_or_synthesize, param_strip, sidebar_section
from barcode.ui.theme import PALETTE, apply_plotly_template


def _top_discriminative_features(X_benign: np.ndarray, X_attack: np.ndarray, k: int = 5) -> list[int]:
    """Rank features by absolute mean difference. Returns plain Python ints."""
    diff = np.abs(X_attack.mean(axis=0) - X_benign.mean(axis=0))
    return [int(i) for i in np.argsort(diff)[::-1][:k]]


def render() -> None:
    header("Attack Analysis", "Per-attack-type feature distributions and topological signatures.")

    data = load_or_synthesize()
    X = data["X"]
    y = data["y"]
    atypes = data["attack_types"]

    available = sorted({a for a, yi in zip(atypes, y) if yi == 1})
    if not available:
        st.info("No attack samples available.")
        return

    with st.sidebar:
        sidebar_section("Attack selector", "Class focus")
        atk = st.selectbox("Attack type", available, key="attack_type_choice")
        sample_n = int((atypes == atk).sum())
        st.markdown(f"**Samples:** `{sample_n}`")

    param_strip(active={"attack": atk, "samples": int((atypes == atk).sum())})

    X_b = X[atypes == "BENIGN"]
    X_a = X[atypes == atk]

    if len(X_b) == 0 or len(X_a) == 0:
        st.warning("Not enough samples for this attack type.")
        return

    # --- Feature distribution: violin plots of top-5 discriminative features ---
    st.markdown("##### Feature distributions (top 5 discriminative)")
    top_idx = _top_discriminative_features(X_b, X_a, k=5)
    n_features_total = X_b.shape[1]
    feature_names = (
        DEFAULT_FEATURES if n_features_total == len(DEFAULT_FEATURES)
        else [f"feature_{i}" for i in range(n_features_total)]
    )

    fig = go.Figure()
    first_idx = top_idx[0]
    for i in top_idx:
        is_first = bool(i == first_idx)
        fig.add_trace(go.Violin(
            y=X_b[:, i], x=[feature_names[i]] * len(X_b),
            name="BENIGN", side="negative", line_color=PALETTE["accent"],
            showlegend=is_first,
        ))
        fig.add_trace(go.Violin(
            y=X_a[:, i], x=[feature_names[i]] * len(X_a),
            name=atk, side="positive", line_color=PALETTE["danger"],
            showlegend=is_first,
        ))
    fig.update_layout(violinmode="overlay", height=420)
    apply_plotly_template(fig)
    st.plotly_chart(fig, use_container_width=True)

    # --- Topo signature comparison ---
    st.markdown("##### Topological signature (mean persistence diagrams)")
    windows_b = extract_windows(X_b[:400], window_size=50, step=25)
    windows_a = extract_windows(X_a[:400], window_size=50, step=25)
    if windows_b.shape[0] and windows_a.shape[0]:
        pipeline = build_persistence_pipeline(homology_dimensions=(0, 1), n_jobs=1)
        diag_b = compute_diagrams(windows_b, pipeline)
        diag_a = compute_diagrams(windows_a, pipeline)

        c1, c2 = st.columns(2)
        for col, diag, title, color in [(c1, diag_b.mean(axis=0), "BENIGN signature", PALETTE["accent"]),
                                          (c2, diag_a.mean(axis=0), f"{atk} signature", PALETTE["danger"])]:
            fig = go.Figure()
            finite = diag[diag[:, 1] > 0]
            fig.add_trace(go.Scatter(
                x=finite[:, 0], y=finite[:, 1], mode="markers",
                marker={"color": color, "size": 7}, showlegend=False,
            ))
            if finite.size:
                m = float(finite[:, :2].max())
                fig.add_trace(go.Scatter(x=[0, m], y=[0, m], mode="lines",
                                          line={"color": PALETTE["muted"], "dash": "dash"},
                                          showlegend=False))
            fig.update_layout(title=title, xaxis_title="birth", yaxis_title="death", height=360)
            apply_plotly_template(fig)
            col.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Insufficient samples to compute persistence diagrams at this window size.")

    # --- Confusion-matrix style heatmap (synthetic prediction check) ---
    st.markdown("##### Detection summary")
    rate_text = "BENIGN" if (atypes == "BENIGN").any() else "—"
    cols = st.columns(3)
    cols[0].metric("Samples", f"{int(sample_n)}")
    cols[1].metric(
        "Mean feature shift",
        f"{float(np.linalg.norm(X_a.mean(axis=0) - X_b.mean(axis=0))):.3f}",
    )
    cols[2].metric(
        "Std ratio (atk/benign)",
        f"{float(X_a.std() / max(float(X_b.std()), 1e-9)):.2f}",
    )
