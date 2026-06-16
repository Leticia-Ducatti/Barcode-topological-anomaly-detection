"""Live Detection page: streaming-style anomaly score view."""

from __future__ import annotations

import numpy as np
import plotly.graph_objects as go
import streamlit as st

from barcode.baselines import (
    AutoencoderDetector,
    IsolationForestDetector,
)
from barcode.benchmark import make_window_labels
from barcode.gnn_model import GNNDetector
from barcode.topo_detector import TopoDetector
from barcode.ui.components import (
    header,
    load_or_synthesize,
    param_strip,
    sidebar_section,
    status_banner,
)
from barcode.ui.theme import PALETTE, apply_plotly_template


@st.cache_resource(show_spinner="Fitting selected detector...")
def _fit_detector(model_name: str, X_train_bytes: bytes, X_val_bytes: bytes, n_features: int) -> object:
    """Cache fitted detectors by (model_name, data fingerprint).

    We pass byte fingerprints rather than the arrays themselves so cache
    invalidation is precise and `cache_resource`'s identity-based hashing
    doesn't refit on every rerun.
    """
    X_train = np.frombuffer(X_train_bytes, dtype=np.float64).reshape(-1, n_features)
    X_val = np.frombuffer(X_val_bytes, dtype=np.float64).reshape(-1, n_features)
    return _fit_detector_impl(model_name, X_train, X_val)


def _fit_detector_impl(model_name: str, X_train: np.ndarray, X_val: np.ndarray) -> object:
    if model_name == "TopoDetector":
        det = TopoDetector(window_size=50, step=25, n_jobs=1)
        det.fit(X_train)
        det.fit_threshold(X_val, percentile=95.0)
    elif model_name == "IsolationForest":
        det = IsolationForestDetector(n_estimators=100).fit(X_train)
        det.fit_threshold(X_val, percentile=95.0)
    elif model_name == "Autoencoder":
        det = AutoencoderDetector(n_epochs=15, batch_size=128, device="cpu").fit(X_train)
        det.fit_threshold(X_val, percentile=95.0)
    elif model_name == "GNN":
        det = GNNDetector(window_size=50, step=25, n_epochs=5, device="cpu").fit(X_train)
        det.fit_threshold(X_val, percentile=80.0)
    elif model_name == "Fused":
        from barcode.benchmark import FusedDetector
        det = FusedDetector(
            topo=TopoDetector(window_size=50, step=25, n_jobs=1),
            gnn=GNNDetector(window_size=50, step=25, n_epochs=5, device="cpu"),
            alpha=0.5,
        ).fit(X_train)
        det.fit_threshold(X_val, percentile=90.0)
    else:
        det = TopoDetector(window_size=50, step=25, n_jobs=1)
        det.fit(X_train)
        det.fit_threshold(X_val, percentile=95.0)
    return det


def render() -> None:
    header("Live Detection", "Streaming anomaly score against the BENIGN reference.")

    data = load_or_synthesize()
    X = data["X"]
    y = data["y"]
    atypes = data["attack_types"]

    model_name = st.session_state.get("selected_model", "TopoDetector")

    with st.sidebar:
        sidebar_section("Stream controls", "Live scoring")
        max_windows = st.slider("Window count", 20, 200, 80, step=10, key="live_max_windows")
        speed = st.select_slider(
            "Update speed", ["slow", "normal", "fast"], value="normal", key="live_speed"
        )
        inject = st.selectbox(
            "Inject attack",
            ["None", "DDoS", "PortScan", "FTP-Patator"],
            index=0,
            key="live_inject_attack",
        )
        show_threshold = st.checkbox("Show threshold", value=True, key="live_show_threshold")

    param_strip(active={
        "model": model_name,
        "max_windows": int(max_windows),
        "speed": speed,
        "inject": inject,
        "show_thr": bool(show_threshold),
    })

    # Build train/val/test split deterministically.
    rng = np.random.default_rng(0)
    benign_idx = np.flatnonzero(y == 0)
    benign_idx = rng.permutation(benign_idx)
    n_train = int(0.7 * len(benign_idx))
    n_val = int(0.1 * len(benign_idx))
    X_train = X[benign_idx[:n_train]]
    X_val = X[benign_idx[n_train : n_train + n_val]]

    # Speed multiplier — affects how much data we score per rerun (so the slider
    # actually feels different rather than being a pure cosmetic toggle).
    speed_multiplier = {"slow": 0.5, "normal": 1.0, "fast": 1.5}[speed]

    # Build a stream sized to roughly produce `max_windows` windows
    # (window_size=50, step=25 => one window per ~25 new samples plus 25-sample head).
    target_samples = int(max_windows * 25 * speed_multiplier + 50)
    benign_pool_size = max(int(target_samples * 0.7), 1)
    test_benign = X[benign_idx[n_train + n_val :]][:benign_pool_size]

    if inject != "None":
        attack_idx = np.flatnonzero(atypes == inject)
        if len(attack_idx) > 0:
            n_attack_rows = max(int(target_samples * 0.3), 1)
            attack_rows = X[attack_idx[: min(n_attack_rows, len(attack_idx))]]
            head_n = len(test_benign) // 2
            stream_X = np.vstack([test_benign[:head_n], attack_rows, test_benign[head_n:]])
            stream_y = np.concatenate([
                np.zeros(head_n, dtype=int),
                np.ones(len(attack_rows), dtype=int),
                np.zeros(len(test_benign) - head_n, dtype=int),
            ])
            stream_atypes = np.concatenate([
                np.array(["BENIGN"] * head_n),
                np.array([inject] * len(attack_rows)),
                np.array(["BENIGN"] * (len(test_benign) - head_n)),
            ])
        else:
            stream_X = test_benign
            stream_y = np.zeros(len(test_benign), dtype=int)
            stream_atypes = np.array(["BENIGN"] * len(test_benign))
    else:
        stream_X = test_benign
        stream_y = np.zeros(len(test_benign), dtype=int)
        stream_atypes = np.array(["BENIGN"] * len(test_benign))

    X_train_c = np.ascontiguousarray(X_train, dtype=np.float64)
    X_val_c = np.ascontiguousarray(X_val, dtype=np.float64)
    detector = _fit_detector(
        model_name,
        X_train_c.tobytes(),
        X_val_c.tobytes(),
        X_train_c.shape[1],
    )
    scores = detector.score_samples(stream_X)
    threshold = getattr(detector, "threshold_", None)

    # Trim to exactly max_windows (or fewer, if the stream couldn't produce that many).
    max_windows = int(max_windows)
    scores = scores[:max_windows]
    if model_name in ("TopoDetector", "GNN", "Fused"):
        win_y, _ = make_window_labels(stream_y, None, 50, 25)
        win_y = win_y[: len(scores)]
    else:
        win_y = stream_y[: len(scores)]

    thr_value = float(threshold) if threshold is not None else float("inf")
    n_alerts = int((scores > thr_value).sum())
    pct_alerts = float(n_alerts) / max(len(scores), 1) * 100.0

    alert = bool(n_alerts > 0)
    label = (
        f"ALERT — {n_alerts} anomalies detected in last {len(scores)} windows"
        if alert
        else f"MONITORING — {len(scores)} windows clean"
    )
    status_banner(alert, label)
    st.write("")

    c1, c2, c3, c4 = st.columns(4)
    last_score = float(scores[-1]) if len(scores) else 0.0
    c1.metric("Anomaly Score", f"{last_score:.3f}")
    c2.metric("Windows Processed", f"{int(len(scores))}")
    c3.metric("Alerts Triggered", f"{int(n_alerts)}")
    c4.metric("Alert Rate", f"{pct_alerts:.1f}%")

    # --- Score timeline ---
    fig = go.Figure()
    x_ax = np.arange(len(scores), dtype=int)
    scores_f = np.asarray(scores, dtype=float)
    above_thr = scores_f > thr_value

    fig.add_trace(go.Scatter(
        x=x_ax, y=scores_f, mode="lines",
        line={"color": PALETTE["accent"], "width": 2},
        name="Anomaly score",
    ))
    fig.add_trace(go.Scatter(
        x=x_ax[above_thr], y=scores_f[above_thr], mode="markers",
        marker={"color": PALETTE["danger"], "size": 8},
        name="Alerts",
    ))
    if bool(show_threshold) and threshold is not None:
        fig.add_hline(
            y=float(threshold),
            line_dash="dash",
            line_color=PALETTE["warning"],
            annotation_text=f"thr={float(threshold):.3f}",
            annotation_position="top right",
        )

    fig.update_layout(height=380, title="Score timeline", showlegend=True)
    apply_plotly_template(fig)
    st.plotly_chart(fig, use_container_width=True)

    # --- Per-window inspector ---
    st.markdown("##### Window inspector")
    if len(scores) == 0:
        st.info("No windows produced at the current configuration.")
        return
    sel = st.slider(
        "Select window",
        0,
        int(max(len(scores) - 1, 0)),
        int(max(len(scores) - 1, 0)),
        key="live_window_inspector",
    )
    sel = int(sel)
    info_cols = st.columns([1, 1])
    info_cols[0].metric("Score", f"{float(scores[sel]):.4f}")
    info_cols[1].metric("Ground truth", "attack" if bool(win_y[sel]) else "benign")
