"""Generate visualizations for Experiment 2 results."""

import sqlite3
import sys
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

# Paths follow the model suite (--suite v2 -> outputs/v2/); see config.py
if __package__:
    from .config import DB_PATH, OUTPUT_DIR as _SUITE_OUTPUT_DIR, MODELS
else:  # run as a script
    sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
    from experiments.exp2.code.config import DB_PATH, OUTPUT_DIR as _SUITE_OUTPUT_DIR, MODELS
OUTPUT_DIR = _SUITE_OUTPUT_DIR / "images"

# Model display names and colors
MODEL_NAMES = {mid: cfg["name"] for mid, cfg in MODELS.items()}

MODEL_TIERS = {
    "L-03": 2,
    "L-05": 2,
    "L-06": 3,
    "L-08": 3,
}

# Colors: Tier 2 = blue tones, Tier 3 = orange/red tones
MODEL_COLORS = {
    "L-03": "#2E86AB",  # Blue
    "L-05": "#1B4965",  # Dark blue
    "L-06": "#E07A5F",  # Coral
    "L-08": "#BC4749",  # Red
}


def get_combined_metrics():
    """Get combined metrics across both schemas for each model."""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row

    query = """
    SELECT
        r.model_id,
        SUM(m.total) as total,
        SUM(m.syntax_valid) as syntax_valid,
        SUM(m.functions_valid) as functions_valid,
        SUM(m.total_cost_usd) as total_cost,
        SUM(m.total_time_seconds) as total_time,
        AVG(m.avg_time_seconds) as avg_time
    FROM runs r
    JOIN metrics m ON r.run_id = m.run_id
    GROUP BY r.model_id
    ORDER BY r.model_id
    """

    results = []
    for row in conn.execute(query):
        full_pass = row["functions_valid"]  # functions_valid is the stricter metric
        full_pass_rate = full_pass / row["total"] * 100
        results.append({
            "model_id": row["model_id"],
            "model_name": MODEL_NAMES[row["model_id"]],
            "tier": MODEL_TIERS[row["model_id"]],
            "full_pass_rate": full_pass_rate,
            "total_cost": row["total_cost"],
            # Time per transform over all transforms (total time / total), as in the report tables
            "avg_time": row["total_time"] / row["total"],
            "total_time": row["total_time"],
        })

    conn.close()
    return results


def _y_limits(metrics):
    """Y range that keeps 100% points and their labels inside the frame."""
    low = min(m["full_pass_rate"] for m in metrics)
    return (min(low - 3, 90), 102.5)


def _place_labels(ax, metrics, xkey, fmt):
    """Label each point; points that share a pass rate alternate above and below."""
    groups = {}
    for m in sorted(metrics, key=lambda m: m[xkey]):
        groups.setdefault(round(m["full_pass_rate"], 1), []).append(m)
    for rate, ms in groups.items():
        for k, m in enumerate(ms):
            above = (k % 2 == 0) if rate < 100 else (k % 2 == 1)
            if rate >= 100:
                # at the ceiling, alternate below the point at two depths
                dy = -26 if k % 2 == 0 else -46
            else:
                dy = -34 if k % 2 == 0 else -54  # below the point, clear of the 95% line
            ax.annotate(fmt(m), (m[xkey], m["full_pass_rate"]), xytext=(0, dy), textcoords="offset points",
                        ha="center", fontsize=9, fontweight="bold")


def plot_cost_vs_accuracy(metrics, output_path):
    """Create scatter plot of cost vs accuracy."""
    fig, ax = plt.subplots(figsize=(10, 7))

    for m in metrics:
        ax.scatter(m["total_cost"], m["full_pass_rate"], s=300, c=MODEL_COLORS[m["model_id"]],
                   edgecolors="white", linewidths=2, zorder=5,
                   label=f"{m['model_name']} (Tier {m['tier']})")
    _place_labels(ax, metrics, "total_cost", lambda m: m["model_name"])

    ax.axhline(y=95, color="gray", linestyle="--", alpha=0.4, linewidth=1)
    ax.text(ax.get_xlim()[0], 95.2, " 95% pass rate", fontsize=8, color="gray", va="bottom")

    ax.set_xlabel("Total Cost for 56 Transforms (USD)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Full Pass Rate (%)", fontsize=12, fontweight="bold")
    ax.set_title("Experiment 2: Cost vs Accuracy\n(56 transforms: 12 PDP + 44 CDTL)",
                 fontsize=14, fontweight="bold", pad=15)

    costs = [m["total_cost"] for m in metrics]
    ax.set_xlim(0, max(costs) * 1.25)
    ax.set_ylim(*_y_limits(metrics))
    ax.set_yticks([t for t in ax.get_yticks() if t <= 100])
    ax.grid(True, alpha=0.3)
    ax.legend(loc="lower left", framealpha=0.9)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"Saved: {output_path}")


def plot_speed_vs_accuracy(metrics, output_path):
    """Create scatter plot of speed vs accuracy with cost as bubble size."""
    fig, ax = plt.subplots(figsize=(10, 7))

    costs = [m["total_cost"] for m in metrics]
    min_cost, max_cost = min(costs), max(costs)
    for m in metrics:
        size = 200 + (m["total_cost"] - min_cost) / ((max_cost - min_cost) or 1) * 600
        ax.scatter(m["avg_time"], m["full_pass_rate"], s=size, c=MODEL_COLORS[m["model_id"]],
                   edgecolors="white", linewidths=2, alpha=0.85, zorder=5)
    _place_labels(ax, metrics, "avg_time",
                  lambda m: f"{m['model_name']}\n${m['total_cost']:.3f}")

    ax.axhline(y=95, color="green", linestyle="--", alpha=0.4, linewidth=1.5)

    ax.set_xlabel("Average Time per Transform (seconds)", fontsize=12, fontweight="bold")
    ax.set_ylabel("Full Pass Rate (%)", fontsize=12, fontweight="bold")
    ax.set_title("Experiment 2: Speed vs Accuracy\n(Bubble size = total cost)",
                 fontsize=14, fontweight="bold", pad=15)

    times = [m["avg_time"] for m in metrics]
    span = max(times) - min(times)
    ax.set_xlim(max(0, min(times) - span * 0.35 - 0.5), max(times) + span * 0.35 + 0.5)
    ax.set_ylim(*_y_limits(metrics))
    ax.set_yticks([t for t in ax.get_yticks() if t <= 100])
    ax.text(ax.get_xlim()[0], 95.2, " 95% pass rate", fontsize=8, color="green", alpha=0.7, va="bottom")
    ax.grid(True, alpha=0.3)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"Saved: {output_path}")


def plot_combined_comparison(metrics, output_path):
    """Create a combined bar chart comparing all metrics."""
    fig, axes = plt.subplots(1, 3, figsize=(14, 5))

    models = [m["model_name"] for m in metrics]
    x = np.arange(len(models))
    width = 0.6
    colors = [MODEL_COLORS[m["model_id"]] for m in metrics]

    # Plot 1: Full Pass Rate
    ax1 = axes[0]
    rates = [m["full_pass_rate"] for m in metrics]
    bars1 = ax1.bar(x, rates, width, color=colors, edgecolor="white", linewidth=2)
    ax1.set_ylabel("Full Pass Rate (%)", fontweight="bold")
    ax1.set_title("Accuracy", fontweight="bold", fontsize=12)
    ax1.set_xticks(x)
    ax1.set_xticklabels([m.replace(" ", "\n") for m in models], fontsize=9)
    ax1.set_ylim(85, 100)
    ax1.axhline(y=90, color="green", linestyle="--", alpha=0.5, label="90% threshold")
    for bar, rate in zip(bars1, rates):
        ax1.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.5,
                f"{rate:.1f}%", ha="center", fontsize=10, fontweight="bold")

    # Plot 2: Cost
    ax2 = axes[1]
    costs = [m["total_cost"] for m in metrics]
    bars2 = ax2.bar(x, costs, width, color=colors, edgecolor="white", linewidth=2)
    ax2.set_ylabel("Total Cost (USD)", fontweight="bold")
    ax2.set_title("Cost (lower is better)", fontweight="bold", fontsize=12)
    ax2.set_xticks(x)
    ax2.set_xticklabels([m.replace(" ", "\n") for m in models], fontsize=9)
    for bar, cost in zip(bars2, costs):
        ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.01,
                f"${cost:.3f}", ha="center", fontsize=10, fontweight="bold")

    # Plot 3: Speed
    ax3 = axes[2]
    times = [m["avg_time"] for m in metrics]
    bars3 = ax3.bar(x, times, width, color=colors, edgecolor="white", linewidth=2)
    ax3.set_ylabel("Avg Time (seconds)", fontweight="bold")
    ax3.set_title("Speed (lower is better)", fontweight="bold", fontsize=12)
    ax3.set_xticks(x)
    ax3.set_xticklabels([m.replace(" ", "\n") for m in models], fontsize=9)
    for bar, t in zip(bars3, times):
        ax3.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.3,
                f"{t:.1f}s", ha="center", fontsize=10, fontweight="bold")

    # Add tier indicators
    for ax in axes:
        ax.grid(axis="y", alpha=0.3)

    fig.suptitle("Experiment 2: Model Comparison (56 transforms)",
                 fontsize=14, fontweight="bold", y=1.02)

    plt.tight_layout()
    plt.savefig(output_path, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close()
    print(f"Saved: {output_path}")


def main():
    """Generate all visualizations."""
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    metrics = get_combined_metrics()

    print("\nExp2 Combined Metrics:")
    print("-" * 60)
    for m in metrics:
        print(f"{m['model_name']:20} | Pass: {m['full_pass_rate']:.1f}% | "
              f"Cost: ${m['total_cost']:.3f} | Time: {m['avg_time']:.1f}s")
    print("-" * 60)

    plot_cost_vs_accuracy(metrics, OUTPUT_DIR / "cost_vs_accuracy.png")
    plot_speed_vs_accuracy(metrics, OUTPUT_DIR / "speed_vs_accuracy.png")
    plot_combined_comparison(metrics, OUTPUT_DIR / "model_comparison.png")

    print(f"\nAll visualizations saved to: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
