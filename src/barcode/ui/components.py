"""Reusable UI components and synthetic data helpers for the dashboard."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import streamlit as st

from barcode.data_pipeline import DEFAULT_FEATURES, preprocess
from barcode.ui.theme import GRADIENTS, PALETTE


def status_banner(alert: bool, label: str) -> None:
    cls = "barcode-status-alert" if alert else "barcode-status-ok"
    dot = PALETTE["danger"] if alert else PALETTE["success"]
    st.markdown(
        f"""<div class="{cls}">
          <span class="barcode-status-dot" style="background:{dot};"></span>{label}
        </div>""",
        unsafe_allow_html=True,
    )


def data_missing_warning() -> None:
    st.warning(
        "No external traffic dataset is currently active. Running in **demo** mode; "
        "all numbers below come from generated traffic, not the real benchmark."
    )


def data_source_strip(real_data: bool) -> None:
    """Render a compact sidebar indicator for the active traffic source."""
    label = "Live dataset" if real_data else "Demo traffic"
    meta = "Observed flows active" if real_data else "Synthetic stream active"
    color = PALETTE["success"] if real_data else PALETTE["warning"]
    st.markdown(
        f"""
        <div style="display:flex;align-items:center;gap:12px;margin:14px 0 16px 0;
                    padding:13px 13px;border:1px solid {PALETTE['border']};border-radius:14px;
                    background:{GRADIENTS['panel']};backdrop-filter:blur(8px);
                    box-shadow:inset 0 1px 0 rgba(255,255,255,0.05),0 14px 30px -20px rgba(0,0,0,0.8);">
          <span style="position:relative;width:34px;height:34px;border-radius:50%;
                       background:radial-gradient(circle at 50% 50%,rgba(0,212,255,0.20),rgba(0,212,255,0.03) 68%);
                       border:1px solid rgba(0,212,255,0.28);flex:0 0 auto;">
            <span style="position:absolute;inset:9px;border-radius:50%;background:{color};
                         box-shadow:0 0 18px {color};"></span>
            <span style="position:absolute;inset:5px;border-radius:50%;border:1px solid {color};
                         opacity:0.34;"></span>
          </span>
          <span style="min-width:0;line-height:1.2;">
            <span style="display:block;font-family:'DM Sans',sans-serif;color:{PALETTE['text']};
                         font-size:13px;font-weight:700;">{label}</span>
            <span style="display:block;margin-top:4px;font-family:'JetBrains Mono',monospace;
                         color:{PALETTE['text2']};font-size:10px;letter-spacing:0.04em;
                         text-transform:uppercase;">{meta}</span>
          </span>
        </div>
        """,
        unsafe_allow_html=True,
    )


def sidebar_section(title: str, subtitle: Optional[str] = None) -> None:
    """Render a visual section title for sidebar controls."""
    subtitle_html = ""
    if subtitle:
        subtitle_html = (
            f"<div style=\"font-family:'JetBrains Mono',monospace;color:{PALETTE['text2']};"
            f"font-size:10px;margin-top:4px;text-transform:uppercase;letter-spacing:0.04em;\">"
            f"{subtitle}</div>"
        )
    st.markdown(
        f"""
        <div style="position:relative;margin:16px 0 10px 0;padding:14px 0 0 14px;
                    border-top:1px solid {PALETTE['border']};">
          <span style="position:absolute;left:0;top:16px;width:4px;height:17px;border-radius:2px;
                       background:{PALETTE['accent']};box-shadow:0 0 12px rgba(0,212,255,0.22);"></span>
          <div style="font-family:'IBM Plex Mono',monospace;color:{PALETTE['text']};
                      font-size:14px;font-weight:600;line-height:1.15;letter-spacing:0;">
            {title}
          </div>
          {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


# Stylized log-normal/normal parameters per class. The means roughly match
# the order of magnitude of real CICIDS2017 columns (microsecond durations,
# packet sizes capped near the Ethernet MTU, byte/packet rates spanning
# several decades). Exact values were chosen so each class produces a
# visibly distinct signature in feature space and in persistence diagrams,
# not to be a statistical clone of the real dataset.
_CLASS_PROFILES: dict = {
    "BENIGN": {
        "duration_mu": 13.0, "duration_sigma": 2.0,         # log-microseconds
        "fwd_pkts_mu": 2.5, "fwd_pkts_sigma": 1.2,           # log-count
        "bwd_pkts_mu": 2.4, "bwd_pkts_sigma": 1.2,
        "pkt_size_mu": 5.5, "pkt_size_sigma": 1.0,           # log-bytes
        "iat_mu": 11.0, "iat_sigma": 2.0,
        "rate_mu": 4.0, "rate_sigma": 1.5,                    # log-pkts/sec
    },
    "DDoS": {
        "duration_mu": 9.0, "duration_sigma": 1.0,
        "fwd_pkts_mu": 5.5, "fwd_pkts_sigma": 0.8,
        "bwd_pkts_mu": 0.5, "bwd_pkts_sigma": 0.8,            # very asymmetric
        "pkt_size_mu": 4.0, "pkt_size_sigma": 0.4,            # small packets
        "iat_mu": 6.5, "iat_sigma": 0.8,                       # very tight
        "rate_mu": 8.5, "rate_sigma": 0.8,                     # very high rate
    },
    "PortScan": {
        "duration_mu": 7.5, "duration_sigma": 1.0,             # very short
        "fwd_pkts_mu": 1.2, "fwd_pkts_sigma": 0.6,
        "bwd_pkts_mu": 0.3, "bwd_pkts_sigma": 0.5,
        "pkt_size_mu": 3.6, "pkt_size_sigma": 0.5,             # tiny SYN-like
        "iat_mu": 6.0, "iat_sigma": 1.0,
        "rate_mu": 5.5, "rate_sigma": 1.0,
    },
    "FTP-Patator": {
        "duration_mu": 14.0, "duration_sigma": 1.5,
        "fwd_pkts_mu": 3.0, "fwd_pkts_sigma": 0.7,
        "bwd_pkts_mu": 2.8, "bwd_pkts_sigma": 0.7,
        "pkt_size_mu": 5.0, "pkt_size_sigma": 0.4,             # consistent sizes
        "iat_mu": 9.5, "iat_sigma": 0.5,                        # periodic (tight)
        "rate_mu": 4.5, "rate_sigma": 0.7,
    },
    "SSH-Patator": {
        "duration_mu": 14.5, "duration_sigma": 1.5,
        "fwd_pkts_mu": 3.2, "fwd_pkts_sigma": 0.7,
        "bwd_pkts_mu": 3.0, "bwd_pkts_sigma": 0.7,
        "pkt_size_mu": 5.2, "pkt_size_sigma": 0.5,
        "iat_mu": 10.0, "iat_sigma": 0.6,
        "rate_mu": 4.2, "rate_sigma": 0.7,
    },
    "Web Attack - Brute Force": {
        "duration_mu": 14.5, "duration_sigma": 2.0,             # longer
        "fwd_pkts_mu": 3.5, "fwd_pkts_sigma": 1.0,
        "bwd_pkts_mu": 3.2, "bwd_pkts_sigma": 1.0,
        "pkt_size_mu": 6.0, "pkt_size_sigma": 1.0,
        "iat_mu": 11.5, "iat_sigma": 1.5,
        "rate_mu": 3.5, "rate_sigma": 1.2,
    },
    "Infiltration": {
        # Deliberately near-BENIGN — the hard case.
        "duration_mu": 13.5, "duration_sigma": 2.0,
        "fwd_pkts_mu": 2.6, "fwd_pkts_sigma": 1.2,
        "bwd_pkts_mu": 2.5, "bwd_pkts_sigma": 1.2,
        "pkt_size_mu": 5.4, "pkt_size_sigma": 1.0,
        "iat_mu": 11.5, "iat_sigma": 2.0,
        "rate_mu": 3.8, "rate_sigma": 1.5,
    },
    "Bot": {
        "duration_mu": 15.5, "duration_sigma": 1.0,             # long-lived beacons
        "fwd_pkts_mu": 2.0, "fwd_pkts_sigma": 0.5,
        "bwd_pkts_mu": 1.8, "bwd_pkts_sigma": 0.5,
        "pkt_size_mu": 4.5, "pkt_size_sigma": 0.4,
        "iat_mu": 13.0, "iat_sigma": 0.5,                       # very periodic
        "rate_mu": 2.0, "rate_sigma": 0.5,
    },
}


def _generate_class_block(rng: np.random.Generator, n: int, profile: dict) -> np.ndarray:
    """Draw `n` flow rows for one class using its log-normal/normal profile.

    Returns an ndarray shaped (n, len(DEFAULT_FEATURES)) with columns in
    DEFAULT_FEATURES order. Within-flow correlations are enforced by deriving
    dependent features from independently-sampled primaries (e.g. Avg Fwd
    Segment Size equals Fwd Packet Length Mean, matching the real dataset).
    """
    p = profile

    duration = rng.lognormal(p["duration_mu"], p["duration_sigma"], n)            # microseconds
    fwd_pkts = np.clip(rng.lognormal(p["fwd_pkts_mu"], p["fwd_pkts_sigma"], n), 1, 1e5)
    bwd_pkts = np.clip(rng.lognormal(p["bwd_pkts_mu"], p["bwd_pkts_sigma"], n), 0, 1e5)

    fwd_pkt_mean = np.clip(rng.lognormal(p["pkt_size_mu"], p["pkt_size_sigma"], n), 0, 1500)
    bwd_pkt_mean = np.clip(rng.lognormal(p["pkt_size_mu"], p["pkt_size_sigma"], n), 0, 1500)
    # Min/max bracket the mean with per-flow noise.
    fwd_pkt_min = np.clip(fwd_pkt_mean * rng.uniform(0.2, 1.0, n), 0, 1500)
    fwd_pkt_max = np.clip(fwd_pkt_mean * rng.uniform(1.0, 3.0, n), 0, 1500)
    bwd_pkt_min = np.clip(bwd_pkt_mean * rng.uniform(0.2, 1.0, n), 0, 1500)
    bwd_pkt_max = np.clip(bwd_pkt_mean * rng.uniform(1.0, 3.0, n), 0, 1500)

    total_fwd_len = fwd_pkts * fwd_pkt_mean
    total_bwd_len = bwd_pkts * bwd_pkt_mean

    flow_iat_mean = rng.lognormal(p["iat_mu"], p["iat_sigma"], n)
    flow_iat_std = flow_iat_mean * rng.uniform(0.05, 0.4, n)
    fwd_iat_mean = flow_iat_mean * rng.uniform(0.8, 1.2, n)
    bwd_iat_mean = flow_iat_mean * rng.uniform(0.8, 1.2, n)

    flow_packets_per_s = rng.lognormal(p["rate_mu"], p["rate_sigma"], n)
    flow_bytes_per_s = flow_packets_per_s * (fwd_pkt_mean + bwd_pkt_mean) * 0.5

    pkt_length_mean = (total_fwd_len + total_bwd_len) / np.maximum(fwd_pkts + bwd_pkts, 1)
    pkt_length_std = pkt_length_mean * rng.uniform(0.1, 0.6, n)
    avg_pkt_size = pkt_length_mean

    columns = {
        "Flow Duration": duration,
        "Total Fwd Packets": fwd_pkts,
        "Total Backward Packets": bwd_pkts,
        "Total Length of Fwd Packets": total_fwd_len,
        "Total Length of Bwd Packets": total_bwd_len,
        "Fwd Packet Length Max": fwd_pkt_max,
        "Fwd Packet Length Min": fwd_pkt_min,
        "Fwd Packet Length Mean": fwd_pkt_mean,
        "Bwd Packet Length Max": bwd_pkt_max,
        "Bwd Packet Length Min": bwd_pkt_min,
        "Bwd Packet Length Mean": bwd_pkt_mean,
        "Flow Bytes/s": flow_bytes_per_s,
        "Flow Packets/s": flow_packets_per_s,
        "Flow IAT Mean": flow_iat_mean,
        "Flow IAT Std": flow_iat_std,
        "Fwd IAT Mean": fwd_iat_mean,
        "Bwd IAT Mean": bwd_iat_mean,
        "Packet Length Mean": pkt_length_mean,
        "Packet Length Std": pkt_length_std,
        "Average Packet Size": avg_pkt_size,
        "Avg Fwd Segment Size": fwd_pkt_mean,    # In CICIDS these duplicate the means.
        "Avg Bwd Segment Size": bwd_pkt_mean,
    }
    return np.column_stack([columns[name] for name in DEFAULT_FEATURES])


@st.cache_data(show_spinner=False)
def synthetic_traffic(
    n_samples: int = 8000,
    benign_ratio: float = 0.80,
    attack_classes: tuple = (
        "DDoS",
        "PortScan",
        "FTP-Patator",
        "SSH-Patator",
        "Web Attack - Brute Force",
        "Infiltration",
        "Bot",
    ),
    seed: int = 42,
) -> pd.DataFrame:
    """Higher-fidelity CICIDS2017-like synthetic traffic.

    Each class is drawn from a per-feature log-normal/normal profile with
    within-flow correlations (total bytes derive from packet count × mean
    size; std features track their corresponding means; segment sizes
    duplicate packet-length means as they do in real CICIDS). Class
    imbalance defaults to 80% BENIGN.

    Returns a DataFrame with `DEFAULT_FEATURES`, `label`, and `attack_type`
    columns — the same shape `load_cicids` produces — so the rest of the
    pipeline is agnostic to which one ran.
    """
    if n_samples < 0:
        raise ValueError("n_samples must be non-negative.")
    if not (0.0 <= benign_ratio <= 1.0):
        raise ValueError("benign_ratio must be in [0, 1].")

    attack_classes = tuple(attack_classes)
    rng = np.random.default_rng(seed)
    if attack_classes:
        n_benign = int(round(n_samples * benign_ratio))
        n_benign = min(max(n_benign, 0), n_samples)
        n_attacks = n_samples - n_benign
        base_attack = n_attacks // len(attack_classes)
        remainder = n_attacks % len(attack_classes)
        attack_counts = [
            base_attack + (1 if i < remainder else 0)
            for i in range(len(attack_classes))
        ]
    else:
        n_benign = n_samples
        attack_counts = []

    blocks: list[pd.DataFrame] = []

    benign_arr = _generate_class_block(rng, n_benign, _CLASS_PROFILES["BENIGN"])
    benign_df = pd.DataFrame(benign_arr, columns=DEFAULT_FEATURES)
    benign_df["label"] = 0
    benign_df["attack_type"] = "BENIGN"
    blocks.append(benign_df)

    for cls, n_attack in zip(attack_classes, attack_counts):
        if cls not in _CLASS_PROFILES:
            raise KeyError(f"Unknown attack class '{cls}'.")
        arr = _generate_class_block(rng, n_attack, _CLASS_PROFILES[cls])
        df = pd.DataFrame(arr, columns=DEFAULT_FEATURES)
        df["label"] = 1
        df["attack_type"] = cls
        blocks.append(df)

    out = pd.concat(blocks, ignore_index=True)
    return out.sample(frac=1.0, random_state=seed).reset_index(drop=True)


def cicids_available(data_dir: str = "data/raw") -> bool:
    path = Path(data_dir)
    return path.exists() and any(path.glob("*.csv"))


@st.cache_resource(show_spinner=False)
def load_or_synthesize() -> dict:
    """Return a dict with X (np.ndarray), y, attack_types — real or synthetic."""
    if cicids_available():
        try:
            from barcode.data_pipeline import load_cicids
            df = load_cicids("data/raw")
            X, y, _ = preprocess(df)
            return {
                "X": X,
                "y": y,
                "attack_types": df["attack_type"].to_numpy(),
                "synthetic": False,
            }
        except Exception as exc:  # noqa: BLE001 — surface the error in the UI
            st.error(f"Failed to load CICIDS2017 ({exc}); falling back to synthetic data.")

    df = synthetic_traffic()
    X, y, _ = preprocess(df)
    return {"X": X, "y": y, "attack_types": df["attack_type"].to_numpy(), "synthetic": True}


def param_strip(active: dict, pending: Optional[dict] = None) -> None:
    """Render a single-line status of the parameters in use by the current view.

    Built as a single, flat HTML string with plain-text separators so Streamlit's
    markdown sanitizer doesn't fragment the inline styles. If `pending` differs
    from `active`, the diff is shown in amber so the user knows the controls
    are ahead of the visualization.
    """
    sep = ' <span style="color:' + PALETTE["muted"] + '">&middot;</span> '

    parts = []
    for k, v in active.items():
        parts.append(
            f'<span style="color:{PALETTE["text2"]}">{k}</span> '
            f'<span style="color:{PALETTE["text"]}">{v}</span>'
        )
    active_html = sep.join(parts)

    pending_html = ""
    if pending is not None and pending != active:
        diffs = []
        for k, v in pending.items():
            if active.get(k) != v:
                diffs.append(
                    f'<span style="color:{PALETTE["warning"]}">{k} &rarr; {v}</span>'
                )
        if diffs:
            pending_html = (
                f' &nbsp;&nbsp;<span style="padding:2px 8px;background:rgba(255,184,48,0.10);'
                f'border-left:2px solid {PALETTE["warning"]};color:{PALETTE["warning"]};'
                f'text-transform:uppercase;letter-spacing:0.06em;font-size:10px">pending</span> '
                + sep.join(diffs)
            )

    html = (
        f'<div style="font-family:\'JetBrains Mono\',monospace;font-size:11px;'
        f'padding:6px 0 10px 0;border-bottom:1px solid {PALETTE["border"]};'
        f'margin-bottom:14px;line-height:1.6;">'
        f'{active_html}{pending_html}'
        f'</div>'
    )
    st.markdown(html, unsafe_allow_html=True)


def header(title: str, subtitle: Optional[str] = None) -> None:
    subtitle_html = ""
    if subtitle:
        subtitle_html = (
            f"<div style=\"margin-top:5px;max-width:760px;font-family:'DM Sans',sans-serif;"
            f"color:{PALETTE['text2']};font-size:14px;line-height:1.4;\">{subtitle}</div>"
        )
    st.markdown(
        f"""
        <div style="position:relative;padding:4px 0 17px 18px;margin:16px 0 18px 0;
                    border-bottom:1px solid {PALETTE['border']};">
          <span style="position:absolute;left:0;top:7px;width:4px;height:42px;border-radius:2px;
                       background:{PALETTE['accent']};box-shadow:0 0 14px rgba(0,212,255,0.24);"></span>
          <div style="font-family:'JetBrains Mono',monospace;color:{PALETTE['accent']};
                      font-size:11px;line-height:1;text-transform:uppercase;letter-spacing:0;">
            Current view
          </div>
          <div style="margin-top:7px;font-family:'IBM Plex Mono',monospace;color:{PALETTE['text']};
                      font-size:20px;line-height:1.2;font-weight:600;letter-spacing:0;">
            {title}
          </div>
          {subtitle_html}
        </div>
        """,
        unsafe_allow_html=True,
    )
