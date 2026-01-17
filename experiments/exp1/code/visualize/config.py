"""
Visualization configuration: colors, styles, constants.
"""

import matplotlib.pyplot as plt

# Color scheme
COLORS = {
    "pdp": "#2563eb",      # Blue
    "cdtl": "#ea580c",     # Orange
    "methods": {
        "E-01": "#6366f1",  # Indigo
        "E-02": "#8b5cf6",  # Violet
        "E-03": "#a855f7",  # Purple
        "E-04": "#d946ef",  # Fuchsia
        "L-01": "#14b8a6",  # Teal
        "L-02": "#22c55e",  # Green
        "L-03": "#84cc16",  # Lime
        "L-04": "#eab308",  # Yellow
        "L-05": "#f97316",  # Orange
        "L-06": "#ef4444",  # Red
        "L-07": "#ec4899",  # Pink
        "L-08": "#f43f5e",  # Rose
        "L-09": "#64748b",  # Slate
    },
    "tiers": {
        1: "#8b5cf6",  # Violet
        2: "#22c55e",  # Green
        3: "#ef4444",  # Red
    }
}

# Initialize matplotlib style
def init_style():
    """Initialize matplotlib style settings."""
    plt.style.use('seaborn-v0_8-whitegrid')
    plt.rcParams.update({
        'font.family': 'sans-serif',
        'font.size': 10,
        'axes.titlesize': 12,
        'axes.labelsize': 10,
        'xtick.labelsize': 9,
        'ytick.labelsize': 9,
        'legend.fontsize': 9,
        'figure.titlesize': 14,
    })
