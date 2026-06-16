"""Topology Explorer page: persistence diagrams, images, Betti curves."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from barcode.data_pipeline import extract_windows
from barcode.topo_features import (
    BettiCurve,
    PersistenceImage,
    align_diagrams,
    build_persistence_pipeline,
    compute_diagrams,
    compute_reference_diagram,
    wasserstein_scores,
)
from barcode.ui.components import header, load_or_synthesize, param_strip, sidebar_section
from barcode.ui.theme import PALETTE, apply_plotly_template


@st.cache_data(show_spinner="Computing persistent homology...")
def _compute_topology(X_normal: np.ndarray, X_attack: np.ndarray, window_size: int, step: int):
    normal_windows = extract_windows(X_normal, window_size=window_size, step=step)
    attack_windows = extract_windows(X_attack, window_size=window_size, step=step)
    if normal_windows.shape[0] == 0 or attack_windows.shape[0] == 0:
        return None
    pipeline = build_persistence_pipeline(homology_dimensions=(0, 1), n_jobs=1)
    normal_diag = compute_diagrams(normal_windows, pipeline)
    attack_diag = compute_diagrams(attack_windows, pipeline)
    reference = compute_reference_diagram(normal_diag)
    normal_scores = wasserstein_scores(normal_diag, reference, dimension=1)
    attack_scores = wasserstein_scores(attack_diag, reference, dimension=1)
    return {
        "normal_diag": normal_diag,
        "attack_diag": attack_diag,
        "reference": reference,
        "normal_scores": normal_scores,
        "attack_scores": attack_scores,
    }


def _plot_persistence_diagram(diag: np.ndarray, title: str, dist: float | None = None) -> go.Figure:
    fig = go.Figure()
    finite = diag[diag[:, 1] > 0]  # drop padded (0,0) points
    for hom_dim, color, name in [(0, PALETTE["accent"], "H0"), (1, PALETTE["accent2"], "H1")]:
        mask = finite[:, 2] == hom_dim
        if mask.any():
            fig.add_trace(go.Scatter(
                x=finite[mask, 0], y=finite[mask, 1],
                mode="markers", name=name,
                marker={"color": color, "size": 8, "line": {"color": PALETTE["bg"], "width": 1}},
            ))
    # diagonal
    if finite.size > 0:
        m = float(finite[:, :2].max())
        fig.add_trace(go.Scatter(
            x=[0, m], y=[0, m], mode="lines",
            line={"color": PALETTE["muted"], "dash": "dash", "width": 1},
            name="diagonal", showlegend=False,
        ))
    suffix = f"  (W₂ = {dist:.3f})" if dist is not None else ""
    fig.update_layout(title=title + suffix, xaxis_title="birth", yaxis_title="death", height=400)
    apply_plotly_template(fig)
    return fig


def render() -> None:
    header("Topology Explorer", "Persistence diagrams, images, and Betti curves per window.")

    data = load_or_synthesize()
    X = data["X"]
    y = data["y"]
    atypes = data["attack_types"]

    available_attacks = sorted({a for a, yi in zip(atypes, y) if yi == 1})
    if not available_attacks:
        st.info("No attack samples available — synthesize or supply CICIDS2017 data.")
        return

    def _commit_topology(attack: str, w: int, s: int) -> None:
        st.session_state["topology_committed"] = {
            "attack": attack,
            "window_size": int(w),
            "step": int(s),
        }

    with st.sidebar:
        sidebar_section("Topology controls", "Diagram setup")
        attack_choice = st.selectbox(
            "Attack type to compare", available_attacks, key="topology_attack_choice"
        )
        window_size = st.slider("Window size", 20, 100, 50, step=10, key="topology_window_size")
        step = st.slider("Step", 10, 50, 25, step=5, key="topology_step")
        # Pass current widget values via `args` so the callback doesn't depend
        # on session_state lookups, which can be flaky across rerun timing.
        st.button(
            "Apply / Recompute topology",
            key="topology_apply",
            type="primary",
            on_click=_commit_topology,
            args=(attack_choice, int(window_size), int(step)),
        )

    pending = {"attack": attack_choice, "window_size": int(window_size), "step": int(step)}

    # First visit -> auto-commit so the page renders something.
    if "topology_committed" not in st.session_state:
        st.session_state["topology_committed"] = pending

    committed = st.session_state["topology_committed"]
    param_strip(active=committed, pending=pending)

    X_normal = X[y == 0][:600]
    X_attack = X[atypes == committed["attack"]][:300]
    topo = _compute_topology(X_normal, X_attack, committed["window_size"], committed["step"])
    if topo is None:
        st.warning("Not enough data to build windows at this configuration.")
        return

    # Override the page-local variables with the committed ones so every plot
    # below uses the same parameters reflected in the strip above.
    attack_choice = committed["attack"]
    window_size = committed["window_size"]
    step = committed["step"]

    # Pick a specific attack diagram to display.
    n_attack = topo["attack_diag"].shape[0]
    with st.sidebar:
        sidebar_section("Window inspector", "Selected diagram")
        sel_idx = st.slider(
            "Attack window index",
            0,
            max(n_attack - 1, 0),
            0,
            key="topology_attack_window_index",
        )

    sel_idx = int(sel_idx)
    selected = topo["attack_diag"][sel_idx : sel_idx + 1]
    dist = float(topo["attack_scores"][sel_idx])

    c1, c2 = st.columns(2)
    with c1:
        st.plotly_chart(
            _plot_persistence_diagram(topo["reference"][0], "Reference (mean BENIGN)"),
            use_container_width=True,
        )
    with c2:
        st.plotly_chart(
            _plot_persistence_diagram(selected[0], f"{attack_choice} window #{sel_idx}", dist),
            use_container_width=True,
        )

    # --- Persistence images side by side ---
    st.markdown("##### Persistence images")
    pi = PersistenceImage(n_bins=20)
    ref_aligned, sel_aligned = align_diagrams(topo["reference"], selected)
    images = pi.fit_transform(np.concatenate([ref_aligned, sel_aligned], axis=0))
    # images shape (2, n_dims, n_bins, n_bins) — pick H1.
    h1_ref = images[0, 1]
    h1_sel = images[1, 1]
    ic1, ic2 = st.columns(2)
    with ic1:
        fig = go.Figure(go.Heatmap(z=h1_ref, colorscale=[[0, PALETTE["bg"]], [1, PALETTE["accent"]]]))
        fig.update_layout(title="Reference H1", height=320)
        apply_plotly_template(fig)
        st.plotly_chart(fig, use_container_width=True)
    with ic2:
        fig = go.Figure(go.Heatmap(z=h1_sel, colorscale=[[0, PALETTE["bg"]], [1, PALETTE["accent2"]]]))
        fig.update_layout(title=f"{attack_choice} H1", height=320)
        apply_plotly_template(fig)
        st.plotly_chart(fig, use_container_width=True)

    # --- Betti curves ---
    st.markdown("##### Betti curves")
    bc = BettiCurve(n_bins=30)
    betti = bc.fit_transform(np.concatenate([ref_aligned, sel_aligned], axis=0))
    fig = go.Figure()
    for label_name, idx, color in [("reference H0", (0, 0), PALETTE["accent"]),
                                    ("reference H1", (0, 1), PALETTE["accent2"]),
                                    (f"{attack_choice} H0", (1, 0), PALETTE["warning"]),
                                    (f"{attack_choice} H1", (1, 1), PALETTE["danger"])]:
        y_vals = np.asarray(betti[idx[0], idx[1]], dtype=float)
        fig.add_trace(go.Scatter(
            y=y_vals, mode="lines", name=str(label_name),
            line={"color": color, "width": 2},
        ))
    fig.update_layout(title="Betti number vs filtration parameter", height=320,
                      xaxis_title="filtration bin", yaxis_title="Betti number")
    apply_plotly_template(fig)
    st.plotly_chart(fig, use_container_width=True)

    # --- Score distribution ---
    st.markdown("##### Score distribution")
    fig = go.Figure()
    fig.add_trace(go.Histogram(
        x=np.asarray(topo["normal_scores"], dtype=float),
        name="BENIGN", opacity=0.6,
        marker_color=PALETTE["accent"], nbinsx=30,
    ))
    fig.add_trace(go.Histogram(
        x=np.asarray(topo["attack_scores"], dtype=float),
        name=str(attack_choice), opacity=0.6,
        marker_color=PALETTE["danger"], nbinsx=30,
    ))
    fig.update_layout(barmode="overlay", height=320, xaxis_title="Wasserstein distance", yaxis_title="count")
    apply_plotly_template(fig)
    st.plotly_chart(fig, use_container_width=True)
