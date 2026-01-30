#!/usr/bin/env python3
"""Generate static charts for the final report."""

import sqlite3
from pathlib import Path

import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

# Style settings
plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.size'] = 11
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['axes.labelsize'] = 12

OUTPUT_DIR = Path(__file__).parent / "images"
OUTPUT_DIR.mkdir(exist_ok=True)

DB_PATH = Path(__file__).parent.parent / "experiment.db"

# Color palette
COLORS = {
    'tier1': '#6366f1',  # Indigo
    'tier2': '#22c55e',  # Green
    'tier3': '#f59e0b',  # Amber
    'pdp': '#3b82f6',    # Blue
    'cdtl': '#ef4444',   # Red
    'batch': '#10b981',  # Emerald
    'standard': '#8b5cf6',  # Violet
}


def get_data():
    """Load data from SQLite database."""
    conn = sqlite3.connect(DB_PATH)

    # Get LLM results (batch mode, goldb reference)
    query = '''
    SELECT r.model_id, r.model_name, r.tier, r.source_schema, r.variant,
           m.precision, m.recall, m.f05, m.mcc, m.hallucinations,
           c.total_usd
    FROM runs r
    JOIN metrics m ON r.run_id = m.run_id
    LEFT JOIN costs c ON r.run_id = c.run_id
    WHERE r.status = 'completed'
      AND m.reference_id = 'goldb'
      AND r.model_id LIKE 'L-%'
    ORDER BY r.model_id, r.source_schema, r.variant
    '''

    import pandas as pd
    df = pd.read_sql_query(query, conn)
    conn.close()
    return df


def chart1_tier_comparison():
    """Bar chart comparing best F0.5 across tiers."""
    # Data from results
    tiers = ['Tier 1\n(Embeddings)', 'Tier 2\n(Small LLMs)', 'Tier 3\n(Large LLMs)']
    f05_pdp = [0.47, 0.71, 0.74]  # Best per tier
    f05_cdtl = [0.63, 0.62, 0.62]  # Best per tier (approximated for T1)

    x = np.arange(len(tiers))
    width = 0.35

    fig, ax = plt.subplots(figsize=(10, 6))
    bars1 = ax.bar(x - width/2, f05_pdp, width, label='PDP Schema', color=COLORS['pdp'], alpha=0.8)
    bars2 = ax.bar(x + width/2, f05_cdtl, width, label='CDTL Schema', color=COLORS['cdtl'], alpha=0.8)

    # Add value labels
    for bar in bars1:
        height = bar.get_height()
        ax.annotate(f'{height:.2f}', xy=(bar.get_x() + bar.get_width()/2, height),
                    xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontweight='bold')
    for bar in bars2:
        height = bar.get_height()
        ax.annotate(f'{height:.2f}', xy=(bar.get_x() + bar.get_width()/2, height),
                    xytext=(0, 3), textcoords="offset points", ha='center', va='bottom', fontweight='bold')

    # Add improvement annotations between PDP bars (blue bars are at x - width/2)
    # Arrow from Tier 1 PDP to Tier 2 PDP
    tier1_x = 0 - width/2
    tier2_x = 1 - width/2
    ax.annotate('', xy=(tier2_x, 0.71), xytext=(tier1_x, 0.47),
                arrowprops=dict(arrowstyle='->', color='green', lw=2))
    ax.text(0.35, 0.58, '+51%', color='green', fontweight='bold', fontsize=12)

    # Arrow from Tier 2 PDP to Tier 3 PDP
    tier3_x = 2 - width/2
    ax.annotate('', xy=(tier3_x, 0.74), xytext=(tier2_x, 0.71),
                arrowprops=dict(arrowstyle='->', color='orange', lw=2))
    ax.text(1.35, 0.78, '+4%', color='orange', fontweight='bold', fontsize=12)

    ax.set_ylabel('F0.5 Score (higher is better)')
    ax.set_title('Performance by Tier: The Jump from Embeddings to LLMs is Transformational')
    ax.set_xticks(x)
    ax.set_xticklabels(tiers)
    ax.legend(loc='upper left')
    ax.set_ylim(0, 0.9)

    # Add horizontal line for "useful" threshold
    ax.axhline(y=0.5, color='gray', linestyle='--', alpha=0.5)
    ax.text(2.3, 0.51, 'Useful threshold', color='gray', fontsize=10)

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'tier_comparison.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: tier_comparison.png")


def chart2_cost_vs_accuracy():
    """Scatter plot of cost vs F0.5 with Pareto frontier."""
    df = get_data()

    # Filter to PDP batch mode
    pdp_batch = df[(df['source_schema'] == 'pdp') & (df['variant'] == 'batch')].copy()

    fig, ax = plt.subplots(figsize=(10, 7))

    # Model name mapping
    model_names = {
        'L-01': 'GPT OSS 120b',
        'L-02': 'Llama 4 Maverick',
        'L-03': 'Claude Haiku',
        'L-04': 'GPT-5-mini',
        'L-05': 'Gemini Flash',
        'L-06': 'Claude Sonnet',
        'L-07': 'Gemini Pro',
        'L-08': 'GPT-5.2',
    }

    tier_colors = {2: COLORS['tier2'], 3: COLORS['tier3']}

    for _, row in pdp_batch.iterrows():
        tier = row['tier']
        color = tier_colors.get(tier, 'gray')
        ax.scatter(row['total_usd'], row['f05'], s=150, c=color, alpha=0.8, edgecolors='white', linewidth=2)

        # Label
        name = model_names.get(row['model_id'], row['model_id'])
        offset = (5, 5)
        if row['model_id'] == 'L-01':
            offset = (5, -15)
        elif row['model_id'] == 'L-08':
            offset = (-60, 5)
        ax.annotate(name, (row['total_usd'], row['f05']),
                    xytext=offset, textcoords='offset points', fontsize=9)

    # Get actual values for best models from the data
    gpt_oss_data = pdp_batch[pdp_batch['model_id'] == 'L-01']
    gpt52_data = pdp_batch[pdp_batch['model_id'] == 'L-08']

    # Use actual values or fallback to hardcoded values
    if len(gpt_oss_data) > 0:
        best_value_x = gpt_oss_data.iloc[0]['total_usd']
        best_value_y = gpt_oss_data.iloc[0]['f05']
    else:
        best_value_x, best_value_y = 0.005, 0.71

    if len(gpt52_data) > 0:
        best_acc_x = gpt52_data.iloc[0]['total_usd']
        best_acc_y = gpt52_data.iloc[0]['f05']
    else:
        best_acc_x, best_acc_y = 0.12, 0.74

    # Pareto frontier line (connect GPT OSS -> GPT-5.2)
    ax.plot([best_value_x, best_acc_x], [best_value_y, best_acc_y], 'g--', linewidth=2, alpha=0.7, label='Pareto Frontier')

    # Highlight best value - use scatter with larger marker
    ax.scatter([best_value_x], [best_value_y], s=500, facecolors='none', edgecolors='green', linewidth=3, zorder=10)
    ax.annotate('Best Value', (best_value_x, best_value_y), xytext=(0.007, 0.68), fontsize=10, color='green', fontweight='bold')

    # Highlight best accuracy
    ax.scatter([best_acc_x], [best_acc_y], s=500, facecolors='none', edgecolors='orange', linewidth=3, zorder=10)
    ax.annotate('Best Accuracy', (best_acc_x, best_acc_y), xytext=(0.06, 0.77), fontsize=10, color='orange', fontweight='bold')

    ax.set_xlabel('Cost per Run (USD) - Log Scale')
    ax.set_ylabel('F0.5 Score')
    ax.set_title('Cost vs. Accuracy: Small Models Offer Best Value (PDP Batch Mode)')
    ax.set_xscale('log')
    ax.set_xlim(0.003, 0.2)
    ax.set_ylim(0.35, 0.9)

    # Legend for tiers
    tier2_patch = mpatches.Patch(color=COLORS['tier2'], label='Tier 2 (Small LLMs)')
    tier3_patch = mpatches.Patch(color=COLORS['tier3'], label='Tier 3 (Large LLMs)')
    ax.legend(handles=[tier2_patch, tier3_patch], loc='lower right')

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'cost_vs_accuracy.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: cost_vs_accuracy.png")


def chart3_batch_vs_standard():
    """Grouped bar chart comparing batch vs standard mode."""
    models = ['GPT-5.2', 'Claude Sonnet', 'Claude Haiku', 'GPT OSS 120b']

    # F0.5 scores (PDP, goldb)
    batch_f05 = [0.74, 0.63, 0.59, 0.71]
    standard_f05 = [0.66, 0.52, 0.56, 0.47]

    # Costs
    batch_cost = [0.12, 0.17, 0.05, 0.005]
    standard_cost = [0.83, 6.63, 2.25, 0.15]

    x = np.arange(len(models))
    width = 0.35

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Left: F0.5 comparison
    bars1 = ax1.bar(x - width/2, standard_f05, width, label='Standard (Field-by-Field)', color=COLORS['standard'], alpha=0.8)
    bars2 = ax1.bar(x + width/2, batch_f05, width, label='Batch (All at Once)', color=COLORS['batch'], alpha=0.8)

    # Add improvement labels
    for i, (std, bat) in enumerate(zip(standard_f05, batch_f05)):
        improvement = (bat - std) / std * 100
        if improvement > 0:
            ax1.annotate(f'+{improvement:.0f}%', xy=(i + width/2, bat),
                        xytext=(0, 3), textcoords="offset points", ha='center', fontsize=9, color='green', fontweight='bold')

    ax1.set_ylabel('F0.5 Score')
    ax1.set_title('Accuracy: Batch Mode Often Performs Better')
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, rotation=15, ha='right')
    ax1.legend(loc='upper right')
    ax1.set_ylim(0, 0.9)

    # Right: Cost comparison
    bars3 = ax2.bar(x - width/2, standard_cost, width, label='Standard', color=COLORS['standard'], alpha=0.8)
    bars4 = ax2.bar(x + width/2, batch_cost, width, label='Batch', color=COLORS['batch'], alpha=0.8)

    # Add savings labels
    for i, (std, bat) in enumerate(zip(standard_cost, batch_cost)):
        savings = (1 - bat/std) * 100
        ax2.annotate(f'-{savings:.0f}%', xy=(i + width/2, bat),
                    xytext=(0, 3), textcoords="offset points", ha='center', fontsize=9, color='green', fontweight='bold')

    ax2.set_ylabel('Cost per Run (USD)')
    ax2.set_title('Cost: Batch Mode is 86-98% Cheaper')
    ax2.set_xticks(x)
    ax2.set_xticklabels(models, rotation=15, ha='right')
    ax2.legend(loc='upper right')
    ax2.set_yscale('log')

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'batch_vs_standard.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: batch_vs_standard.png")


def chart4_schema_comparison():
    """Side-by-side comparison of PDP vs CDTL performance."""
    models = ['GPT-5.2', 'Claude Sonnet', 'Claude Haiku', 'GPT OSS 120b']

    pdp_f05 = [0.74, 0.63, 0.59, 0.71]
    cdtl_f05 = [0.60, 0.62, 0.62, 0.39]  # Note: GPT OSS fails on CDTL

    pdp_halluc = [0, 0, 0, 0]
    cdtl_halluc = [2, 0, 3, 74]

    x = np.arange(len(models))
    width = 0.35

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))

    # Left: F0.5 comparison
    bars1 = ax1.bar(x - width/2, pdp_f05, width, label='PDP', color=COLORS['pdp'], alpha=0.8)
    bars2 = ax1.bar(x + width/2, cdtl_f05, width, label='CDTL', color=COLORS['cdtl'], alpha=0.8)

    ax1.set_ylabel('F0.5 Score')
    ax1.set_title('Accuracy: CDTL is Harder Than PDP')
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, rotation=15, ha='right')
    ax1.legend(loc='upper right')
    ax1.set_ylim(0, 0.9)

    # Right: Hallucinations
    bars3 = ax2.bar(x - width/2, pdp_halluc, width, label='PDP', color=COLORS['pdp'], alpha=0.8)
    bars4 = ax2.bar(x + width/2, cdtl_halluc, width, label='CDTL', color=COLORS['cdtl'], alpha=0.8)

    # Highlight the problem - use dark red text with white background for readability
    ax2.annotate('53% hallucination rate!', xy=(3 + width/2, 74),
                xytext=(2.0, 55), fontsize=10, color='#991b1b', fontweight='bold',
                arrowprops=dict(arrowstyle='->', color='#991b1b', lw=1.5),
                bbox=dict(boxstyle='round,pad=0.3', facecolor='white', edgecolor='#991b1b', alpha=0.9))

    ax2.set_ylabel('Hallucinations (invented fields)')
    ax2.set_title('Reliability: Some Models Fail on CDTL')
    ax2.set_xticks(x)
    ax2.set_xticklabels(models, rotation=15, ha='right')
    ax2.legend(loc='upper left')

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'schema_comparison.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: schema_comparison.png")


def chart5_precision_recall():
    """Precision vs Recall scatter for all models."""
    df = get_data()

    # Filter to PDP batch mode
    pdp_batch = df[(df['source_schema'] == 'pdp') & (df['variant'] == 'batch')].copy()

    model_names = {
        'L-01': 'GPT OSS',
        'L-02': 'Llama 4',
        'L-03': 'Haiku',
        'L-04': 'GPT-5-mini',
        'L-05': 'Gemini Flash',
        'L-06': 'Sonnet',
        'L-07': 'Gemini Pro',
        'L-08': 'GPT-5.2',
    }

    fig, ax = plt.subplots(figsize=(10, 7))

    tier_colors = {2: COLORS['tier2'], 3: COLORS['tier3']}

    for _, row in pdp_batch.iterrows():
        tier = row['tier']
        color = tier_colors.get(tier, 'gray')
        ax.scatter(row['recall'], row['precision'], s=150, c=color, alpha=0.8, edgecolors='white', linewidth=2)

        name = model_names.get(row['model_id'], row['model_id'])
        # Adjust label position based on precision to avoid title overlap
        if row['precision'] > 0.80:
            offset = (5, -15)  # Below the point for high precision values
        else:
            offset = (5, 5)
        ax.annotate(name, (row['recall'], row['precision']),
                    xytext=offset, textcoords='offset points', fontsize=9)

    # Add Tier 1 reference point
    ax.scatter([0.69], [0.44], s=150, c=COLORS['tier1'], alpha=0.8, edgecolors='white', linewidth=2, marker='s')
    ax.annotate('Tier 1 Best\n(Sentence Transformer B)', (0.69, 0.44),
                xytext=(-80, -30), textcoords='offset points', fontsize=9)

    # F0.5 contours
    recall_range = np.linspace(0.1, 1.0, 100)
    for f05_target in [0.5, 0.6, 0.7]:
        precision_needed = (f05_target * 0.25 * recall_range) / (1.25 * recall_range - f05_target)
        valid = (precision_needed > 0) & (precision_needed <= 1)
        ax.plot(recall_range[valid], precision_needed[valid], '--', alpha=0.3, color='gray')
        # Label the contour
        idx = np.argmin(np.abs(recall_range - 0.9))
        if valid[idx]:
            ax.text(0.91, precision_needed[idx], f'F0.5={f05_target}', fontsize=8, color='gray')

    ax.set_xlabel('Recall (% of real mappings found)')
    ax.set_ylabel('Precision (% of proposals correct)')
    ax.set_title('Precision vs. Recall: LLMs Achieve Better Balance')
    ax.set_xlim(0.4, 1.0)
    ax.set_ylim(0.2, 0.95)

    # Legend
    tier1_patch = mpatches.Patch(color=COLORS['tier1'], label='Tier 1 (Embeddings)')
    tier2_patch = mpatches.Patch(color=COLORS['tier2'], label='Tier 2 (Small LLMs)')
    tier3_patch = mpatches.Patch(color=COLORS['tier3'], label='Tier 3 (Large LLMs)')
    ax.legend(handles=[tier1_patch, tier2_patch, tier3_patch], loc='lower left')

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'precision_recall.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: precision_recall.png")


def chart6_workflow_diagram():
    """Create a simple workflow diagram."""
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis('off')

    # Boxes
    box_style = dict(boxstyle='round,pad=0.5', facecolor='white', edgecolor='#3b82f6', linewidth=2)
    arrow_style = dict(arrowstyle='->', color='#3b82f6', lw=2)

    # Source Schema
    ax.text(1, 5, 'Source Schema\n(141 fields)', ha='center', va='center', fontsize=11,
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#dbeafe', edgecolor='#3b82f6', linewidth=2))

    # AI Batch Mapping
    ax.annotate('', xy=(3, 5), xytext=(2, 5), arrowprops=arrow_style)
    ax.text(4.5, 5, 'AI Batch Mapping\n30 seconds, $0.005-$0.17', ha='center', va='center', fontsize=11,
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#dcfce7', edgecolor='#22c55e', linewidth=2))

    # AI Output
    ax.annotate('', xy=(6.5, 5), xytext=(6, 5), arrowprops=arrow_style)
    ax.text(8, 5, 'AI Output\n~30 proposals\n~110 "no match"', ha='center', va='center', fontsize=11,
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#fef3c7', edgecolor='#f59e0b', linewidth=2))

    # Human Review
    ax.annotate('', xy=(8, 3.5), xytext=(8, 4.2), arrowprops=arrow_style)
    ax.text(8, 2.5, 'Human Expert Review', ha='center', va='center', fontsize=11,
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#fce7f3', edgecolor='#ec4899', linewidth=2))

    # Verified Mappings
    ax.annotate('', xy=(8, 1.2), xytext=(8, 1.8), arrowprops=arrow_style)
    ax.text(8, 0.5, 'Verified Mappings', ha='center', va='center', fontsize=11, fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#d1fae5', edgecolor='#10b981', linewidth=2))

    ax.set_title('Recommended Schema Mapping Workflow', fontsize=14, fontweight='bold', pad=20)

    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'workflow_diagram.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: workflow_diagram.png")


def main():
    """Generate all charts."""
    print(f"Generating charts to {OUTPUT_DIR}/\n")

    chart1_tier_comparison()
    chart2_cost_vs_accuracy()
    chart3_batch_vs_standard()
    chart4_schema_comparison()
    chart5_precision_recall()
    chart6_workflow_diagram()

    print(f"\n✓ All charts generated in {OUTPUT_DIR}/")
    print("\nTo include in markdown, use:")
    print('  ![Chart Title](images/chart_name.png)')


if __name__ == "__main__":
    main()
