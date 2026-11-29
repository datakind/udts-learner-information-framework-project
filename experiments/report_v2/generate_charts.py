#!/usr/bin/env python3
"""Generate the v2 report charts (same set and style as experiments/report/generate_charts.py).

Every value comes from generated/numbers_v2_goldb.json (written by tables.py);
the size charts also read generated/numbers_v1_goldb.json. Run tables.py first:

    uv run python experiments/report_v2/tables.py --suite v2
    uv run python experiments/report_v2/tables.py --suite v1 --exp1-db <re-scored v1 copy>
    uv run python experiments/report_v2/generate_charts.py
"""

import json
from pathlib import Path

import matplotlib.patches as mpatches
import matplotlib.pyplot as plt
import numpy as np

plt.style.use('seaborn-v0_8-whitegrid')
plt.rcParams['figure.figsize'] = (10, 6)
plt.rcParams['font.size'] = 11
plt.rcParams['axes.titlesize'] = 14
plt.rcParams['axes.labelsize'] = 12

HERE = Path(__file__).parent
OUTPUT_DIR = HERE / "images"
OUTPUT_DIR.mkdir(exist_ok=True)
GEN = HERE / "generated"

COLORS = {
    'tier1': '#6366f1', 'tier2': '#22c55e', 'tier3': '#f59e0b',
    'pdp': '#3b82f6', 'cdtl': '#ef4444', 'batch': '#10b981', 'standard': '#8b5cf6',
    'v1': '#94a3b8', 'v2': '#0ea5e9',
}

SHORT = {
    'L-01': 'Qwen 3.8 27B', 'L-02': 'GLM-5.3-Flash', 'L-03': 'Claude Haiku 5.5', 'L-04': 'GPT-6 Luna',
    'L-05': 'Gemini 3.8 Flash', 'L-06': 'Claude Sonnet 5.5', 'L-07': 'Gemini 3.1 Pro', 'L-08': 'GPT-6.2 Sol',
}

# Published parameter counts (billions): (total, active per token). Closed models are not disclosed.
OPEN_LLM_SIZES = {
    ('v1', 'L-01'): ('GPT OSS 120b', 117.0, 5.1),
    ('v1', 'L-02'): ('Llama 4 Maverick', 400.0, 17.0),
    ('v2', 'L-01'): ('Qwen 3.8 27B', 27.8, 27.8),
    ('v2', 'L-02'): ('GLM-5.3-Flash', 320.0, 18.0),
}
# Embedding model sizes (millions of parameters)
EMBEDDING_SIZES = {
    ('v1', 'E-02'): ('potion-retrieval-32M', 32),
    ('v1', 'E-03'): ('all-MiniLM-L6-v2', 23),
    ('v1', 'E-04'): ('bge-large-en-v1.5', 335),
    ('v2', 'E-02'): ('blink-8M', 8),
    ('v2', 'E-03'): ('UltraBERT-Embed-150M', 151),
    ('v2', 'E-04'): ('EmbeddingGemma 2', 740),
    ('v2', 'E-05'): ('Qwen3-Embedding-0.6B', 596),
    ('v2', 'E-06'): ('Qwen3-Embedding-8B', 7567),
}


def load(suite: str) -> dict | None:
    p = GEN / f"numbers_{suite}_goldb.json"
    return json.loads(p.read_text()) if p.exists() else None


N = load("v2")
N1 = load("v1")


def label_bars(ax, bars, fmt='{:.2f}'):
    for bar in bars:
        h = bar.get_height()
        if h:
            ax.annotate(fmt.format(h), xy=(bar.get_x() + bar.get_width() / 2, h), xytext=(0, 3),
                        textcoords="offset points", ha='center', va='bottom', fontsize=9, fontweight='bold')


def best_by_tier(schema):
    batch = N['batch'][schema]
    t1 = max(d['f05'] for d in N['tier1'][schema])
    t2 = max(d['f05'] for d in batch if d['tier'] == 2)
    t3 = max(d['f05'] for d in batch if d['tier'] == 3)
    return [t1, t2, t3]


def chart1_tier_comparison():
    tiers = ['Tier 1\n(Embeddings)', 'Tier 2\n(Small LLMs)', 'Tier 3\n(Large LLMs)']
    pdp, cdtl = best_by_tier('pdp'), best_by_tier('cdtl')
    x = np.arange(3)
    w = 0.35
    fig, ax = plt.subplots(figsize=(10, 6))
    label_bars(ax, ax.bar(x - w / 2, pdp, w, label='PDP Schema', color=COLORS['pdp'], alpha=0.8))
    label_bars(ax, ax.bar(x + w / 2, cdtl, w, label='CDTL Schema', color=COLORS['cdtl'], alpha=0.8))
    g12 = (pdp[1] / pdp[0] - 1) * 100
    g23 = (pdp[2] / pdp[1] - 1) * 100
    ax.annotate('', xy=(1 - w / 2, pdp[1]), xytext=(0 - w / 2, pdp[0]),
                arrowprops=dict(arrowstyle='->', color='green', lw=2))
    ax.text(0.3, (pdp[0] + pdp[1]) / 2, f'{g12:+.0f}%', color='green', fontweight='bold', fontsize=12)
    ax.annotate('', xy=(2 - w / 2, pdp[2]), xytext=(1 - w / 2, pdp[1]),
                arrowprops=dict(arrowstyle='->', color='orange', lw=2))
    ax.text(1.35, max(pdp[1], pdp[2]) + 0.04, f'{g23:+.0f}%', color='orange', fontweight='bold', fontsize=12)
    ax.set_ylabel('F0.5 Score (higher is better)')
    ax.set_title('Performance by Tier: The Jump from Embeddings to LLMs (v2 models)')
    ax.set_xticks(x)
    ax.set_xticklabels(tiers)
    ax.legend(loc='upper left')
    ax.set_ylim(0, 1.0)
    ax.axhline(y=0.5, color='gray', linestyle='--', alpha=0.5)
    ax.text(2.3, 0.51, 'Useful threshold', color='gray', fontsize=10)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'tier_comparison.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: tier_comparison.png")


def pareto(points):
    """Non-dominated points (lower cost, higher F0.5), sorted by cost."""
    pts = sorted(points, key=lambda p: (p['cost'], -p['f05']))
    front, best = [], -1
    for p in pts:
        if p['f05'] > best:
            front.append(p)
            best = p['f05']
    return front


def chart2_cost_vs_accuracy():
    data = N['batch']['pdp']
    fig, ax = plt.subplots(figsize=(10, 7))
    for d in data:
        ax.scatter(d['cost'], d['f05'], s=150, c=COLORS['tier2'] if d['tier'] == 2 else COLORS['tier3'],
                   alpha=0.8, edgecolors='white', linewidth=2)
        ax.annotate(SHORT.get(d['model_id'], d['model']), (d['cost'], d['f05']), xytext=(5, 5),
                    textcoords='offset points', fontsize=9)
    front = pareto(data)
    ax.plot([p['cost'] for p in front], [p['f05'] for p in front], 'g--', linewidth=2, alpha=0.7)
    best_acc = max(data, key=lambda d: d['f05'])
    best_val = front[0]
    ax.scatter([best_val['cost']], [best_val['f05']], s=500, facecolors='none', edgecolors='green', linewidth=3, zorder=10)
    ax.annotate('Best Value', (best_val['cost'], best_val['f05']), xytext=(-20, -25), textcoords='offset points',
                fontsize=10, color='green', fontweight='bold')
    ax.scatter([best_acc['cost']], [best_acc['f05']], s=500, facecolors='none', edgecolors='orange', linewidth=3, zorder=10)
    ax.annotate('Best Accuracy', (best_acc['cost'], best_acc['f05']), xytext=(-40, 15), textcoords='offset points',
                fontsize=10, color='orange', fontweight='bold')
    ax.set_xlabel('Cost per Run (USD) - Log Scale')
    ax.set_ylabel('F0.5 Score')
    ax.set_title('Cost vs. Accuracy (PDP Batch Mode, v2 models)')
    ax.set_xscale('log')
    costs = [d['cost'] for d in data]
    ax.set_xlim(min(costs) / 1.6, max(costs) * 1.6)
    ax.set_ylim(min(d['f05'] for d in data) - 0.08, 1.0)
    ax.legend(handles=[mpatches.Patch(color=COLORS['tier2'], label='Tier 2 (Small LLMs)'),
                       mpatches.Patch(color=COLORS['tier3'], label='Tier 3 (Large LLMs)'),
                       plt.Line2D([0], [0], color='g', linestyle='--', label='Pareto frontier')], loc='lower right')
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'cost_vs_accuracy.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: cost_vs_accuracy.png")


def chart3_batch_vs_standard():
    data = sorted(N['batch_vs_standard']['pdp'], key=lambda d: d['model_id'])
    if not data:
        print("Skipped: batch_vs_standard.png (no standard runs yet)")
        return
    models = [SHORT.get(d['model_id'], d['model']) for d in data]
    x = np.arange(len(models))
    w = 0.35
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5))
    std = [d['std_f05'] for d in data]
    bat = [d['batch_f05'] for d in data]
    ax1.bar(x - w / 2, std, w, label='Standard (Field-by-Field)', color=COLORS['standard'], alpha=0.8)
    ax1.bar(x + w / 2, bat, w, label='Batch (All at Once)', color=COLORS['batch'], alpha=0.8)
    for i, (s, b) in enumerate(zip(std, bat)):
        ch = (b - s) / s * 100
        ax1.annotate(f'{ch:+.0f}%', xy=(i + w / 2, b), xytext=(0, 3), textcoords="offset points", ha='center',
                     fontsize=8, color='green' if ch >= 0 else '#991b1b', fontweight='bold')
    ax1.set_ylabel('F0.5 Score')
    ax1.set_title('Accuracy: Batch vs Field-by-Field (PDP)')
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, rotation=25, ha='right')
    ax1.legend(loc='lower right')
    ax1.set_ylim(0, 1.05)
    sc = [d['std_cost'] for d in data]
    bc = [d['batch_cost'] for d in data]
    ax2.bar(x - w / 2, sc, w, label='Standard', color=COLORS['standard'], alpha=0.8)
    ax2.bar(x + w / 2, bc, w, label='Batch', color=COLORS['batch'], alpha=0.8)
    for i, (s, b) in enumerate(zip(sc, bc)):
        ax2.annotate(f'-{(1 - b / s) * 100:.0f}%', xy=(i + w / 2, b), xytext=(0, 3), textcoords="offset points",
                     ha='center', fontsize=8, color='green', fontweight='bold')
    savings = [(1 - b / s) * 100 for s, b in zip(sc, bc)]
    ax2.set_ylabel('Cost per Run (USD)')
    ax2.set_title(f'Cost: Batch Mode is {min(savings):.0f}-{max(savings):.0f}% Cheaper')
    ax2.set_xticks(x)
    ax2.set_xticklabels(models, rotation=25, ha='right')
    ax2.legend(loc='upper right')
    ax2.set_yscale('log')
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'batch_vs_standard.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: batch_vs_standard.png")


def chart4_schema_comparison():
    pdp = {d['model_id']: d for d in N['batch']['pdp']}
    cdtl = {d['model_id']: d for d in N['batch']['cdtl']}
    ids = sorted(set(pdp) & set(cdtl))
    models = [SHORT.get(i, i) for i in ids]
    x = np.arange(len(ids))
    w = 0.35
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 5.5))
    ax1.bar(x - w / 2, [pdp[i]['f05'] for i in ids], w, label='PDP', color=COLORS['pdp'], alpha=0.8)
    ax1.bar(x + w / 2, [cdtl[i]['f05'] for i in ids], w, label='CDTL', color=COLORS['cdtl'], alpha=0.8)
    ax1.set_ylabel('F0.5 Score')
    ax1.set_title('Accuracy by Schema (batch mode)')
    ax1.set_xticks(x)
    ax1.set_xticklabels(models, rotation=25, ha='right')
    ax1.legend(loc='lower right')
    ax1.set_ylim(0, 1.05)
    ax2.bar(x - w / 2, [pdp[i]['hallucinations'] for i in ids], w, label='PDP', color=COLORS['pdp'], alpha=0.8)
    ax2.bar(x + w / 2, [cdtl[i]['hallucinations'] for i in ids], w, label='CDTL', color=COLORS['cdtl'], alpha=0.8)
    ax2.set_ylabel('Hallucinations (invented fields)')
    ax2.set_title('Reliability: Hallucinated Targets per Run')
    ax2.set_xticks(x)
    ax2.set_xticklabels(models, rotation=25, ha='right')
    ax2.legend(loc='upper left')
    ax2.set_ylim(0, max(10, max(cdtl[i]['hallucinations'] for i in ids) + 3))
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'schema_comparison.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: schema_comparison.png")


def chart5_precision_recall():
    data = N['batch']['pdp']
    fig, ax = plt.subplots(figsize=(10, 7))
    for d in data:
        ax.scatter(d['recall'], d['precision'], s=150, c=COLORS['tier2'] if d['tier'] == 2 else COLORS['tier3'],
                   alpha=0.8, edgecolors='white', linewidth=2)
        ax.annotate(SHORT.get(d['model_id'], d['model']), (d['recall'], d['precision']), xytext=(5, 5),
                    textcoords='offset points', fontsize=9)
    t1 = max(N['tier1']['pdp'], key=lambda d: d['f05'])
    ax.scatter([t1['recall']], [t1['precision']], s=150, c=COLORS['tier1'], alpha=0.8, edgecolors='white',
               linewidth=2, marker='s')
    ax.annotate(f"Tier 1 Best\n({t1['model']})", (t1['recall'], t1['precision']), xytext=(10, -30),
                textcoords='offset points', fontsize=9)
    r = np.linspace(0.1, 1.0, 200)
    for target in [0.5, 0.6, 0.7, 0.8, 0.9]:
        p = (target * 0.25 * r) / (1.25 * r - target)
        ok = (p > 0) & (p <= 1)
        ax.plot(r[ok], p[ok], '--', alpha=0.3, color='gray')
        idx = np.argmin(np.abs(r - 0.97))
        if ok[idx]:
            ax.text(0.975, p[idx], f'F0.5={target}', fontsize=8, color='gray')
    ax.set_xlabel('Recall (% of real mappings found)')
    ax.set_ylabel('Precision (% of proposals correct)')
    ax.set_title('Precision vs. Recall (PDP batch, v2 models)')
    ax.set_xlim(0.3, 1.05)
    ax.set_ylim(0.2, 1.02)
    ax.legend(handles=[mpatches.Patch(color=COLORS['tier1'], label='Tier 1 (Embeddings)'),
                       mpatches.Patch(color=COLORS['tier2'], label='Tier 2 (Small LLMs)'),
                       mpatches.Patch(color=COLORS['tier3'], label='Tier 3 (Large LLMs)')], loc='lower left')
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'precision_recall.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: precision_recall.png")


def chart6_workflow_diagram():
    costs = [d['cost'] for s in ('pdp', 'cdtl') for d in N['batch'][s]]
    fig, ax = plt.subplots(figsize=(12, 6))
    ax.set_xlim(0, 12)
    ax.set_ylim(0, 6)
    ax.axis('off')
    arrow = dict(arrowstyle='->', color='#3b82f6', lw=2)
    ax.text(1, 5, 'Source Schema\n(141 fields)', ha='center', va='center', fontsize=11,
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#dbeafe', edgecolor='#3b82f6', linewidth=2))
    ax.annotate('', xy=(3, 5), xytext=(2, 5), arrowprops=arrow)
    ax.text(4.5, 5, f'AI Batch Mapping\n${min(costs):.3f}-${max(costs):.2f} per run', ha='center', va='center',
            fontsize=11, bbox=dict(boxstyle='round,pad=0.5', facecolor='#dcfce7', edgecolor='#22c55e', linewidth=2))
    ax.annotate('', xy=(6.5, 5), xytext=(6, 5), arrowprops=arrow)
    ax.text(8, 5, 'AI Output\n~35 proposals\n~105 "no match"', ha='center', va='center', fontsize=11,
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#fef3c7', edgecolor='#f59e0b', linewidth=2))
    ax.annotate('', xy=(8, 3.5), xytext=(8, 4.2), arrowprops=arrow)
    ax.text(8, 2.5, 'Human Expert Review', ha='center', va='center', fontsize=11,
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#fce7f3', edgecolor='#ec4899', linewidth=2))
    ax.annotate('', xy=(8, 1.2), xytext=(8, 1.8), arrowprops=arrow)
    ax.text(8, 0.5, 'Verified Mappings', ha='center', va='center', fontsize=11, fontweight='bold',
            bbox=dict(boxstyle='round,pad=0.5', facecolor='#d1fae5', edgecolor='#10b981', linewidth=2))
    ax.set_title('Recommended Schema Mapping Workflow', fontsize=14, fontweight='bold', pad=20)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'workflow_diagram.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: workflow_diagram.png")


def chart7_size_vs_score():
    """New in v2: score against published parameter count, open-weights models only."""
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(15, 6))
    # Left: open-weights LLMs, batch F0.5 against total and active parameters
    for (suite, mid), (name, total, active) in OPEN_LLM_SIZES.items():
        src = N if suite == 'v2' else N1
        if not src:
            continue
        for schema, marker in (('pdp', 'o'), ('cdtl', '^')):
            d = next((r for r in src['batch'][schema] if r['model_id'] == mid), None)
            if not d:
                continue
            color = COLORS[suite]
            ax1.scatter(total, d['f05'], s=140, c=color, marker=marker, edgecolors='black', linewidth=0.8, zorder=3)
            ax1.scatter(active, d['f05'], s=140, facecolors='none', edgecolors=color, marker=marker, linewidth=2, zorder=3)
            ax1.plot([active, total], [d['f05'], d['f05']], color=color, alpha=0.4, lw=1)
            if schema == 'pdp':
                ax1.annotate(f"{name} ({suite})", (total, d['f05']), xytext=(6, 6), textcoords='offset points', fontsize=9)
    ax1.set_xscale('log')
    ax1.set_xlabel('Parameters (billions, log scale): filled = total, hollow = active per token')
    ax1.set_ylabel('F0.5 (batch)')
    ax1.set_title('Open-weights LLMs: Score vs Size')
    ax1.set_ylim(0, 1.0)
    ax1.legend(handles=[plt.Line2D([0], [0], marker='o', color='w', markerfacecolor='gray', markersize=10, label='PDP'),
                        plt.Line2D([0], [0], marker='^', color='w', markerfacecolor='gray', markersize=10, label='CDTL'),
                        mpatches.Patch(color=COLORS['v1'], label='v1 (Jan 2026)'),
                        mpatches.Patch(color=COLORS['v2'], label='v2 (Nov 2026)')], loc='lower right')
    # Right: embedding models, best Tier 1 F0.5 against size
    for (suite, mid), (name, size_m) in EMBEDDING_SIZES.items():
        src = N if suite == 'v2' else N1
        if not src or not src.get('tier1'):
            continue
        for schema, marker in (('pdp', 'o'), ('cdtl', '^')):
            d = next((r for r in src['tier1'].get(schema, []) if r['model_id'] == mid), None)
            if not d:
                continue
            ax2.scatter(size_m, d['f05'], s=140, c=COLORS[suite], marker=marker, edgecolors='black', linewidth=0.8, zorder=3)
            if schema == 'pdp':
                ax2.annotate(name, (size_m, d['f05']), xytext=(6, 6), textcoords='offset points', fontsize=8)
    ax2.set_xscale('log')
    ax2.set_xlabel('Parameters (millions, log scale)')
    ax2.set_ylabel('Best F0.5 (Tier 1)')
    ax2.set_title('Embedding Models: Score vs Size')
    ax2.set_ylim(0, 1.0)
    plt.tight_layout()
    plt.savefig(OUTPUT_DIR / 'size_vs_score.png', dpi=150, bbox_inches='tight')
    plt.close()
    print("Created: size_vs_score.png")


if __name__ == '__main__':
    print("Generating v2 report charts...")
    chart1_tier_comparison()
    chart2_cost_vs_accuracy()
    chart3_batch_vs_standard()
    chart4_schema_comparison()
    chart5_precision_recall()
    chart6_workflow_diagram()
    chart7_size_vs_score()
    print(f"\nAll charts saved to: {OUTPUT_DIR}")
