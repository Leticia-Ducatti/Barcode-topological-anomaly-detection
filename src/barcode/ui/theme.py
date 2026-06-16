"""Theme: palette, fonts, Plotly template, CSS overrides for Streamlit."""

from __future__ import annotations

import streamlit as st


PALETTE = {
    "bg": "#080A12",
    "surface": "#10131C",
    "surface_hi": "#181C28",
    "border": "#23283A",
    "accent": "#2DD4FF",
    "accent2": "#8B5CF6",
    "danger": "#FF456B",
    "success": "#1FE08A",
    "warning": "#FFB838",
    "text": "#ECEEF6",
    "text2": "#969CB2",
    "muted": "#535A72",
    "grid": "#1B2030",
}

# Reusable gradient + glass tokens used by buttons, cards, and panels so the
# whole UI shares one dimensional language instead of flat fills.
GRADIENTS = {
    "accent": f"linear-gradient(135deg, {PALETTE['accent']} 0%, {PALETTE['accent2']} 100%)",
    "panel": "linear-gradient(160deg, rgba(24,28,40,0.92) 0%, rgba(16,19,28,0.92) 100%)",
    "raise": "linear-gradient(180deg, #1E2434 0%, #141826 100%)",
    "glass": "linear-gradient(160deg, rgba(255,255,255,0.05) 0%, rgba(255,255,255,0.01) 100%)",
}

FONT_IMPORT = (
    "https://fonts.googleapis.com/css2?"
    "family=IBM+Plex+Mono:wght@400;500;600"
    "&family=DM+Sans:wght@300;400;500;600"
    "&family=JetBrains+Mono:wght@400;500"
    "&display=swap"
)

PLOTLY_TEMPLATE = {
    "layout": {
        "paper_bgcolor": PALETTE["surface"],
        "plot_bgcolor": PALETTE["surface"],
        "font": {"family": "DM Sans, sans-serif", "color": PALETTE["text"], "size": 12},
        "colorway": [
            PALETTE["accent"],
            PALETTE["accent2"],
            PALETTE["success"],
            PALETTE["warning"],
            PALETTE["danger"],
            "#5BC0EB",
            "#FFA600",
        ],
        "xaxis": {
            "gridcolor": PALETTE["grid"],
            "zerolinecolor": PALETTE["grid"],
            "linecolor": PALETTE["border"],
            "tickfont": {"family": "JetBrains Mono, monospace", "size": 11},
        },
        "yaxis": {
            "gridcolor": PALETTE["grid"],
            "zerolinecolor": PALETTE["grid"],
            "linecolor": PALETTE["border"],
            "tickfont": {"family": "JetBrains Mono, monospace", "size": 11},
        },
        "legend": {"bgcolor": "rgba(0,0,0,0)", "font": {"family": "DM Sans, sans-serif"}},
        "margin": {"l": 50, "r": 30, "t": 50, "b": 50},
    }
}


def inject_css() -> None:
    """Inject the global dark-glass CSS overrides."""
    css = f"""
    <style>
    @import url('{FONT_IMPORT}');

    :root {{
        --ease: cubic-bezier(0.22, 0.61, 0.36, 1);
    }}

    /* Layered, slowly-drifting gradient mesh so the canvas feels alive
       instead of a flat fill — kept very low-contrast to not fight content. */
    html, body, [class*="css"], .stApp {{
        background-color: {PALETTE['bg']} !important;
        color: {PALETTE['text']} !important;
        font-family: 'DM Sans', sans-serif;
    }}
    .stApp {{
        background:
            radial-gradient(1100px 620px at 88% -8%, rgba(139,92,246,0.10), transparent 60%),
            radial-gradient(1000px 560px at -6% 8%, rgba(45,212,255,0.09), transparent 58%),
            radial-gradient(900px 700px at 50% 120%, rgba(139,92,246,0.06), transparent 60%),
            {PALETTE['bg']} !important;
        background-attachment: fixed;
        animation: barcode-bg-drift 24s ease-in-out infinite alternate;
    }}
    @keyframes barcode-bg-drift {{
        0%   {{ background-position: 0% 0%, 0% 0%, 0% 0%, 0 0; }}
        100% {{ background-position: 4% 3%, -3% 2%, 2% -3%, 0 0; }}
    }}

    /* Global fluidity: everything interactive eases rather than snaps. */
    a, button, input, select, textarea,
    .stButton > button, .stTabs [role="tab"],
    [data-baseweb="select"] > div, [role="slider"],
    [data-testid="stMetric"], [data-testid="stDataFrame"] {{
        transition: background 0.25s var(--ease), color 0.25s var(--ease),
                    border-color 0.25s var(--ease), box-shadow 0.25s var(--ease),
                    transform 0.22s var(--ease) !important;
    }}

    ::selection {{ background: rgba(45,212,255,0.30); color: {PALETTE['text']}; }}

    /* Slim, themed scrollbar to lose the default OS look. */
    ::-webkit-scrollbar {{ width: 10px; height: 10px; }}
    ::-webkit-scrollbar-track {{ background: transparent; }}
    ::-webkit-scrollbar-thumb {{
        background: linear-gradient(180deg, {PALETTE['surface_hi']}, {PALETTE['surface']});
        border: 2px solid {PALETTE['bg']};
        border-radius: 999px;
    }}
    ::-webkit-scrollbar-thumb:hover {{ background: {PALETTE['accent2']}; }}

    h1, h2, h3, h4, h5, h6 {{
        font-family: 'IBM Plex Mono', monospace !important;
        color: {PALETTE['text']} !important;
        letter-spacing: 0.02em;
    }}

    /* Gentle entrance so view switches feel fluid, not abrupt. */
    .main .block-container {{
        padding-top: 42px;
        animation: barcode-rise 0.5s var(--ease) both;
    }}
    @keyframes barcode-rise {{
        from {{ opacity: 0; transform: translateY(10px); }}
        to   {{ opacity: 1; transform: translateY(0); }}
    }}

    .barcode-app-header {{
        display: flex;
        align-items: flex-end;
        justify-content: space-between;
        gap: 22px;
        padding: 2px 0 18px 0;
        margin-bottom: 12px;
        border-bottom: 1px solid {PALETTE['border']};
    }}
    .barcode-brand-block {{
        min-width: 0;
    }}
    .barcode-brand-mark {{
        display: inline-flex;
        align-items: center;
        gap: 10px;
        font-family: 'IBM Plex Mono', monospace;
        color: {PALETTE['text']};
        font-size: 28px;
        line-height: 1;
        font-weight: 600;
        letter-spacing: 0;
    }}
    .barcode-brand-mark::before {{
        content: "";
        width: 8px;
        height: 28px;
        border-radius: 2px;
        background: linear-gradient(180deg, {PALETTE['accent']}, {PALETTE['accent2']});
        box-shadow: 0 0 18px rgba(0,212,255,0.22);
    }}
    .barcode-brand-copy {{
        margin-top: 7px;
        font-family: 'DM Sans', sans-serif;
        color: {PALETTE['text2']};
        font-size: 13px;
        line-height: 1.35;
    }}
    .barcode-header-badges {{
        display: flex;
        align-items: center;
        justify-content: flex-end;
        gap: 8px;
        flex-wrap: wrap;
    }}
    .barcode-header-badge {{
        display: inline-flex;
        align-items: center;
        height: 28px;
        padding: 0 10px;
        border-radius: 8px;
        border: 1px solid {PALETTE['border']};
        background: rgba(17,19,24,0.74);
        color: {PALETTE['text2']};
        font-family: 'JetBrains Mono', monospace;
        font-size: 11px;
        line-height: 1;
        letter-spacing: 0;
        white-space: nowrap;
    }}

    .barcode-page-header {{
        position: relative;
        padding: 4px 0 17px 18px;
        margin: 16px 0 18px 0;
        border-bottom: 1px solid {PALETTE['border']};
    }}
    .barcode-page-header::before {{
        content: "";
        position: absolute;
        left: 0;
        top: 7px;
        width: 4px;
        height: calc(100% - 24px);
        min-height: 42px;
        border-radius: 2px;
        background: {PALETTE['accent']};
        box-shadow: 0 0 14px rgba(0,212,255,0.24);
    }}
    .barcode-page-kicker {{
        font-family: 'JetBrains Mono', monospace;
        color: {PALETTE['accent']};
        font-size: 11px;
        line-height: 1;
        text-transform: uppercase;
        letter-spacing: 0;
    }}
    .barcode-page-title {{
        margin-top: 7px;
        font-family: 'IBM Plex Mono', monospace;
        color: {PALETTE['text']};
        font-size: 20px;
        line-height: 1.2;
        font-weight: 600;
        letter-spacing: 0;
    }}
    .barcode-page-subtitle {{
        margin-top: 5px;
        max-width: 760px;
        font-family: 'DM Sans', sans-serif;
        color: {PALETTE['text2']};
        font-size: 14px;
        line-height: 1.4;
    }}

    section[data-testid="stSidebar"] > div {{
        background:
            linear-gradient(180deg, rgba(10,12,16,0.98) 0%, rgba(7,9,13,1) 58%),
            radial-gradient(circle at 12% 4%, rgba(0,212,255,0.08), transparent 28%);
        border-right: 1px solid {PALETTE['border']};
        padding: 1.25rem 1rem 1.5rem 1rem;
    }}
    section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {{
        gap: 0.95rem;
    }}
    section[data-testid="stSidebar"] label {{
        font-family: 'DM Sans', sans-serif !important;
        color: {PALETTE['text']} !important;
        font-size: 13px !important;
        font-weight: 700 !important;
        letter-spacing: 0 !important;
    }}
    section[data-testid="stSidebar"] label p {{
        color: {PALETTE['text']} !important;
        font-size: 13px !important;
        font-weight: 700 !important;
        line-height: 1.2 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stSelectbox"],
    section[data-testid="stSidebar"] [data-testid="stSlider"],
    section[data-testid="stSidebar"] [data-testid="stCheckbox"] {{
        padding: 2px 0 8px 0;
    }}
    section[data-testid="stSidebar"] [data-baseweb="select"] > div {{
        min-height: 42px !important;
        background: linear-gradient(180deg, {PALETTE['surface_hi']}, {PALETTE['surface']}) !important;
        border: 1px solid rgba(255,255,255,0.06) !important;
        border-radius: 10px !important;
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.04), 0 8px 20px rgba(0,0,0,0.18);
    }}
    section[data-testid="stSidebar"] [data-baseweb="select"] span {{
        color: {PALETTE['text']} !important;
        font-weight: 600;
    }}
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3 {{
        position: relative;
        margin-top: 8px;
        margin-bottom: 8px;
        padding: 16px 0 0 14px;
        border-top: 1px solid {PALETTE['border']};
        color: {PALETTE['text']} !important;
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 15px !important;
        font-weight: 600 !important;
        letter-spacing: 0 !important;
    }}
    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] h3::before {{
        content: "";
        position: absolute;
        left: 0;
        top: 18px;
        width: 4px;
        height: 16px;
        border-radius: 2px;
        background: {PALETTE['accent']};
    }}
    section[data-testid="stSidebar"] [data-testid="stSlider"] {{
        padding-top: 4px;
    }}
    section[data-testid="stSidebar"] [data-testid="stSlider"] [role="slider"] {{
        background-color: {PALETTE['accent']} !important;
        border: 2px solid {PALETTE['bg']} !important;
        box-shadow: 0 0 0 1px rgba(0,212,255,0.45), 0 0 14px rgba(0,212,255,0.20);
    }}
    section[data-testid="stSidebar"] [data-testid="stCheckbox"] label {{
        align-items: center !important;
        gap: 8px;
    }}
    section[data-testid="stSidebar"] [data-testid="stCheckbox"] label > span:first-child {{
        border-radius: 6px !important;
    }}

    .barcode-sidebar-title {{
        display: flex;
        align-items: center;
        gap: 8px;
        font-family: 'IBM Plex Mono', monospace;
        color: {PALETTE['accent']};
        font-size: 12px;
        letter-spacing: 0.14em;
        text-transform: uppercase;
        border-bottom: 1px solid {PALETTE['border']};
        padding: 2px 0 10px 0;
        margin-bottom: 10px;
    }}
    .barcode-sidebar-title::before {{
        content: "";
        width: 16px;
        height: 2px;
        background: {PALETTE['accent']};
        box-shadow: 10px 0 0 {PALETTE['accent2']};
    }}
    .barcode-source-strip {{
        display: flex;
        align-items: center;
        gap: 11px;
        margin: 12px 0 10px 0;
        padding: 2px 0 10px 0;
        border-bottom: 1px solid {PALETTE['border']};
    }}
    .barcode-source-mark {{
        position: relative;
        width: 34px;
        height: 34px;
        border-radius: 50%;
        background: radial-gradient(circle at 50% 50%, rgba(0,212,255,0.22), rgba(0,212,255,0.02) 68%);
        border: 1px solid rgba(0,212,255,0.28);
        flex: 0 0 auto;
    }}
    .barcode-source-mark::before,
    .barcode-source-mark::after {{
        content: "";
        position: absolute;
        border-radius: 50%;
    }}
    .barcode-source-mark::before {{
        inset: 9px;
        background: var(--source-color);
        box-shadow: 0 0 18px var(--source-color);
    }}
    .barcode-source-mark::after {{
        inset: 5px;
        border: 1px solid var(--source-color);
        opacity: 0.34;
    }}
    .barcode-source-copy {{
        min-width: 0;
        line-height: 1.2;
    }}
    .barcode-source-label {{
        display: block;
        font-family: 'DM Sans', sans-serif;
        color: {PALETTE['text']};
        font-size: 13px;
        font-weight: 700;
    }}
    .barcode-source-meta {{
        display: block;
        margin-top: 3px;
        font-family: 'JetBrains Mono', monospace;
        color: {PALETTE['text2']};
        font-size: 10px;
        letter-spacing: 0.04em;
        text-transform: uppercase;
    }}

    [data-testid="stMetric"] {{
        position: relative;
        overflow: hidden;
        background: {GRADIENTS['panel']};
        border: 1px solid {PALETTE['border']};
        border-radius: 14px;
        padding: 14px 18px;
        backdrop-filter: blur(8px);
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.05),
            0 14px 30px -18px rgba(0,0,0,0.8);
    }}
    /* A thin accent rail along the top edge of each metric tile. */
    [data-testid="stMetric"]::before {{
        content: "";
        position: absolute;
        left: 0; top: 0; right: 0;
        height: 2px;
        background: {GRADIENTS['accent']};
        opacity: 0.65;
    }}
    [data-testid="stMetric"]:hover {{
        transform: translateY(-2px);
        border-color: rgba(45,212,255,0.35);
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.07),
            0 18px 38px -18px rgba(0,0,0,0.85),
            0 0 24px -8px rgba(45,212,255,0.30);
    }}
    [data-testid="stMetricLabel"] {{
        font-family: 'IBM Plex Mono', monospace !important;
        font-size: 11px !important;
        color: {PALETTE['text2']} !important;
        text-transform: uppercase;
        letter-spacing: 0.08em;
    }}
    [data-testid="stMetricValue"] {{
        font-family: 'JetBrains Mono', monospace !important;
        color: {PALETTE['text']} !important;
        font-size: 28px !important;
        font-weight: 500;
    }}

    .stTabs [data-baseweb="tab-list"],
    .stTabs [role="tablist"] {{
        display: inline-flex;
        align-items: center;
        gap: 10px !important;
        width: auto;
        max-width: 100%;
        padding: 6px !important;
        margin: 4px 0 0 0;
        overflow-x: auto;
        background: {GRADIENTS['panel']};
        border: 1px solid {PALETTE['border']};
        border-radius: 14px;
        backdrop-filter: blur(8px);
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.04),
            0 12px 30px -18px rgba(0,0,0,0.8);
    }}
    .stTabs [data-baseweb="tab"],
    .stTabs [role="tab"] {{
        height: 38px;
        min-height: 38px;
        padding: 0 16px !important;
        margin: 0 !important;
        border: 1px solid transparent !important;
        border-radius: 7px;
        background-color: transparent !important;
        color: {PALETTE['text2']} !important;
        font-family: 'DM Sans', sans-serif !important;
        font-size: 13px !important;
        line-height: 1;
        white-space: nowrap;
    }}
    .stTabs [data-baseweb="tab"]:not(:first-child),
    .stTabs [role="tab"]:not(:first-child) {{
        margin-left: 6px !important;
    }}
    .stTabs [data-baseweb="tab"] p,
    .stTabs [role="tab"] p {{
        color: inherit;
        font-family: inherit;
        font-size: inherit;
        line-height: 1;
        margin: 0;
    }}
    .stTabs [data-baseweb="tab"]:hover,
    .stTabs [role="tab"]:hover {{
        color: {PALETTE['text']} !important;
        background-color: {PALETTE['surface_hi']} !important;
    }}
    .stTabs [aria-selected="true"] {{
        color: #04121C !important;
        background: {GRADIENTS['accent']} !important;
        border-color: rgba(255,255,255,0.22) !important;
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.35),
            0 8px 22px -8px rgba(45,212,255,0.55),
            0 0 22px -4px rgba(139,92,246,0.4);
    }}
    .stTabs [aria-selected="true"] p {{
        color: {PALETTE['bg']} !important;
        font-weight: 700;
    }}
    .stTabs [data-baseweb="tab-highlight"],
    .stTabs [data-baseweb="tab-border"] {{
        display: none !important;
    }}

    @media (max-width: 760px) {{
        .barcode-app-header {{
            align-items: flex-start;
            flex-direction: column;
            gap: 12px;
        }}
        .barcode-brand-mark {{
            font-size: 24px;
        }}
        .barcode-header-badges {{
            justify-content: flex-start;
        }}
        .stTabs [data-baseweb="tab-list"],
        .stTabs [role="tablist"] {{
            display: flex;
            width: 100%;
        }}
    }}

    /* Dimensional buttons: a raised dark slab with an inner top highlight,
       a soft drop shadow underneath, and a hover lift + accent glow. */
    .stButton > button,
    .stDownloadButton > button,
    .stFormSubmitButton > button {{
        position: relative;
        background: {GRADIENTS['raise']};
        color: {PALETTE['text']};
        border: 1px solid rgba(255,255,255,0.08);
        border-radius: 12px;
        padding: 0.5rem 1.15rem;
        font-family: 'IBM Plex Mono', monospace;
        font-weight: 500;
        letter-spacing: 0.01em;
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.08),
            inset 0 -1px 0 rgba(0,0,0,0.35),
            0 10px 22px -10px rgba(0,0,0,0.65);
    }}
    .stButton > button:hover,
    .stDownloadButton > button:hover,
    .stFormSubmitButton > button:hover {{
        transform: translateY(-2px);
        border-color: rgba(45,212,255,0.55);
        color: #FFFFFF;
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.12),
            0 14px 30px -10px rgba(0,0,0,0.7),
            0 0 0 1px rgba(45,212,255,0.18),
            0 0 26px -4px rgba(45,212,255,0.45);
    }}
    .stButton > button:active,
    .stDownloadButton > button:active,
    .stFormSubmitButton > button:active {{
        transform: translateY(0);
        box-shadow:
            inset 0 2px 5px rgba(0,0,0,0.5),
            inset 0 1px 0 rgba(255,255,255,0.04);
    }}
    .stButton > button:focus-visible,
    .stDownloadButton > button:focus-visible,
    .stFormSubmitButton > button:focus-visible {{
        outline: none;
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.10),
            0 0 0 2px rgba(45,212,255,0.55);
    }}

    /* Primary action: the same depth but lit with the accent gradient. */
    .stButton > button[kind="primary"],
    .stFormSubmitButton > button[kind="primary"] {{
        background: {GRADIENTS['accent']};
        color: #04121C;
        font-weight: 600;
        border: 1px solid rgba(255,255,255,0.22);
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.35),
            inset 0 -2px 6px rgba(0,0,0,0.25),
            0 12px 26px -10px rgba(45,212,255,0.55);
    }}
    .stButton > button[kind="primary"]:hover,
    .stFormSubmitButton > button[kind="primary"]:hover {{
        transform: translateY(-2px);
        color: #04121C;
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.45),
            0 16px 34px -10px rgba(45,212,255,0.7),
            0 0 30px -2px rgba(139,92,246,0.5);
    }}

    [data-testid="stDataFrame"] {{
        background: {GRADIENTS['panel']};
        border: 1px solid {PALETTE['border']};
        border-radius: 14px;
        overflow: hidden;
        box-shadow:
            inset 0 1px 0 rgba(255,255,255,0.04),
            0 14px 30px -18px rgba(0,0,0,0.8);
    }}

    .stAlert {{
        background: {GRADIENTS['panel']};
        border: 1px solid {PALETTE['border']};
        border-left: 3px solid {PALETTE['warning']};
        border-radius: 12px;
        backdrop-filter: blur(8px);
        box-shadow: 0 12px 28px -18px rgba(0,0,0,0.8);
    }}

    #MainMenu {{visibility: hidden;}}
    footer {{visibility: hidden;}}
    header[data-testid="stHeader"] {{
        visibility: visible !important;
        background: transparent !important;
        height: 2.75rem;
    }}
    header[data-testid="stHeader"]::before {{
        content: none !important;
    }}
    header[data-testid="stHeader"] button {{
        color: {PALETTE['text']} !important;
        background-color: rgba(17,19,24,0.88) !important;
        border: 1px solid {PALETTE['border']} !important;
        border-radius: 8px !important;
    }}
    header[data-testid="stHeader"] button:hover {{
        color: {PALETTE['accent']} !important;
        border-color: rgba(0,212,255,0.45) !important;
    }}

    .barcode-status-ok {{
        background: linear-gradient(95deg, rgba(31,224,138,0.16), rgba(0,18,11,0.4));
        border: 1px solid rgba(31,224,138,0.28);
        border-left: 4px solid {PALETTE['success']};
        padding: 15px 20px;
        border-radius: 12px;
        font-family: 'IBM Plex Mono', monospace;
        color: {PALETTE['success']};
        letter-spacing: 0.05em;
        backdrop-filter: blur(8px);
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.05),
                    0 14px 30px -20px rgba(0,0,0,0.8),
                    0 0 28px -10px rgba(31,224,138,0.35);
    }}
    .barcode-status-alert {{
        background: linear-gradient(95deg, rgba(255,69,107,0.16), rgba(26,0,8,0.45));
        border: 1px solid rgba(255,69,107,0.30);
        border-left: 4px solid {PALETTE['danger']};
        padding: 15px 20px;
        border-radius: 12px;
        font-family: 'IBM Plex Mono', monospace;
        color: {PALETTE['danger']};
        letter-spacing: 0.05em;
        backdrop-filter: blur(8px);
        box-shadow: inset 0 1px 0 rgba(255,255,255,0.05),
                    0 14px 30px -20px rgba(0,0,0,0.8),
                    0 0 30px -8px rgba(255,69,107,0.45);
        animation: barcode-alert-pulse 2.2s var(--ease) infinite;
    }}
    @keyframes barcode-alert-pulse {{
        0%, 100% {{ box-shadow: inset 0 1px 0 rgba(255,255,255,0.05),
                                 0 14px 30px -20px rgba(0,0,0,0.8),
                                 0 0 24px -10px rgba(255,69,107,0.35); }}
        50%      {{ box-shadow: inset 0 1px 0 rgba(255,255,255,0.05),
                                 0 14px 30px -20px rgba(0,0,0,0.8),
                                 0 0 40px -6px rgba(255,69,107,0.6); }}
    }}
    .barcode-status-dot {{
        display: inline-block;
        width: 10px;
        height: 10px;
        border-radius: 50%;
        margin-right: 10px;
        vertical-align: middle;
        box-shadow: 0 0 12px currentColor;
    }}
    </style>
    """
    st.markdown(css, unsafe_allow_html=True)


def metric_card(label: str, value: str, delta: str = "", delta_color: str = PALETTE["text2"]) -> str:
    """Render a custom metric tile as HTML (for use inside columns)."""
    return f"""
    <div style='position:relative;overflow:hidden;background:{GRADIENTS['panel']};
                border:1px solid {PALETTE['border']};border-radius:14px;padding:15px 18px;
                box-shadow:inset 0 1px 0 rgba(255,255,255,0.05),0 14px 30px -18px rgba(0,0,0,0.8);'>
      <div style='position:absolute;left:0;top:0;right:0;height:2px;
                  background:{GRADIENTS['accent']};opacity:0.65;'></div>
      <div style='font-family:"IBM Plex Mono",monospace;color:{PALETTE['text2']};
                  font-size:11px;text-transform:uppercase;letter-spacing:0.08em;'>{label}</div>
      <div style='font-family:"JetBrains Mono",monospace;color:{PALETTE['text']};
                  font-size:28px;font-weight:500;margin-top:4px;'>{value}</div>
      <div style='font-family:"JetBrains Mono",monospace;color:{delta_color};
                  font-size:12px;margin-top:2px;'>{delta}</div>
    </div>
    """


def apply_plotly_template(fig) -> None:
    fig.update_layout(**PLOTLY_TEMPLATE["layout"])
