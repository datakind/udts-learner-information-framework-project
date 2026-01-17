"""
Chart generation functions for experiment visualization.
"""

import base64
from io import BytesIO

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np
from matplotlib.colors import LinearSegmentedColormap

from ..config import EMBEDDING_MODELS, LLM_MODELS, get_baseline_accuracies
from .config import COLORS


def fig_to_base64(fig: plt.Figure) -> str:
    """Convert matplotlib figure to base64 string."""
    buf = BytesIO()
    fig.savefig(buf, format='png', dpi=150, bbox_inches='tight',
                facecolor='white', edgecolor='none')
    buf.seek(0)
    img_base64 = base64.b64encode(buf.read()).decode('utf-8')
    plt.close(fig)
    return img_base64


def get_model_name(model_id: str) -> str:
    """Get model display name from ID."""
    if model_id in EMBEDDING_MODELS:
        return EMBEDDING_MODELS[model_id].name
    if model_id in LLM_MODELS:
        return LLM_MODELS[model_id].name
    return model_id


def chart_pr_curves(runs: list[dict], schema: str | None = None) -> str:
    """Precision-Recall curves for embedding methods (side-by-side by schema)."""
    filtered = [r for r in runs if r['data'].get('threshold_results')]
    if schema:
        filtered = [r for r in filtered if r['data']['source_schema'] == schema]

    # Check which schemas have data
    schemas_present = list(set(r['data']['source_schema'] for r in filtered))

    # If only one schema or schema filter applied, use single plot
    if len(schemas_present) <= 1:
        fig, ax = plt.subplots(figsize=(8, 6))
        axes = {'pdp': ax, 'cdtl': ax}
        schema_to_plot = schemas_present[0] if schemas_present else 'pdp'
    else:
        # Side-by-side plots
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        axes = {'pdp': ax1, 'cdtl': ax2}

    for run in filtered:
        model_id = run['data']['model_id']
        schema_name = run['data']['source_schema']
        thresholds = run['data']['threshold_results']

        precisions = []
        recalls = []
        for t in sorted(thresholds.keys(), key=float):
            precisions.append(thresholds[t]['precision'])
            recalls.append(thresholds[t]['recall'])

        color = COLORS['methods'].get(model_id, '#666666')
        ax = axes[schema_name]
        ax.plot(recalls, precisions, marker='o', color=color,
                linestyle='-', label=model_id, markersize=5)

    for schema_name, ax in axes.items():
        ax.set_xlabel('Recall')
        ax.set_ylabel('Precision')
        ax.set_xlim(0, 1)
        ax.set_ylim(0, 1)
        ax.set_title(f'Precision-Recall ({schema_name.upper()})')
        ax.legend(loc='upper right', fontsize=8)
        ax.grid(True, alpha=0.3)

    fig.tight_layout()
    return fig_to_base64(fig)


def chart_f05_vs_threshold(runs: list[dict], schema: str | None = None) -> str:
    """F0.5 score vs threshold (side-by-side by schema)."""
    filtered = [r for r in runs if r['data'].get('threshold_results')]
    if schema:
        filtered = [r for r in filtered if r['data']['source_schema'] == schema]

    schemas_present = list(set(r['data']['source_schema'] for r in filtered))

    if len(schemas_present) <= 1:
        fig, ax = plt.subplots(figsize=(8, 5))
        axes = {'pdp': ax, 'cdtl': ax}
    else:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        axes = {'pdp': ax1, 'cdtl': ax2}

    for run in filtered:
        model_id = run['data']['model_id']
        schema_name = run['data']['source_schema']
        thresholds = run['data']['threshold_results']

        x_vals = []
        y_vals = []
        for t in sorted(thresholds.keys(), key=float):
            x_vals.append(float(t))
            y_vals.append(thresholds[t]['f05'])

        color = COLORS['methods'].get(model_id, '#666666')
        ax = axes[schema_name]
        ax.plot(x_vals, y_vals, marker='s', color=color,
                linestyle='-', label=model_id, markersize=6)

    for schema_name, ax in axes.items():
        ax.axhline(y=0.5, color='gray', linestyle=':', alpha=0.7, label='Target (0.5)')
        ax.set_xlabel('Threshold')
        ax.set_ylabel('F0.5 Score')
        ax.set_xlim(0.45, 1.0)
        ax.set_ylim(0, 1)
        ax.set_title(f'F0.5 vs Threshold ({schema_name.upper()})')
        ax.legend(loc='best', fontsize=8)
        ax.grid(True, alpha=0.3)

    fig.tight_layout()
    return fig_to_base64(fig)


def chart_accuracy_vs_threshold(runs: list[dict], schema: str | None = None) -> str:
    """Accuracy vs threshold (side-by-side by schema)."""
    filtered = [r for r in runs if r['data'].get('threshold_results')]
    if schema:
        filtered = [r for r in filtered if r['data']['source_schema'] == schema]

    schemas_present = list(set(r['data']['source_schema'] for r in filtered))

    if len(schemas_present) <= 1:
        fig, ax = plt.subplots(figsize=(8, 5))
        axes = {'pdp': ax, 'cdtl': ax}
    else:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        axes = {'pdp': ax1, 'cdtl': ax2}

    for run in filtered:
        model_id = run['data']['model_id']
        schema_name = run['data']['source_schema']
        thresholds = run['data']['threshold_results']

        x_vals = []
        y_vals = []
        for t in sorted(thresholds.keys(), key=float):
            cm = thresholds[t]['confusion']
            total = cm['tp'] + cm['tn'] + cm['fp'] + cm['fn']
            accuracy = (cm['tp'] + cm['tn']) / total if total > 0 else 0
            x_vals.append(float(t))
            y_vals.append(accuracy)

        color = COLORS['methods'].get(model_id, '#666666')
        ax = axes[schema_name]
        ax.plot(x_vals, y_vals, marker='s', color=color,
                linestyle='-', label=model_id, markersize=6)

    # Baselines differ by schema - computed dynamically from gold data
    baselines = get_baseline_accuracies()
    for schema_name, ax in axes.items():
        baseline = baselines.get(schema_name, 0.5)
        ax.axhline(y=baseline, color='gray', linestyle=':', alpha=0.7,
                   label=f'Baseline ({baseline:.0%})')
        ax.set_xlabel('Threshold')
        ax.set_ylabel('Accuracy')
        ax.set_xlim(0.45, 1.0)
        ax.set_ylim(0, 1)
        ax.set_title(f'Accuracy vs Threshold ({schema_name.upper()})')
        ax.legend(loc='best', fontsize=8)
        ax.grid(True, alpha=0.3)

    fig.tight_layout()
    return fig_to_base64(fig)


def chart_best_f05_bars(runs: list[dict]) -> str:
    """Best F0.5 per method (grouped by schema)."""
    fig, ax = plt.subplots(figsize=(10, 5))

    best_scores = {}

    for run in runs:
        if not run['data'].get('threshold_results'):
            continue
        model_id = run['data']['model_id']
        schema = run['data']['source_schema']

        if model_id not in best_scores:
            best_scores[model_id] = {}

        best_f05 = 0
        best_t = None
        for t, metrics in run['data']['threshold_results'].items():
            if metrics['f05'] > best_f05:
                best_f05 = metrics['f05']
                best_t = t

        best_scores[model_id][schema] = (best_f05, best_t)

    model_ids = sorted(best_scores.keys())
    x = np.arange(len(model_ids))
    width = 0.35

    pdp_scores = [best_scores[m].get('pdp', (0, None))[0] for m in model_ids]
    cdtl_scores = [best_scores[m].get('cdtl', (0, None))[0] for m in model_ids]

    ax.bar(x - width/2, pdp_scores, width, label='PDP', color=COLORS['pdp'])
    ax.bar(x + width/2, cdtl_scores, width, label='CDTL', color=COLORS['cdtl'])

    for i, m in enumerate(model_ids):
        if 'pdp' in best_scores[m]:
            t = best_scores[m]['pdp'][1]
            ax.annotate(f't={t}', (x[i] - width/2, pdp_scores[i] + 0.02),
                       ha='center', va='bottom', fontsize=7, rotation=45)
        if 'cdtl' in best_scores[m]:
            t = best_scores[m]['cdtl'][1]
            ax.annotate(f't={t}', (x[i] + width/2, cdtl_scores[i] + 0.02),
                       ha='center', va='bottom', fontsize=7, rotation=45)

    ax.set_ylabel('Best F0.5')
    ax.set_xlabel('Method')
    ax.set_title('Best F0.5 by Method and Schema')
    ax.set_xticks(x)
    model_names = [get_model_name(m) for m in model_ids]
    ax.set_xticklabels(model_names, rotation=30, ha='right')
    ax.legend()
    ax.set_ylim(0, 1)
    ax.grid(True, alpha=0.3, axis='y')

    fig.tight_layout()
    return fig_to_base64(fig)


def chart_metrics_heatmap(runs: list[dict], schema: str) -> str:
    """Metrics heatmap at optimal threshold, including class-imbalance metrics."""
    import math
    data = {}
    metrics = ['precision', 'recall', 'f05', 'mcc', 'bal_acc', 'specificity']

    for run in runs:
        if not run['data'].get('threshold_results'):
            continue
        if run['data']['source_schema'] != schema:
            continue

        model_id = run['data']['model_id']

        best_f05 = 0
        best_metrics = None
        for t, m in run['data']['threshold_results'].items():
            if m['f05'] > best_f05:
                best_f05 = m['f05']
                best_metrics = m

        if best_metrics:
            cm = best_metrics['confusion']
            tp, tn, fp, fn = cm['tp'], cm['tn'], cm['fp'], cm['fn']
            total = tp + tn + fp + fn

            # Calculate metrics (use stored if available, else compute)
            mcc = best_metrics.get('mcc')
            if mcc is None:
                num = (tp * tn) - (fp * fn)
                denom_sq = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
                mcc = num / math.sqrt(denom_sq) if denom_sq > 0 else 0

            specificity = best_metrics.get('specificity')
            if specificity is None:
                specificity = tn / (tn + fp) if (tn + fp) > 0 else 0

            bal_acc = best_metrics.get('balanced_accuracy')
            if bal_acc is None:
                recall = best_metrics['recall']
                bal_acc = (recall + specificity) / 2

            data[model_id] = {
                'precision': best_metrics['precision'],
                'recall': best_metrics['recall'],
                'f05': best_metrics['f05'],
                'mcc': mcc,
                'bal_acc': bal_acc,
                'specificity': specificity,
            }

    if not data:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.text(0.5, 0.5, f'No data for {schema.upper()}', ha='center', va='center')
        ax.axis('off')
        return fig_to_base64(fig)

    model_ids = sorted(data.keys())
    model_names = [get_model_name(m) for m in model_ids]

    matrix = np.zeros((len(model_ids), len(metrics)))
    for i, m in enumerate(model_ids):
        for j, metric in enumerate(metrics):
            matrix[i, j] = data[m].get(metric, 0)

    fig, ax = plt.subplots(figsize=(11, max(4, len(model_ids) * 0.7)))

    # MCC ranges -1 to 1, others 0 to 1. Normalize MCC for colormap.
    display_matrix = matrix.copy()
    display_matrix[:, 3] = (matrix[:, 3] + 1) / 2  # MCC: [-1,1] -> [0,1]

    cmap = LinearSegmentedColormap.from_list('rg', ['#ef4444', '#fef3c7', '#22c55e'])
    im = ax.imshow(display_matrix, cmap=cmap, aspect='auto', vmin=0, vmax=1)

    for i in range(len(model_ids)):
        for j in range(len(metrics)):
            val = matrix[i, j]  # Show actual value
            disp_val = display_matrix[i, j]
            color = 'white' if (disp_val < 0.3 or disp_val > 0.7) else 'black'
            ax.text(j, i, f'{val:.2f}', ha='center', va='center',
                   color=color, fontsize=9)

    ax.set_xticks(range(len(metrics)))
    ax.set_xticklabels(['Precision', 'Recall', 'F0.5', 'MCC', 'Bal.Acc', 'Specificity'])
    ax.set_yticks(range(len(model_ids)))
    ax.set_yticklabels(model_names)
    ax.set_title(f'Metrics at Optimal Threshold ({schema.upper()})')

    fig.colorbar(im, ax=ax, shrink=0.6, label='Score (MCC normalized)')
    fig.tight_layout()
    return fig_to_base64(fig)


def chart_mcc_vs_threshold(runs: list[dict], schema: str | None = None) -> str:
    """MCC (Matthews Correlation Coefficient) vs threshold (side-by-side by schema)."""
    import math

    filtered = [r for r in runs if r['data'].get('threshold_results')]
    if schema:
        filtered = [r for r in filtered if r['data']['source_schema'] == schema]

    schemas_present = list(set(r['data']['source_schema'] for r in filtered))

    if len(schemas_present) <= 1:
        fig, ax = plt.subplots(figsize=(8, 5))
        axes = {'pdp': ax, 'cdtl': ax}
    else:
        fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
        axes = {'pdp': ax1, 'cdtl': ax2}

    for run in filtered:
        model_id = run['data']['model_id']
        schema_name = run['data']['source_schema']
        thresholds = run['data']['threshold_results']

        x_vals = []
        y_vals = []
        for t in sorted(thresholds.keys(), key=float):
            m = thresholds[t]
            mcc = m.get('mcc')
            if mcc is None:
                cm = m['confusion']
                tp, tn, fp, fn = cm['tp'], cm['tn'], cm['fp'], cm['fn']
                num = (tp * tn) - (fp * fn)
                denom_sq = (tp + fp) * (tp + fn) * (tn + fp) * (tn + fn)
                mcc = num / math.sqrt(denom_sq) if denom_sq > 0 else 0
            x_vals.append(float(t))
            y_vals.append(mcc)

        color = COLORS['methods'].get(model_id, '#666666')
        ax = axes[schema_name]
        ax.plot(x_vals, y_vals, marker='d', color=color,
                linestyle='-', label=model_id, markersize=6)

    for schema_name, ax in axes.items():
        ax.axhline(y=0, color='gray', linestyle=':', alpha=0.7, label='Random (0)')
        ax.set_xlabel('Threshold')
        ax.set_ylabel('MCC')
        ax.set_xlim(0.45, 1.0)
        ax.set_ylim(-0.2, 1)
        ax.set_title(f'MCC vs Threshold ({schema_name.upper()})')
        ax.legend(loc='best', fontsize=8)
        ax.grid(True, alpha=0.3)

    fig.tight_layout()
    return fig_to_base64(fig)


def chart_confusion_breakdown(runs: list[dict], schema: str) -> str:
    """TP/FP/FN/TN breakdown by threshold."""
    filtered = [r for r in runs if r['data'].get('threshold_results')
                and r['data']['source_schema'] == schema]

    if not filtered:
        fig, ax = plt.subplots(figsize=(6, 4))
        ax.text(0.5, 0.5, f'No data for {schema.upper()}', ha='center', va='center')
        ax.axis('off')
        return fig_to_base64(fig)

    n_methods = len(filtered)
    fig, axes = plt.subplots(1, n_methods, figsize=(4 * n_methods, 4), squeeze=False)

    for idx, run in enumerate(filtered):
        ax = axes[0, idx]
        thresholds = run['data']['threshold_results']

        t_vals = sorted(thresholds.keys(), key=float)
        tp = [thresholds[t]['confusion']['tp'] for t in t_vals]
        fp = [thresholds[t]['confusion']['fp'] for t in t_vals]
        fn = [thresholds[t]['confusion']['fn'] for t in t_vals]
        tn = [thresholds[t]['confusion']['tn'] for t in t_vals]

        x = range(len(t_vals))
        ax.bar(x, tp, label='TP', color='#22c55e', alpha=0.8)
        ax.bar(x, fp, bottom=tp, label='FP', color='#ef4444', alpha=0.8)
        ax.bar(x, fn, bottom=[tp[i]+fp[i] for i in range(len(t_vals))],
               label='FN', color='#f97316', alpha=0.8)
        ax.bar(x, tn, bottom=[tp[i]+fp[i]+fn[i] for i in range(len(t_vals))],
               label='TN', color='#94a3b8', alpha=0.8)

        ax.set_xticks(x)
        ax.set_xticklabels([f'{float(t):.2f}' for t in t_vals], rotation=45)
        ax.set_xlabel('Threshold')
        ax.set_ylabel('Count')
        ax.set_title(run['model_name'])
        if idx == 0:
            ax.legend(loc='upper right', fontsize=8)

    fig.suptitle(f'Confusion Breakdown by Threshold ({schema.upper()})', fontsize=12)
    fig.tight_layout()
    return fig_to_base64(fig)


def chart_tier_comparison(runs: list[dict]) -> str:
    """F0.5 by tier (scatter plot)."""
    fig, ax = plt.subplots(figsize=(8, 5))

    tier_data = {1: {'pdp': [], 'cdtl': []},
                 2: {'pdp': [], 'cdtl': []},
                 3: {'pdp': [], 'cdtl': []}}

    for run in runs:
        tier = run.get('tier')
        if not tier:
            continue
        schema = run['data']['source_schema']

        if run['data'].get('threshold_results'):
            best_f05 = max(m['f05'] for m in run['data']['threshold_results'].values())
        else:
            best_f05 = run.get('f05', 0)

        if best_f05 > 0:
            tier_data[tier][schema].append(best_f05)

    for tier in [1, 2, 3]:
        pdp = tier_data[tier]['pdp']
        cdtl = tier_data[tier]['cdtl']
        base_x = tier

        if pdp:
            ax.scatter([base_x - 0.15] * len(pdp), pdp,
                      c=COLORS['pdp'], s=80, label='PDP' if tier == 1 else '',
                      edgecolors='white', zorder=3)
        if cdtl:
            ax.scatter([base_x + 0.15] * len(cdtl), cdtl,
                      c=COLORS['cdtl'], s=80, label='CDTL' if tier == 1 else '',
                      edgecolors='white', zorder=3)

    ax.set_xticks([1, 2, 3])
    ax.set_xticklabels(['Tier 1\n(Embeddings)', 'Tier 2\n(Small LLMs)', 'Tier 3\n(Large LLMs)'])
    ax.set_ylabel('Best F0.5')
    ax.set_title('Performance by Tier')
    ax.set_ylim(0, 1)
    ax.legend()
    ax.grid(True, alpha=0.3, axis='y')

    return fig_to_base64(fig)


def chart_cost_vs_accuracy(runs: list[dict]) -> str:
    """Pareto frontier - Cost vs F0.5."""
    fig, ax = plt.subplots(figsize=(8, 6))

    for run in runs:
        schema = run['data']['source_schema']
        cost = run.get('total_usd', 0) or 0

        if run['data'].get('threshold_results'):
            best_f05 = max(m['f05'] for m in run['data']['threshold_results'].values())
        else:
            best_f05 = run.get('f05', 0)

        if best_f05 == 0:
            continue

        tier = run.get('tier', 1)
        color = COLORS['tiers'].get(tier, '#666666')
        marker = 'o' if schema == 'pdp' else 's'

        ax.scatter(cost + 0.001, best_f05, c=color, s=100, marker=marker,
                  edgecolors='white', zorder=3)
        ax.annotate(run['model_name'][:10], (cost + 0.001, best_f05),
                   textcoords='offset points', xytext=(5, 5), fontsize=7)

    ax.set_xscale('symlog', linthresh=0.01)
    ax.set_xlabel('Cost (USD, log scale)')
    ax.set_ylabel('Best F0.5')
    ax.set_title('Cost vs Accuracy (Pareto Analysis)')
    ax.set_ylim(0, 1)
    ax.grid(True, alpha=0.3)

    tier_patches = [mpatches.Patch(color=COLORS['tiers'][t], label=f'Tier {t}') for t in [1, 2, 3]]
    ax.legend(handles=tier_patches, loc='lower right')

    return fig_to_base64(fig)
