"""
HTML report generation with Plotly.js and Tailwind CSS.
"""

import json
from datetime import datetime
from pathlib import Path

from ..config import EMBEDDING_MODELS, LLM_MODELS, OUTPUT_DIR, SUITE, get_baseline_accuracies, get_schema_stats

# Base paths for documentation
from ..config import EXP_DIR  # experiments/exp1 (OUTPUT_DIR is one level deeper in v2)
CODE_DIR = EXP_DIR / "code"
DOCS_DIR = CODE_DIR / "docs"

# Color scheme matching config.py
COLORS = {
    "pdp": "#2563eb",
    "cdtl": "#ea580c",
    "methods": {
        "E-01": "#6366f1",
        "E-02": "#8b5cf6",
        "E-03": "#a855f7",
        "E-04": "#d946ef",
        "E-05": "#c026d3",
        "E-06": "#db2777",
        "L-01": "#14b8a6",
        "L-02": "#22c55e",
        "L-03": "#84cc16",
        "L-04": "#eab308",
        "L-05": "#f97316",
        "L-06": "#ef4444",
        "L-07": "#ec4899",
        "L-08": "#f43f5e",
        "L-09": "#64748b",
    },
    "tiers": {
        1: "#8b5cf6",
        2: "#22c55e",
        3: "#ef4444",
    }
}


def prepare_runs_for_js(runs: list[dict]) -> list[dict]:
    """Prepare run data for JSON serialization."""
    js_runs = []
    for run in runs:
        data = run['data']
        metrics = data.get('metrics', {})
        tier2 = data.get('tier2_metrics', {})
        cost = data.get('cost', {})

        # Determine variant from data or run_id pattern
        variant = data.get('variant', 'standard')
        if variant == 'standard' and '_batch_' in run['run_id']:
            variant = 'batch'
        elif variant == 'standard' and '_t2s_' in run['run_id']:
            variant = 't2s'

        js_run = {
            'run_id': run['run_id'],
            'model_id': data['model_id'],
            'model_name': run['model_name'],
            'tier': run.get('tier') or data.get('tier'),
            'schema': data['source_schema'],
            'variant': variant,
            # Tier 1: threshold results
            'threshold_results': data.get('threshold_results'),
            # Primary metrics (from JSON metrics or run-level)
            'f05': metrics.get('f05') or run.get('f05'),
            'precision': metrics.get('precision') or run.get('precision'),
            'recall': metrics.get('recall') or run.get('recall'),
            'mcc': metrics.get('mcc') or run.get('mcc'),
            'balanced_accuracy': metrics.get('balanced_accuracy') or run.get('balanced_accuracy'),
            'accuracy': metrics.get('accuracy'),
            'specificity': metrics.get('specificity'),
            'hallucination_rate': metrics.get('hallucination_rate'),
            'confusion': metrics.get('confusion'),
            # Tier 2/3: type classification and transform detection
            'tier2_metrics': {
                'type_accuracy': tier2.get('type_accuracy'),
                'type_accuracy_ci': tier2.get('type_accuracy_ci'),
                'per_type_precision': tier2.get('per_type_precision'),
                'per_type_recall': tier2.get('per_type_recall'),
                'transform_accuracy': tier2.get('transform_accuracy'),
                'transform_accuracy_ci': tier2.get('transform_accuracy_ci'),
                'transform_precision': tier2.get('transform_precision'),
                'transform_recall': tier2.get('transform_recall'),
                'correct_pairings_evaluated': tier2.get('correct_pairings_evaluated'),
            } if tier2 else None,
            # Cost
            'total_usd': cost.get('total_usd') or run.get('total_usd'),
            'cost_per_correct': cost.get('per_correct'),
        }
        js_runs.append(js_run)
    return js_runs


def load_documentation() -> dict[str, str]:
    """Load all relevant markdown documentation."""
    docs = {}

    # Sprint1 plan from docs/
    sprint1_path = EXP_DIR.parent.parent / "docs" / "Sprint1.md"
    if sprint1_path.exists():
        docs['sprint1'] = sprint1_path.read_text()

    design_path = EXP_DIR / "DESIGN.md"
    if design_path.exists():
        docs['design'] = design_path.read_text()

    readme_path = CODE_DIR / "README.md"
    if readme_path.exists():
        docs['code_readme'] = readme_path.read_text()

    if DOCS_DIR.exists():
        for doc_file in sorted(DOCS_DIR.glob("*.md")):
            key = doc_file.stem
            docs[key] = doc_file.read_text()

    # Other experiment reports from outputs/
    t2s_report_path = OUTPUT_DIR / "T2S_EXPERIMENT_REPORT.md"
    if t2s_report_path.exists():
        docs['t2s_report'] = t2s_report_path.read_text()

    multi_run_report_path = OUTPUT_DIR / "MULTI_RUN_PILOT_EXPERIMENT_REPORT.md"
    if multi_run_report_path.exists():
        docs['multi_run_report'] = multi_run_report_path.read_text()

    batch_report_path = OUTPUT_DIR / "BATCH_EXPERIMENT_REPORT.md"
    if batch_report_path.exists():
        docs['batch_report'] = batch_report_path.read_text()

    # Interpretation reports from outputs/
    tier1_interp_path = OUTPUT_DIR / "TIER1_INTERPRETATION.md"
    if tier1_interp_path.exists():
        docs['tier1_interpretation'] = tier1_interp_path.read_text()

    tier23_interp_path = OUTPUT_DIR / "TIER_2_3_INTERPRETATION.md"
    if tier23_interp_path.exists():
        docs['tier23_interpretation'] = tier23_interp_path.read_text()

    # Quality and transform reports
    silver_quality_path = OUTPUT_DIR / "SILVER_QUALITY_REPORT.md"
    if silver_quality_path.exists():
        docs['silver_quality_report'] = silver_quality_path.read_text()

    transform_report_path = OUTPUT_DIR / "TRANSFORM_REPORT.md"
    if transform_report_path.exists():
        docs['transform_report'] = transform_report_path.read_text()

    return docs


def generate_html(runs: list[dict], docs: dict[str, str], timestamp: str, reference: str = "silver") -> str:
    """Generate the complete HTML report.

    Args:
        runs: List of run data dictionaries
        docs: Dictionary of documentation markdown content
        timestamp: Report generation timestamp
        reference: Reference dataset used for metrics ('gold', 'silver', or 'goldb')
    """

    runs_json = json.dumps(prepare_runs_for_js(runs), indent=2)
    colors_json = json.dumps(COLORS)

    # Compute schema statistics dynamically from gold data
    schema_stats = {
        "pdp": get_schema_stats("pdp"),
        "cdtl": get_schema_stats("cdtl"),
    }
    schema_stats_json = json.dumps(schema_stats)

    # Escape markdown for JS embedding
    docs_json = json.dumps({k: v for k, v in docs.items()})

    # Reference label for display
    reference_labels = {
        "gold": "Gold (Original Manual)",
        "silver": "Silver (AI-Generated)",
        "goldb": "Gold-B (Enhanced with Tara Verification)"
    }
    reference_label = reference_labels.get(reference, reference)

    # Short model labels per suite (v1 names kept identical to the v1 report)
    if SUITE == "v1":
        short_by_id = {"L-01": "GPT-OSS", "L-02": "Maverick", "L-03": "Haiku", "L-04": "GPT-mini",
                       "L-05": "Flash", "L-06": "Sonnet", "L-07": "Gemini Pro", "L-08": "GPT-5.2"}
        threshold_notes = [("E-01 Fuzzy", "0.90-0.95 (character overlap)"),
                           ("E-02, E-03", "0.5-0.8 (semantic similarity)"),
                           ("E-04 BGE", "0.70-0.85 (compressed range)")]
    else:
        short_by_id = {"L-01": "Qwen 27B", "L-02": "GLM Flash", "L-03": "Haiku 5.5", "L-04": "Luna",
                       "L-05": "Flash 3.8", "L-06": "Sonnet 5.5", "L-07": "Gemini Pro", "L-08": "Sol",
                       "E-01": "Fuzzy", "E-02": "blink", "E-03": "UltraBERT", "E-04": "Gemma2",
                       "E-05": "Qwen 0.6B", "E-06": "Qwen 8B"}
        threshold_notes = [("All methods", "one grid, 0.30-0.95 in 0.05 steps"),
                           ("E-01 Fuzzy", "best at 0.95 (character overlap)"),
                           ("E-04 EmbeddingGemma 2", "scores sit high, 0.69-0.81")]
    threshold_notes_html = "\n".join(
        f"<li><strong>{k}:</strong> {v}</li>" for k, v in threshold_notes)

    return HTML_TEMPLATE.format(
        timestamp=timestamp,
        run_count=len(runs),
        runs_json=runs_json,
        colors_json=colors_json,
        docs_json=docs_json,
        schema_stats_json=schema_stats_json,
        reference=reference,
        reference_label=reference_label,
        short_by_id_json=json.dumps(short_by_id),
        threshold_notes_html=threshold_notes_html,
        suite_label="" if SUITE == "v1" else " (v2 model suite, November 2026)",
    )


HTML_TEMPLATE = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Experiment 1: Schema Mapping Results{suite_label}</title>
    <script src="https://cdn.jsdelivr.net/npm/@tailwindcss/browser@4"></script>
    <script src="https://cdn.plot.ly/plotly-3.3.1.min.js" charset="utf-8"></script>
    <script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/github-markdown-css/5.8.1/github-markdown-light.min.css">
    <style>
        .chart-container {{ min-height: 400px; }}
        .js-plotly-plot .plotly .modebar {{ top: 5px !important; right: 5px !important; }}
        .markdown-body {{ padding: 16px; background: transparent; }}
    </style>
</head>
<body class="bg-slate-50 text-slate-800">
    <div class="max-w-7xl mx-auto px-4 py-8">
        <!-- Header -->
        <header class="text-center mb-10 pb-6 border-b-2 border-slate-200">
            <h1 class="text-3xl font-bold text-slate-900 mb-2">Experiment 1: Schema Mapping Baseline{suite_label}</h1>
            <p class="text-slate-500">Generated: {timestamp} | Runs: {run_count} | Schemas: PDP, CDTL</p>
            <p class="text-sm text-slate-400 mt-1">Reference: <span class="font-medium text-slate-600">{reference_label}</span></p>
        </header>

        <!-- Interpretation Guide -->
        <section class="mb-10">
            <details class="bg-white rounded-lg shadow" open>
                <summary class="px-6 py-4 cursor-pointer font-semibold text-blue-600 hover:bg-slate-50">
                    How to Read These Results
                </summary>
                <div class="px-6 pb-6 border-t border-slate-100 prose prose-sm max-w-none">
                    <div class="grid md:grid-cols-2 lg:grid-cols-3 gap-6 mt-4">
                        <div class="bg-slate-50 p-4 rounded-lg">
                            <h4 class="font-semibold text-slate-700 mb-2">Primary Metrics</h4>
                            <ul class="text-sm space-y-1">
                                <li><strong>F0.5:</strong> Precision-weighted score (primary metric)</li>
                                <li><strong>MCC:</strong> Overall correlation, robust to class imbalance</li>
                                <li><strong>Precision:</strong> When proposing a match, how often correct?</li>
                                <li><strong>Recall:</strong> Of all real matches, how many found?</li>
                            </ul>
                        </div>
                        <div class="bg-blue-50 p-4 rounded-lg border border-blue-200">
                            <h4 class="font-semibold text-blue-800 mb-2">MCC Decision Thresholds</h4>
                            <ul class="text-sm space-y-1 text-blue-900">
                                <li><strong>MCC &gt; 0.5:</strong> Practically useful performance</li>
                                <li><strong>MCC 0.3-0.5:</strong> Learning patterns, may need augmentation</li>
                                <li><strong>MCC &lt; 0.3:</strong> Limited predictive value</li>
                                <li><strong>MCC = 0:</strong> No better than random</li>
                            </ul>
                        </div>
                        <div class="bg-amber-50 p-4 rounded-lg border border-amber-200">
                            <h4 class="font-semibold text-amber-800 mb-2">Class Imbalance Note</h4>
                            <ul class="text-sm space-y-1 text-amber-900">
                                <li>PDP: 29 positives vs 112 negatives (20%/80%)</li>
                                <li>CDTL: 66 positives vs 73 negatives (47%/53%)</li>
                                <li><strong>Accuracy can be misleading</strong> — always predicting "no match" gives ~80% accuracy on PDP</li>
                                <li>Use MCC and F0.5 for reliable comparison</li>
                            </ul>
                        </div>
                        <div class="bg-slate-50 p-4 rounded-lg">
                            <h4 class="font-semibold text-slate-700 mb-2">Threshold Scales Differ</h4>
                            <ul class="text-sm space-y-1">
                                {threshold_notes_html}
                            </ul>
                        </div>
                        <div class="bg-slate-50 p-4 rounded-lg">
                            <h4 class="font-semibold text-slate-700 mb-2">Chart Interactions</h4>
                            <ul class="text-sm space-y-1">
                                <li><strong>Hover:</strong> See exact values</li>
                                <li><strong>Click legend:</strong> Toggle series visibility</li>
                                <li><strong>Drag:</strong> Zoom into region</li>
                                <li><strong>Double-click:</strong> Reset zoom</li>
                            </ul>
                        </div>
                    </div>
                </div>
            </details>
        </section>

        <!-- Summary Table -->
        <section class="mb-10">
            <h2 class="text-xl font-bold text-blue-600 mb-4 pb-2 border-b border-slate-200">Summary</h2>
            <div class="bg-white rounded-lg shadow overflow-x-auto">
                <table class="w-full text-sm">
                    <thead class="bg-slate-50">
                        <tr>
                            <th class="px-4 py-3 text-left font-semibold">Model</th>
                            <th class="px-4 py-3 text-left font-semibold">Tier</th>
                            <th class="px-4 py-3 text-left font-semibold">Var</th>
                            <th class="px-4 py-3 text-left font-semibold">Schema</th>
                            <th class="px-4 py-3 text-right font-semibold">F0.5</th>
                            <th class="px-4 py-3 text-right font-semibold">MCC</th>
                            <th class="px-4 py-3 text-right font-semibold">Precision</th>
                            <th class="px-4 py-3 text-right font-semibold">Recall</th>
                            <th class="px-4 py-3 text-right font-semibold" title="Type Classification Accuracy">Type Acc</th>
                            <th class="px-4 py-3 text-right font-semibold" title="Transform Detection Accuracy">Xform Acc</th>
                            <th class="px-4 py-3 text-right font-semibold">Cost</th>
                        </tr>
                    </thead>
                    <tbody id="summary-table-body">
                    </tbody>
                </table>
            </div>
        </section>

        <!-- All Models Summary -->
        <section class="mb-10">
            <h2 class="text-xl font-bold text-blue-600 mb-4 pb-2 border-b border-slate-200">All Models Summary</h2>

            <!-- Key Metrics Comparison (F0.5 and MCC) - All Tiers -->
            <div class="bg-white rounded-lg shadow p-4 mb-6">
                <h3 class="font-semibold text-slate-700 mb-2">Key Metrics by Method (All Tiers)</h3>
                <p class="text-xs text-slate-500 mb-2">F0.5 (comparison metric) and MCC (viability metric) at optimal threshold. Higher is better. Embedding models (E-*) use best threshold; LLM models (L-*) single-shot.</p>
                <div id="best-metrics-bars" class="chart-container"></div>
            </div>
        </section>

        <!-- Tier 1 Charts -->
        <section class="mb-10">
            <h2 class="text-xl font-bold text-blue-600 mb-4 pb-2 border-b border-slate-200">Tier 1: Embedding Methods</h2>

            <!-- 2. MCC vs Threshold (key decision metric) -->
            <div class="grid lg:grid-cols-2 gap-6 mb-6">
                <div class="bg-white rounded-lg shadow p-4">
                    <h3 class="font-semibold text-slate-700 mb-2">MCC vs Threshold (PDP)</h3>
                    <p class="text-xs text-slate-500 mb-2">Matthews Correlation Coefficient. Reference lines at 0.3 and 0.5.</p>
                    <div id="mcc-threshold-pdp" class="chart-container"></div>
                </div>
                <div class="bg-white rounded-lg shadow p-4">
                    <h3 class="font-semibold text-slate-700 mb-2">MCC vs Threshold (CDTL)</h3>
                    <p class="text-xs text-slate-500 mb-2">Matthews Correlation Coefficient. Reference lines at 0.3 and 0.5.</p>
                    <div id="mcc-threshold-cdtl" class="chart-container"></div>
                </div>
            </div>

            <!-- 3. Metrics Heatmap (comprehensive view) -->
            <div class="grid lg:grid-cols-2 gap-6 mb-6">
                <div class="bg-white rounded-lg shadow p-4">
                    <h3 class="font-semibold text-slate-700 mb-2">Metrics at Optimal Threshold (PDP)</h3>
                    <p class="text-xs text-slate-500 mb-2">All metrics at each method's best F0.5 threshold.</p>
                    <div id="heatmap-pdp" class="chart-container"></div>
                </div>
                <div class="bg-white rounded-lg shadow p-4">
                    <h3 class="font-semibold text-slate-700 mb-2">Metrics at Optimal Threshold (CDTL)</h3>
                    <p class="text-xs text-slate-500 mb-2">All metrics at each method's best F0.5 threshold.</p>
                    <div id="heatmap-cdtl" class="chart-container"></div>
                </div>
            </div>

            <!-- 4. F0.5 vs Threshold (threshold sensitivity) - collapsible -->
            <details class="mb-6">
                <summary class="cursor-pointer text-slate-600 hover:text-slate-800 font-medium py-2">
                    Show F0.5 vs Threshold (threshold sensitivity details)
                </summary>
                <div class="grid lg:grid-cols-2 gap-6 mt-4">
                    <div class="bg-white rounded-lg shadow p-4">
                        <h3 class="font-semibold text-slate-700 mb-2">F0.5 vs Threshold (PDP)</h3>
                        <p class="text-xs text-slate-500 mb-2">How F0.5 changes across thresholds. Target line at 0.5.</p>
                        <div id="f05-threshold-pdp" class="chart-container"></div>
                    </div>
                    <div class="bg-white rounded-lg shadow p-4">
                        <h3 class="font-semibold text-slate-700 mb-2">F0.5 vs Threshold (CDTL)</h3>
                        <p class="text-xs text-slate-500 mb-2">How F0.5 changes across thresholds. Target line at 0.5.</p>
                        <div id="f05-threshold-cdtl" class="chart-container"></div>
                    </div>
                </div>
            </details>

            <!-- 5. Precision-Recall Curves (detailed tradeoff) -->
            <div class="grid lg:grid-cols-2 gap-6 mb-6">
                <div class="bg-white rounded-lg shadow p-4">
                    <h3 class="font-semibold text-slate-700 mb-2">Precision-Recall Curve (PDP)</h3>
                    <p class="text-xs text-slate-500 mb-2">Tradeoff between precision and recall across thresholds.</p>
                    <div id="pr-curves-pdp" class="chart-container"></div>
                </div>
                <div class="bg-white rounded-lg shadow p-4">
                    <h3 class="font-semibold text-slate-700 mb-2">Precision-Recall Curve (CDTL)</h3>
                    <p class="text-xs text-slate-500 mb-2">Tradeoff between precision and recall across thresholds.</p>
                    <div id="pr-curves-cdtl" class="chart-container"></div>
                </div>
            </div>

            <!-- 6. Confusion Breakdown (detailed counts) - full width, one per row -->
            <div class="bg-white rounded-lg shadow p-4 mb-6">
                <h3 class="font-semibold text-slate-700 mb-2">Confusion Breakdown (PDP)</h3>
                <p class="text-xs text-slate-500 mb-2">TP/FP/FN/TN distribution (%) at each threshold.</p>
                <div id="confusion-pdp" class="chart-container"></div>
            </div>
            <div class="bg-white rounded-lg shadow p-4 mb-6">
                <h3 class="font-semibold text-slate-700 mb-2">Confusion Breakdown (CDTL)</h3>
                <p class="text-xs text-slate-500 mb-2">TP/FP/FN/TN distribution (%) at each threshold.</p>
                <div id="confusion-cdtl" class="chart-container"></div>
            </div>

            <!-- 7. Accuracy vs Threshold (context, not primary) -->
            <details class="mb-6">
                <summary class="cursor-pointer text-slate-600 hover:text-slate-800 font-medium py-2">
                    Show Accuracy vs Threshold (less reliable with class imbalance)
                </summary>
                <div class="grid lg:grid-cols-2 gap-6 mt-4">
                    <div class="bg-white rounded-lg shadow p-4">
                        <h3 class="font-semibold text-slate-700 mb-2">Accuracy vs Threshold (PDP)</h3>
                        <p class="text-xs text-slate-500 mb-2">Baseline ~79% (always predicting "no match").</p>
                        <div id="acc-threshold-pdp" class="chart-container"></div>
                    </div>
                    <div class="bg-white rounded-lg shadow p-4">
                        <h3 class="font-semibold text-slate-700 mb-2">Accuracy vs Threshold (CDTL)</h3>
                        <p class="text-xs text-slate-500 mb-2">Baseline ~54% (always predicting "no match").</p>
                        <div id="acc-threshold-cdtl" class="chart-container"></div>
                    </div>
                </div>
            </details>
        </section>

        <!-- Tier 2/3 Charts -->
        <section class="mb-10">
            <h2 class="text-xl font-bold text-blue-600 mb-4 pb-2 border-b border-slate-200">Tier 2/3: LLM Methods</h2>

            <!-- 1. Standard vs Batch Comparison -->
            <div class="bg-white rounded-lg shadow p-4 mb-6">
                <h3 class="font-semibold text-slate-700 mb-2">Standard vs Batch Comparison</h3>
                <p class="text-xs text-slate-500 mb-2">Comparing field-by-field (standard) vs all-fields-at-once (batch) mapping for both PDP and CDTL schemas. Batch is typically 10-20x cheaper.</p>
                <div class="space-y-6">
                    <div>
                        <h4 class="text-xs font-medium text-slate-600 mb-1 text-center">MCC by Model</h4>
                        <div id="batch-comparison-mcc" class="chart-container"></div>
                    </div>
                    <div>
                        <h4 class="text-xs font-medium text-slate-600 mb-1 text-center">MCC Change (Batch − Standard)</h4>
                        <div id="batch-delta-mcc" class="chart-container"></div>
                    </div>
                </div>
            </div>

            <!-- 2. F0.5 Standard vs Batch Comparison -->
            <div class="bg-white rounded-lg shadow p-4 mb-6">
                <h3 class="font-semibold text-slate-700 mb-2">F0.5: Standard vs Batch</h3>
                <p class="text-xs text-slate-500 mb-2">Comparing field-by-field (standard) vs all-fields-at-once (batch) mapping for both PDP and CDTL schemas. Batch is typically much cheaper.</p>
                <div id="llm-metrics-bars" class="chart-container"></div>
            </div>

            <!-- 2. Cost vs Performance -->
            <div class="bg-white rounded-lg shadow p-4 mb-6">
                <h3 class="font-semibold text-slate-700 mb-2">Cost vs Performance</h3>
                <p class="text-xs text-slate-500 mb-2">F0.5 score plotted against total cost. Ideal models are top-left (high performance, low cost).</p>
                <div id="cost-vs-performance" class="chart-container"></div>
            </div>

            <!-- 3. Type Classification and Transform Detection -->
            <div class="grid lg:grid-cols-2 gap-6 mb-6">
                <div class="bg-white rounded-lg shadow p-4">
                    <h3 class="font-semibold text-slate-700 mb-2">Type Classification Accuracy</h3>
                    <p class="text-xs text-slate-500 mb-2">Accuracy at classifying mapping types (CLEAN_MATCH, SPLIT, MERGE, NO_MATCH). Evaluated on correct pairings only.</p>
                    <div id="type-classification" class="chart-container"></div>
                </div>
                <div class="bg-white rounded-lg shadow p-4">
                    <h3 class="font-semibold text-slate-700 mb-2">Transform Detection</h3>
                    <p class="text-xs text-slate-500 mb-2">Accuracy, precision, and recall for detecting if transforms are required. Evaluated on correct pairings only.</p>
                    <div id="transform-detection" class="chart-container"></div>
                </div>
            </div>

            <!-- 4. LLM Metrics Heatmaps -->
            <div class="bg-white rounded-lg shadow p-4 mb-6">
                <h3 class="font-semibold text-slate-700 mb-2">LLM Metrics Heatmaps</h3>
                <p class="text-xs text-slate-500 mb-4">All key metrics comparing Standard vs Batch for each schema.</p>

                <!-- PDP Row -->
                <h4 class="text-sm font-medium text-slate-600 mb-2">PDP Schema</h4>
                <div class="grid lg:grid-cols-2 gap-4 mb-6">
                    <div>
                        <p class="text-xs text-slate-500 mb-1 text-center">Standard</p>
                        <div id="llm-heatmap-pdp-std" class="chart-container"></div>
                    </div>
                    <div>
                        <p class="text-xs text-slate-500 mb-1 text-center">Batch</p>
                        <div id="llm-heatmap-pdp-batch" class="chart-container"></div>
                    </div>
                </div>

                <!-- CDTL Row -->
                <h4 class="text-sm font-medium text-slate-600 mb-2">CDTL Schema</h4>
                <div class="grid lg:grid-cols-2 gap-4">
                    <div>
                        <p class="text-xs text-slate-500 mb-1 text-center">Standard</p>
                        <div id="llm-heatmap-cdtl-std" class="chart-container"></div>
                    </div>
                    <div>
                        <p class="text-xs text-slate-500 mb-1 text-center">Batch</p>
                        <div id="llm-heatmap-cdtl-batch" class="chart-container"></div>
                    </div>
                </div>
            </div>
        </section>

        <!-- Other Experiments -->
        <section class="mb-10">
            <h2 class="text-xl font-bold text-blue-600 mb-4 pb-2 border-b border-slate-200">Other Experiments</h2>
            <div id="other-experiments-container" class="space-y-2"></div>
        </section>

        <!-- Interpretation Reports -->
        <section class="mb-10">
            <h2 class="text-xl font-bold text-blue-600 mb-4 pb-2 border-b border-slate-200">Interpretation Reports</h2>
            <div id="interpretation-reports-container" class="space-y-2"></div>
        </section>

        <!-- Documentation -->
        <section class="mb-10">
            <h2 class="text-xl font-bold text-blue-600 mb-4 pb-2 border-b border-slate-200">Documentation</h2>
            <div id="docs-container" class="space-y-2"></div>
        </section>

        <!-- Footer -->
        <footer class="text-center text-slate-500 text-sm pt-6 border-t border-slate-200">
            Ed-Schema Project | DataKind | Interactive report powered by Plotly.js
        </footer>
    </div>

    <script>
    // Embedded data
    const RUNS = {runs_json};
    const COLORS = {colors_json};
    const SHORT_BY_ID = {short_by_id_json};
    const DOCS = {docs_json};
    const SCHEMA_STATS = {schema_stats_json};

    // Plotly default layout
    const defaultLayout = {{
        margin: {{ t: 30, r: 30, b: 50, l: 60 }},
        font: {{ family: 'system-ui, sans-serif', size: 12 }},
        hovermode: 'closest',
        plot_bgcolor: 'white',
        paper_bgcolor: 'white',
        xaxis: {{ gridcolor: '#e2e8f0', zerolinecolor: '#e2e8f0' }},
        yaxis: {{ gridcolor: '#e2e8f0', zerolinecolor: '#e2e8f0' }},
    }};

    const defaultConfig = {{
        responsive: true,
        displayModeBar: true,
        modeBarButtonsToRemove: ['lasso2d', 'select2d'],
    }};

    // Helper: Get short label for model (e.g., "E-01 Fuzzy" or "L-03 Haiku (batch)")
    function getModelLabel(run) {{
        const shortNames = {{
            'Fuzzy Matching': 'Fuzzy',
            'Static Embedding': 'Static',
            'Sentence Transformer A': 'MiniLM',
            'Sentence Transformer B': 'BGE',
            'Claude Haiku 4.5': 'Haiku',
            'Claude Haiku 4.5 (Batch)': 'Haiku',
            'Claude Sonnet 4.5': 'Sonnet',
            'Claude Sonnet 4.5 (Batch)': 'Sonnet',
            'Claude Opus 4.5': 'Opus',
            'Gemini Flash 3': 'Flash',
            'Gemini Flash 3 (Batch)': 'Flash',
            'Gemini Pro 3': 'Gemini Pro',
            'Gemini Pro 3 (Batch)': 'Gemini Pro',
            'GPT OSS 120b': 'GPT-OSS',
            'GPT OSS 120b (Batch)': 'GPT-OSS',
            'GPT-5-mini': 'GPT-mini',
            'GPT-5-mini (Batch)': 'GPT-mini',
            'GPT-5.2': 'GPT-5.2',
            'GPT-5.2 (Batch)': 'GPT-5.2',
            'Llama 4 Scout': 'Llama',
            'Llama 4 Maverick': 'Maverick',
            'Llama 4 Maverick (Batch)': 'Maverick',
        }};
        const short = shortNames[run.model_name] || SHORT_BY_ID[run.model_id] || run.model_name;
        const suffix = run.variant === 'batch' ? ' (batch)' : (run.variant === 't2s' ? ' (t2s)' : '');
        return `${{run.model_id}} ${{short}}${{suffix}}`;
    }}

    // Helper: Get runs by schema with threshold results
    function getThresholdRuns(schema) {{
        return RUNS.filter(r => r.schema === schema && r.threshold_results);
    }}

    // Helper: Get best metrics for a run
    function getBestMetrics(run) {{
        if (!run.threshold_results) return null;
        let best = null;
        let bestF05 = -1;
        for (const [t, m] of Object.entries(run.threshold_results)) {{
            if (m.f05 > bestF05) {{
                bestF05 = m.f05;
                best = {{ ...m, threshold: parseFloat(t) }};
            }}
        }}
        return best;
    }}

    // Render summary table
    function renderSummaryTable() {{
        const tbody = document.getElementById('summary-table-body');
        const sorted = [...RUNS].sort((a, b) => {{
            if (a.tier !== b.tier) return (a.tier || 0) - (b.tier || 0);
            return a.model_id.localeCompare(b.model_id);
        }});

        for (const run of sorted) {{
            const best = getBestMetrics(run);
            const f05 = best?.f05 ?? run.f05 ?? 0;
            const prec = best?.precision ?? run.precision ?? 0;
            const rec = best?.recall ?? run.recall ?? 0;
            const label = getModelLabel(run);

            // Calculate MCC
            let mcc = best?.mcc ?? run.mcc ?? 0;
            if (!mcc && best?.confusion) {{
                const {{ tp, tn, fp, fn }} = best.confusion;
                const num = (tp * tn) - (fp * fn);
                const denom = Math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn));
                mcc = denom > 0 ? num / denom : 0;
            }}

            // Tier 2/3 metrics
            const t2 = run.tier2_metrics;
            const typeAcc = t2?.type_accuracy != null ? t2.type_accuracy.toFixed(3) : '-';
            const xformAcc = t2?.transform_accuracy != null ? t2.transform_accuracy.toFixed(3) : '-';

            const cost = run.total_usd ? `$${{run.total_usd.toFixed(2)}}` : 'Free';
            const tierClass = {{
                1: 'bg-violet-100 text-violet-700',
                2: 'bg-green-100 text-green-700',
                3: 'bg-red-100 text-red-700'
            }}[run.tier] || 'bg-slate-100 text-slate-700';
            const schemaClass = run.schema === 'pdp'
                ? 'bg-blue-100 text-blue-700'
                : 'bg-orange-100 text-orange-700';
            const variantClass = {{
                'standard': 'bg-slate-100 text-slate-600',
                'batch': 'bg-emerald-100 text-emerald-700',
                't2s': 'bg-amber-100 text-amber-700'
            }}[run.variant] || 'bg-slate-100 text-slate-600';
            const variantLabel = run.variant === 'standard' ? 'std' : run.variant;

            tbody.innerHTML += `
                <tr class="border-t border-slate-100 hover:bg-slate-50">
                    <td class="px-4 py-3 font-medium">${{label}}</td>
                    <td class="px-4 py-3"><span class="px-2 py-1 rounded text-xs font-medium ${{tierClass}}">Tier ${{run.tier || '?'}}</span></td>
                    <td class="px-4 py-3"><span class="px-2 py-1 rounded text-xs font-medium ${{variantClass}}">${{variantLabel}}</span></td>
                    <td class="px-4 py-3"><span class="px-2 py-1 rounded text-xs font-medium ${{schemaClass}}">${{run.schema.toUpperCase()}}</span></td>
                    <td class="px-4 py-3 text-right font-mono">${{f05.toFixed(3)}}</td>
                    <td class="px-4 py-3 text-right font-mono">${{mcc.toFixed(3)}}</td>
                    <td class="px-4 py-3 text-right font-mono">${{prec.toFixed(3)}}</td>
                    <td class="px-4 py-3 text-right font-mono">${{rec.toFixed(3)}}</td>
                    <td class="px-4 py-3 text-right font-mono">${{typeAcc}}</td>
                    <td class="px-4 py-3 text-right font-mono">${{xformAcc}}</td>
                    <td class="px-4 py-3 text-right">${{cost}}</td>
                </tr>
            `;
        }}
    }}

    // PR Curves
    function renderPRCurves(schema, elementId) {{
        let runs = getThresholdRuns(schema);
        if (!runs.length) {{
            document.getElementById(elementId).innerHTML = '<p class="text-slate-400 text-center py-10">No data</p>';
            return;
        }}
        // Sort by model_id (E-01, E-02, E-03, E-04)
        runs = [...runs].sort((a, b) => a.model_id.localeCompare(b.model_id));

        const traces = runs.map(run => {{
            const thresholds = Object.keys(run.threshold_results).sort((a,b) => parseFloat(a) - parseFloat(b));
            const label = getModelLabel(run);
            return {{
                x: thresholds.map(t => run.threshold_results[t].recall),
                y: thresholds.map(t => run.threshold_results[t].precision),
                mode: 'lines+markers',
                name: label,
                line: {{ color: COLORS.methods[run.model_id] || '#666' }},
                marker: {{ size: 8 }},
                hovertemplate: `${{label}}<br>Recall: %{{x:.3f}}<br>Precision: %{{y:.3f}}<extra></extra>`,
            }};
        }});

        Plotly.newPlot(elementId, traces, {{
            ...defaultLayout,
            xaxis: {{ ...defaultLayout.xaxis, title: {{ text: 'Recall', standoff: 10 }}, range: [0, 1] }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'Precision', standoff: 10 }}, range: [0, 1] }},
            legend: {{ x: 1, xanchor: 'right', y: 1 }},
        }}, defaultConfig);
    }}

    // F0.5 vs Threshold
    function renderF05Threshold(schema, elementId) {{
        let runs = getThresholdRuns(schema);
        if (!runs.length) {{
            document.getElementById(elementId).innerHTML = '<p class="text-slate-400 text-center py-10">No data</p>';
            return;
        }}
        // Sort by model_id (E-01, E-02, E-03, E-04)
        runs = [...runs].sort((a, b) => a.model_id.localeCompare(b.model_id));

        const traces = runs.map(run => {{
            const thresholds = Object.keys(run.threshold_results).sort((a,b) => parseFloat(a) - parseFloat(b));
            const label = getModelLabel(run);
            return {{
                x: thresholds.map(t => parseFloat(t)),
                y: thresholds.map(t => run.threshold_results[t].f05),
                mode: 'lines+markers',
                name: label,
                line: {{ color: COLORS.methods[run.model_id] || '#666' }},
                marker: {{ size: 8, symbol: 'square' }},
                hovertemplate: `${{label}}<br>Threshold: %{{x:.2f}}<br>F0.5: %{{y:.3f}}<extra></extra>`,
            }};
        }});

        // Add target line
        traces.push({{
            x: [0.4, 1],
            y: [0.5, 0.5],
            mode: 'lines',
            name: 'Target (0.5)',
            line: {{ color: '#94a3b8', dash: 'dot' }},
            hoverinfo: 'skip',
        }});

        Plotly.newPlot(elementId, traces, {{
            ...defaultLayout,
            xaxis: {{ ...defaultLayout.xaxis, title: {{ text: 'Threshold', standoff: 10 }}, range: [0.45, 1] }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'F0.5 Score', standoff: 10 }}, range: [0, 1] }},
            legend: {{ x: 1, xanchor: 'right', y: 1 }},
        }}, defaultConfig);
    }}

    // MCC vs Threshold
    function renderMCCThreshold(schema, elementId) {{
        let runs = getThresholdRuns(schema);
        if (!runs.length) {{
            document.getElementById(elementId).innerHTML = '<p class="text-slate-400 text-center py-10">No data</p>';
            return;
        }}
        // Sort by model_id (E-01, E-02, E-03, E-04)
        runs = [...runs].sort((a, b) => a.model_id.localeCompare(b.model_id));

        const traces = runs.map(run => {{
            const thresholds = Object.keys(run.threshold_results).sort((a,b) => parseFloat(a) - parseFloat(b));
            const label = getModelLabel(run);
            return {{
                x: thresholds.map(t => parseFloat(t)),
                y: thresholds.map(t => {{
                    const m = run.threshold_results[t];
                    if (m.mcc !== undefined) return m.mcc;
                    const {{ tp, tn, fp, fn }} = m.confusion;
                    const num = (tp * tn) - (fp * fn);
                    const denom = Math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn));
                    return denom > 0 ? num / denom : 0;
                }}),
                mode: 'lines+markers',
                name: label,
                line: {{ color: COLORS.methods[run.model_id] || '#666' }},
                marker: {{ size: 8, symbol: 'diamond' }},
                hovertemplate: `${{label}}<br>Threshold: %{{x:.2f}}<br>MCC: %{{y:.3f}}<extra></extra>`,
            }};
        }});

        // Add reference lines for MCC thresholds
        traces.push({{
            x: [0.4, 1],
            y: [0, 0],
            mode: 'lines',
            name: 'Random (0)',
            line: {{ color: '#94a3b8', dash: 'dot' }},
            hoverinfo: 'skip',
        }});
        traces.push({{
            x: [0.4, 1],
            y: [0.3, 0.3],
            mode: 'lines',
            name: 'Learning (0.3)',
            line: {{ color: '#f59e0b', dash: 'dash' }},
            hoverinfo: 'skip',
        }});
        traces.push({{
            x: [0.4, 1],
            y: [0.5, 0.5],
            mode: 'lines',
            name: 'Useful (0.5)',
            line: {{ color: '#22c55e', dash: 'dash' }},
            hoverinfo: 'skip',
        }});

        Plotly.newPlot(elementId, traces, {{
            ...defaultLayout,
            xaxis: {{ ...defaultLayout.xaxis, title: {{ text: 'Threshold', standoff: 10 }}, range: [0.45, 1] }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'MCC', standoff: 10 }}, range: [-0.2, 1] }},
            legend: {{ x: 1, xanchor: 'right', y: 1 }},
        }}, defaultConfig);
    }}

    // Accuracy vs Threshold
    function renderAccThreshold(schema, elementId) {{
        let runs = getThresholdRuns(schema);
        if (!runs.length) {{
            document.getElementById(elementId).innerHTML = '<p class="text-slate-400 text-center py-10">No data</p>';
            return;
        }}
        // Sort by model_id (E-01, E-02, E-03, E-04)
        runs = [...runs].sort((a, b) => a.model_id.localeCompare(b.model_id));

        const traces = runs.map(run => {{
            const thresholds = Object.keys(run.threshold_results).sort((a,b) => parseFloat(a) - parseFloat(b));
            const label = getModelLabel(run);
            return {{
                x: thresholds.map(t => parseFloat(t)),
                y: thresholds.map(t => {{
                    const {{ tp, tn, fp, fn }} = run.threshold_results[t].confusion;
                    return (tp + tn) / (tp + tn + fp + fn);
                }}),
                mode: 'lines+markers',
                name: label,
                line: {{ color: COLORS.methods[run.model_id] || '#666' }},
                marker: {{ size: 8, symbol: 'square' }},
                hovertemplate: `${{label}}<br>Threshold: %{{x:.2f}}<br>Accuracy: %{{y:.3f}}<extra></extra>`,
            }};
        }});

        // Baseline differs by schema - computed from gold data
        const baseline = SCHEMA_STATS[schema]?.baseline_accuracy ?? 0.5;
        traces.push({{
            x: [0.4, 1],
            y: [baseline, baseline],
            mode: 'lines',
            name: `Baseline (${{(baseline*100).toFixed(0)}}%)`,
            line: {{ color: '#94a3b8', dash: 'dot' }},
            hoverinfo: 'skip',
        }});

        Plotly.newPlot(elementId, traces, {{
            ...defaultLayout,
            xaxis: {{ ...defaultLayout.xaxis, title: {{ text: 'Threshold', standoff: 10 }}, range: [0.45, 1] }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'Accuracy', standoff: 10 }}, range: [0, 1] }},
            legend: {{ x: 1, xanchor: 'right', y: 1 }},
        }}, defaultConfig);
    }}

    // Key Metrics Bars (F0.5 and MCC side by side)
    function renderKeyMetricsBars() {{
        const modelIds = [...new Set(RUNS.map(r => r.model_id))].sort();

        // Build labels map
        const labels = modelIds.map(id => {{
            const run = RUNS.find(r => r.model_id === id);
            return run ? getModelLabel(run) : id;
        }});

        // Get F0.5 and MCC for each schema
        // Works for both embedding (threshold_results) and LLM (direct metrics) runs
        const getMetrics = (schema) => {{
            return modelIds.map(id => {{
                const run = RUNS.find(r => r.model_id === id && r.schema === schema);
                if (!run) return {{ f05: 0, mcc: 0 }};

                // Try threshold-based metrics first (embedding models)
                const best = getBestMetrics(run);
                if (best) {{
                    let mcc = best.mcc;
                    if (mcc === undefined && best.confusion) {{
                        const {{ tp, tn, fp, fn }} = best.confusion;
                        const num = (tp * tn) - (fp * fn);
                        const denom = Math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn));
                        mcc = denom > 0 ? num / denom : 0;
                    }}
                    return {{ f05: best.f05 ?? 0, mcc: mcc ?? 0 }};
                }}

                // Fall back to direct metrics (LLM models)
                return {{ f05: run.f05 ?? 0, mcc: run.mcc ?? 0 }};
            }});
        }};

        const pdpMetrics = getMetrics('pdp');
        const cdtlMetrics = getMetrics('cdtl');

        const traces = [
            {{
                x: labels,
                y: pdpMetrics.map(m => m.f05),
                name: 'PDP F0.5',
                type: 'bar',
                marker: {{ color: COLORS.pdp }},
                hovertemplate: '%{{x}}<br>PDP F0.5: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: pdpMetrics.map(m => m.mcc),
                name: 'PDP MCC',
                type: 'bar',
                marker: {{ color: COLORS.pdp, pattern: {{ shape: '/' }} }},
                hovertemplate: '%{{x}}<br>PDP MCC: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: cdtlMetrics.map(m => m.f05),
                name: 'CDTL F0.5',
                type: 'bar',
                marker: {{ color: COLORS.cdtl }},
                hovertemplate: '%{{x}}<br>CDTL F0.5: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: cdtlMetrics.map(m => m.mcc),
                name: 'CDTL MCC',
                type: 'bar',
                marker: {{ color: COLORS.cdtl, pattern: {{ shape: '/' }} }},
                hovertemplate: '%{{x}}<br>CDTL MCC: %{{y:.3f}}<extra></extra>',
            }}
        ];

        // Add MCC reference lines
        traces.push({{
            x: [labels[0], labels[labels.length-1]],
            y: [0.3, 0.3],
            mode: 'lines',
            name: 'MCC 0.3 (learning)',
            line: {{ color: '#f59e0b', dash: 'dash', width: 2 }},
            hoverinfo: 'skip',
        }});
        traces.push({{
            x: [labels[0], labels[labels.length-1]],
            y: [0.5, 0.5],
            mode: 'lines',
            name: 'MCC 0.5 (useful)',
            line: {{ color: '#22c55e', dash: 'dash', width: 2 }},
            hoverinfo: 'skip',
        }});

        Plotly.newPlot('best-metrics-bars', traces, {{
            ...defaultLayout,
            barmode: 'group',
            xaxis: {{ ...defaultLayout.xaxis, title: {{ text: 'Method', standoff: 10 }} }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'Score', standoff: 10 }}, range: [0, 1] }},
            legend: {{ x: 0.5, xanchor: 'center', y: -0.15, orientation: 'h' }},
            margin: {{ t: 30, r: 30, b: 100, l: 60 }},
        }}, defaultConfig);
    }}

    // Metrics Heatmap
    function renderHeatmap(schema, elementId) {{
        let runs = getThresholdRuns(schema);
        if (!runs.length) {{
            document.getElementById(elementId).innerHTML = '<p class="text-slate-400 text-center py-10">No data</p>';
            return;
        }}
        // Sort by model_id (E-01, E-02, E-03, E-04)
        runs = [...runs].sort((a, b) => a.model_id.localeCompare(b.model_id));

        const metrics = ['precision', 'recall', 'f05', 'mcc', 'specificity'];
        const metricLabels = ['Precision', 'Recall', 'F0.5', 'MCC', 'Specificity'];
        const modelLabels = runs.map(r => getModelLabel(r));

        const z = runs.map(run => {{
            const best = getBestMetrics(run);
            if (!best) return metrics.map(() => 0);

            const {{ tp, tn, fp, fn }} = best.confusion;
            const mcc = (() => {{
                const num = (tp * tn) - (fp * fn);
                const denom = Math.sqrt((tp+fp)*(tp+fn)*(tn+fp)*(tn+fn));
                return denom > 0 ? num / denom : 0;
            }})();
            const specificity = (tn + fp) > 0 ? tn / (tn + fp) : 0;

            return [best.precision, best.recall, best.f05, mcc, specificity];
        }});

        // Custom text for hover
        const text = z.map((row, i) => row.map((val, j) => `${{modelLabels[i]}}<br>${{metricLabels[j]}}: ${{val.toFixed(3)}}`));

        Plotly.newPlot(elementId, [{{
            z: z,
            x: metricLabels,
            y: modelLabels,
            type: 'heatmap',
            colorscale: [[0, '#ef4444'], [0.5, '#fef3c7'], [1, '#22c55e']],
            zmin: 0,
            zmax: 1,
            text: text,
            hovertemplate: '%{{text}}<extra></extra>',
            showscale: true,
        }}], {{
            ...defaultLayout,
            xaxis: {{ ...defaultLayout.xaxis, title: {{ text: 'Metric', standoff: 10 }}, side: 'bottom' }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'Model', standoff: 10 }}, autorange: 'reversed' }},
            annotations: z.flatMap((row, i) => row.map((val, j) => ({{
                x: metricLabels[j],
                y: modelLabels[i],
                text: val.toFixed(2),
                showarrow: false,
                font: {{ color: val < 0.3 || val > 0.7 ? 'white' : 'black', size: 11 }}
            }})))
        }}, defaultConfig);
    }}

    // Confusion Breakdown (normalized to %)
    function renderConfusion(schema, elementId) {{
        let runs = getThresholdRuns(schema);
        if (!runs.length) {{
            document.getElementById(elementId).innerHTML = '<p class="text-slate-400 text-center py-10">No data</p>';
            return;
        }}

        // Sort by model_id (E-01, E-02, E-03, E-04)
        runs = [...runs].sort((a, b) => a.model_id.localeCompare(b.model_id));

        // Use 1 row, all methods side by side
        const n = runs.length;

        // Create subplot for each method
        const traces = [];
        runs.forEach((run, idx) => {{
            const thresholdStrs = Object.keys(run.threshold_results).sort((a,b) => parseFloat(a) - parseFloat(b));
            const thresholds = thresholdStrs.map(t => parseFloat(t));

            // Calculate bar width based on minimum gap between thresholds (so bars touch)
            let minGap = 1;
            for (let i = 1; i < thresholds.length; i++) {{
                const gap = thresholds[i] - thresholds[i-1];
                if (gap < minGap) minGap = gap;
            }}
            const barWidth = minGap;  // Width equals minimum gap so bars touch

            // Calculate percentages
            const tpPct = [], fpPct = [], fnPct = [], tnPct = [];
            thresholdStrs.forEach(t => {{
                const c = run.threshold_results[t].confusion;
                const total = c.tp + c.fp + c.fn + c.tn;
                tpPct.push(total > 0 ? (c.tp / total) * 100 : 0);
                fpPct.push(total > 0 ? (c.fp / total) * 100 : 0);
                fnPct.push(total > 0 ? (c.fn / total) * 100 : 0);
                tnPct.push(total > 0 ? (c.tn / total) * 100 : 0);
            }});

            // Plotly axis naming: first is 'x'/'y', rest are 'x2'/'y2', 'x3'/'y3', etc.
            const xaxis = idx === 0 ? 'x' : `x${{idx+1}}`;
            const yaxis = idx === 0 ? 'y' : `y${{idx+1}}`;
            const label = getModelLabel(run);

            // Use numeric x-values with calculated width so bars touch
            traces.push(
                {{ x: thresholds, y: tpPct, name: 'TP', type: 'bar', width: barWidth, marker: {{ color: '#22c55e' }}, legendgroup: 'tp', showlegend: idx === 0, xaxis: xaxis, yaxis: yaxis, hovertemplate: `${{label}}<br>T=%{{x}}<br>TP: %{{y:.1f}}%<extra></extra>` }},
                {{ x: thresholds, y: fpPct, name: 'FP', type: 'bar', width: barWidth, marker: {{ color: '#ef4444' }}, legendgroup: 'fp', showlegend: idx === 0, xaxis: xaxis, yaxis: yaxis, hovertemplate: `${{label}}<br>T=%{{x}}<br>FP: %{{y:.1f}}%<extra></extra>` }},
                {{ x: thresholds, y: fnPct, name: 'FN', type: 'bar', width: barWidth, marker: {{ color: '#f97316' }}, legendgroup: 'fn', showlegend: idx === 0, xaxis: xaxis, yaxis: yaxis, hovertemplate: `${{label}}<br>T=%{{x}}<br>FN: %{{y:.1f}}%<extra></extra>` }},
                {{ x: thresholds, y: tnPct, name: 'TN', type: 'bar', width: barWidth, marker: {{ color: '#94a3b8' }}, legendgroup: 'tn', showlegend: idx === 0, xaxis: xaxis, yaxis: yaxis, hovertemplate: `${{label}}<br>T=%{{x}}<br>TN: %{{y:.1f}}%<extra></extra>` }}
            );
        }});

        // Build layout with 1 row, gaps between subplots, legend below
        const layout = {{
            ...defaultLayout,
            margin: {{ t: 50, r: 20, b: 80, l: 50 }},
            barmode: 'stack',
            bargap: 0,  // No additional gap between bars
            grid: {{ rows: 1, columns: n, pattern: 'independent', xgap: 0.12 }},  // Gap between experiment groups
            legend: {{ x: 0.5, xanchor: 'center', y: -0.25, orientation: 'h' }},
            annotations: runs.map((run, idx) => {{
                const xref = idx === 0 ? 'x domain' : `x${{idx+1}} domain`;
                const yref = idx === 0 ? 'y domain' : `y${{idx+1}} domain`;
                return {{
                    text: `<b>${{getModelLabel(run)}}</b>`,
                    xref: xref,
                    yref: yref,
                    x: 0.5,
                    y: 1.12,
                    showarrow: false,
                    font: {{ size: 11 }}
                }};
            }})
        }};

        // Configure axes - numeric x with proper range padding
        runs.forEach((run, idx) => {{
            const thresholdStrs = Object.keys(run.threshold_results).sort((a,b) => parseFloat(a) - parseFloat(b));
            const thresholds = thresholdStrs.map(t => parseFloat(t));
            const minT = Math.min(...thresholds);
            const maxT = Math.max(...thresholds);
            // Calculate bar width for range padding
            let minGap = 1;
            for (let i = 1; i < thresholds.length; i++) {{
                const gap = thresholds[i] - thresholds[i-1];
                if (gap < minGap) minGap = gap;
            }}
            const pad = minGap / 2;

            const xKey = idx === 0 ? 'xaxis' : `xaxis${{idx+1}}`;
            const yKey = idx === 0 ? 'yaxis' : `yaxis${{idx+1}}`;
            layout[xKey] = {{
                ...defaultLayout.xaxis,
                title: {{ text: 'Threshold', standoff: 5 }},
                tickmode: 'array',
                tickvals: thresholds,
                ticktext: thresholdStrs,
                tickangle: 0,
                range: [minT - pad, maxT + pad]  // Add padding so edge bars aren't cut off
            }};
            layout[yKey] = {{ ...defaultLayout.yaxis, title: idx === 0 ? {{ text: '%', standoff: 5 }} : '', range: [0, 100], showticklabels: idx === 0 }};
        }});

        Plotly.newPlot(elementId, traces, layout, defaultConfig);
    }}

    // Helper: Get LLM runs (Tier 2/3 - those without threshold_results)
    function getLLMRuns(schema = null) {{
        return RUNS.filter(r => !r.threshold_results && r.tier2_metrics && (schema === null || r.schema === schema));
    }}

    // Standard vs Batch Comparison Chart (MCC) - Side by side for each schema
    function renderBatchComparisonChart() {{
        const runs = getLLMRuns();  // All schemas
        if (!runs.length) {{
            document.getElementById('batch-comparison-mcc').innerHTML = '<p class="text-slate-400 text-center py-10">No LLM runs available</p>';
            document.getElementById('batch-delta-mcc').innerHTML = '<p class="text-slate-400 text-center py-10">No LLM runs available</p>';
            return;
        }}

        // Group runs by model_id, variant, and schema
        const modelGroups = {{}};
        runs.forEach(r => {{
            if (!modelGroups[r.model_id]) modelGroups[r.model_id] = {{}};
            if (!modelGroups[r.model_id][r.variant]) modelGroups[r.model_id][r.variant] = {{}};
            modelGroups[r.model_id][r.variant][r.schema] = r;
        }});

        const modelIds = Object.keys(modelGroups).sort();

        const shortNames = SHORT_BY_ID;
        const labels = modelIds.map(id => `${{id}} ${{shortNames[id] || id}}`);

        // Get MCC values for each variant/schema combination
        const stdPdp = modelIds.map(id => modelGroups[id].standard?.pdp?.mcc ?? null);
        const stdCdtl = modelIds.map(id => modelGroups[id].standard?.cdtl?.mcc ?? null);
        const batchPdp = modelIds.map(id => modelGroups[id].batch?.pdp?.mcc ?? null);
        const batchCdtl = modelIds.map(id => modelGroups[id].batch?.cdtl?.mcc ?? null);

        // Calculate deltas per schema
        const deltasPdp = modelIds.map((id, i) => {{
            if (stdPdp[i] === null || batchPdp[i] === null) return null;
            return batchPdp[i] - stdPdp[i];
        }});
        const deltasCdtl = modelIds.map((id, i) => {{
            if (stdCdtl[i] === null || batchCdtl[i] === null) return null;
            return batchCdtl[i] - stdCdtl[i];
        }});

        // 4 bars per model: Std PDP, Std CDTL, Batch PDP, Batch CDTL
        const comparisonTraces = [
            {{
                x: labels,
                y: stdPdp,
                name: 'Std PDP',
                type: 'bar',
                marker: {{ color: '#2563eb' }},
                hovertemplate: '%{{x}}<br>Standard PDP: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: stdCdtl,
                name: 'Std CDTL',
                type: 'bar',
                marker: {{ color: '#60a5fa' }},
                hovertemplate: '%{{x}}<br>Standard CDTL: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: batchPdp,
                name: 'Batch PDP',
                type: 'bar',
                marker: {{ color: '#16a34a' }},
                hovertemplate: '%{{x}}<br>Batch PDP: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: batchCdtl,
                name: 'Batch CDTL',
                type: 'bar',
                marker: {{ color: '#86efac' }},
                hovertemplate: '%{{x}}<br>Batch CDTL: %{{y:.3f}}<extra></extra>',
            }},
        ];

        // Add reference lines for MCC thresholds
        comparisonTraces.push({{
            x: [labels[0], labels[labels.length-1]],
            y: [0.5, 0.5],
            mode: 'lines',
            name: 'Useful (0.5)',
            line: {{ color: '#22c55e', dash: 'dash', width: 2 }},
            hoverinfo: 'skip',
        }});
        comparisonTraces.push({{
            x: [labels[0], labels[labels.length-1]],
            y: [0.3, 0.3],
            mode: 'lines',
            name: 'Learning (0.3)',
            line: {{ color: '#f59e0b', dash: 'dash', width: 2 }},
            hoverinfo: 'skip',
        }});

        Plotly.newPlot('batch-comparison-mcc', comparisonTraces, {{
            ...defaultLayout,
            barmode: 'group',
            xaxis: {{ ...defaultLayout.xaxis, tickangle: -30 }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'MCC', standoff: 10 }}, range: [0, 1] }},
            legend: {{ orientation: 'h', x: 0.5, xanchor: 'center', y: 1.15, font: {{ size: 10 }} }},
            margin: {{ t: 40, r: 20, b: 80, l: 50 }},
        }}, defaultConfig);

        // Delta chart - 2 bars per model (PDP delta, CDTL delta)
        const deltaTraces = [
            {{
                x: labels,
                y: deltasPdp,
                name: 'PDP',
                type: 'bar',
                marker: {{ color: deltasPdp.map(d => d === null ? '#94a3b8' : (d >= 0 ? '#16a34a' : '#dc2626')) }},
                hovertemplate: '%{{x}}<br>PDP Delta: %{{y:+.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: deltasCdtl,
                name: 'CDTL',
                type: 'bar',
                marker: {{ color: deltasCdtl.map(d => d === null ? '#94a3b8' : (d >= 0 ? '#86efac' : '#fca5a5')) }},
                hovertemplate: '%{{x}}<br>CDTL Delta: %{{y:+.3f}}<extra></extra>',
            }},
        ];

        // Add zero line
        deltaTraces.push({{
            x: [labels[0], labels[labels.length-1]],
            y: [0, 0],
            mode: 'lines',
            name: 'No Change',
            line: {{ color: '#94a3b8', width: 2 }},
            hoverinfo: 'skip',
            showlegend: false,
        }});

        Plotly.newPlot('batch-delta-mcc', deltaTraces, {{
            ...defaultLayout,
            barmode: 'group',
            xaxis: {{ ...defaultLayout.xaxis, tickangle: -30 }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'MCC Change (Batch - Std)', standoff: 10 }}, zeroline: true }},
            legend: {{ orientation: 'h', x: 0.5, xanchor: 'center', y: 1.15, font: {{ size: 10 }} }},
            margin: {{ t: 40, r: 20, b: 80, l: 50 }},
        }}, defaultConfig);
    }}

    // LLM Key Metrics Bars - F0.5 for both schemas
    function renderLLMMetricsBars() {{
        const runs = getLLMRuns();  // All schemas
        if (!runs.length) {{
            document.getElementById('llm-metrics-bars').innerHTML = '<p class="text-slate-400 text-center py-10">No LLM runs available</p>';
            return;
        }}

        // Group runs by model_id, variant, and schema
        const modelGroups = {{}};
        runs.forEach(r => {{
            if (!modelGroups[r.model_id]) modelGroups[r.model_id] = {{}};
            if (!modelGroups[r.model_id][r.variant]) modelGroups[r.model_id][r.variant] = {{}};
            modelGroups[r.model_id][r.variant][r.schema] = r;
        }});

        const modelIds = Object.keys(modelGroups).sort();
        const shortNames = SHORT_BY_ID;
        const labels = modelIds.map(id => `${{id}} ${{shortNames[id] || id}}`);

        // Get F0.5 values for each variant/schema combination
        const stdPdp = modelIds.map(id => modelGroups[id].standard?.pdp?.f05 ?? null);
        const stdCdtl = modelIds.map(id => modelGroups[id].standard?.cdtl?.f05 ?? null);
        const batchPdp = modelIds.map(id => modelGroups[id].batch?.pdp?.f05 ?? null);
        const batchCdtl = modelIds.map(id => modelGroups[id].batch?.cdtl?.f05 ?? null);

        const traces = [
            {{
                x: labels,
                y: stdPdp,
                name: 'Std PDP',
                type: 'bar',
                marker: {{ color: '#2563eb' }},
                hovertemplate: '%{{x}}<br>Standard PDP F0.5: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: stdCdtl,
                name: 'Std CDTL',
                type: 'bar',
                marker: {{ color: '#60a5fa' }},
                hovertemplate: '%{{x}}<br>Standard CDTL F0.5: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: batchPdp,
                name: 'Batch PDP',
                type: 'bar',
                marker: {{ color: '#16a34a' }},
                hovertemplate: '%{{x}}<br>Batch PDP F0.5: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: batchCdtl,
                name: 'Batch CDTL',
                type: 'bar',
                marker: {{ color: '#86efac' }},
                hovertemplate: '%{{x}}<br>Batch CDTL F0.5: %{{y:.3f}}<extra></extra>',
            }},
        ];

        // Add reference line
        traces.push({{
            x: [labels[0], labels[labels.length-1]],
            y: [0.5, 0.5],
            mode: 'lines',
            name: 'Target (0.5)',
            line: {{ color: '#94a3b8', dash: 'dash', width: 2 }},
            hoverinfo: 'skip',
        }});

        Plotly.newPlot('llm-metrics-bars', traces, {{
            ...defaultLayout,
            barmode: 'group',
            xaxis: {{ ...defaultLayout.xaxis, title: {{ text: 'Model', standoff: 10 }}, tickangle: -30 }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'F0.5 Score', standoff: 10 }}, range: [0, 1] }},
            legend: {{ orientation: 'h', x: 0.5, xanchor: 'center', y: 1.15, font: {{ size: 10 }} }},
            margin: {{ t: 40, r: 20, b: 100, l: 60 }},
        }}, defaultConfig);
    }}

    // Cost vs Performance Scatter
    function renderCostVsPerformance() {{
        const runs = getLLMRuns('pdp');  // PDP only for cleaner chart
        if (!runs.length) {{
            document.getElementById('cost-vs-performance').innerHTML = '<p class="text-slate-400 text-center py-10">No LLM runs available</p>';
            return;
        }}

        // Separate standard and batch runs
        const standardRuns = runs.filter(r => r.variant !== 'batch');
        const batchRuns = runs.filter(r => r.variant === 'batch');

        const shortNames = SHORT_BY_ID;

        const traces = [];

        // Standard runs (circles)
        if (standardRuns.length) {{
            traces.push({{
                x: standardRuns.map(r => r.total_usd ?? 0),
                y: standardRuns.map(r => r.f05 ?? 0),
                mode: 'markers+text',
                name: 'Standard',
                text: standardRuns.map(r => shortNames[r.model_id] || r.model_id),
                textposition: 'top center',
                marker: {{ color: '#2563eb', size: 12, symbol: 'circle' }},
                hovertemplate: standardRuns.map(r => `${{shortNames[r.model_id]}} (std)<br>Cost: $${{(r.total_usd ?? 0).toFixed(2)}}<br>F0.5: ${{(r.f05 ?? 0).toFixed(3)}}<extra></extra>`),
            }});
        }}

        // Batch runs (diamonds)
        if (batchRuns.length) {{
            traces.push({{
                x: batchRuns.map(r => r.total_usd ?? 0),
                y: batchRuns.map(r => r.f05 ?? 0),
                mode: 'markers+text',
                name: 'Batch',
                text: batchRuns.map(r => shortNames[r.model_id] || r.model_id),
                textposition: 'bottom center',
                marker: {{ color: '#10b981', size: 12, symbol: 'diamond' }},
                hovertemplate: batchRuns.map(r => `${{shortNames[r.model_id]}} (batch)<br>Cost: $${{(r.total_usd ?? 0).toFixed(2)}}<br>F0.5: ${{(r.f05 ?? 0).toFixed(3)}}<extra></extra>`),
            }});
        }}

        Plotly.newPlot('cost-vs-performance', traces, {{
            ...defaultLayout,
            xaxis: {{ ...defaultLayout.xaxis, title: {{ text: 'Cost (USD)', standoff: 10 }}, rangemode: 'tozero' }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'F0.5 Score', standoff: 10 }}, range: [0, 1] }},
            legend: {{ x: 0.02, y: 0.98, bgcolor: 'rgba(255,255,255,0.8)' }},
            showlegend: true,
        }}, defaultConfig);
    }}

    // Type Classification Accuracy (both schemas)
    function renderTypeClassification() {{
        const pdpRuns = getLLMRuns('pdp');
        const cdtlRuns = getLLMRuns('cdtl');

        if (!pdpRuns.length && !cdtlRuns.length) {{
            document.getElementById('type-classification').innerHTML = '<p class="text-slate-400 text-center py-10">No LLM runs available</p>';
            return;
        }}

        // Get unique model IDs from both schemas
        const allModelIds = [...new Set([...pdpRuns, ...cdtlRuns].map(r => r.model_id))].sort();
        const labels = allModelIds.map(id => {{
            const run = pdpRuns.find(r => r.model_id === id) || cdtlRuns.find(r => r.model_id === id);
            return getModelLabel(run);
        }});

        // Build data arrays - null for missing runs
        const pdpData = allModelIds.map(id => {{
            const run = pdpRuns.find(r => r.model_id === id);
            return run?.tier2_metrics?.type_accuracy ?? null;
        }});
        const cdtlData = allModelIds.map(id => {{
            const run = cdtlRuns.find(r => r.model_id === id);
            return run?.tier2_metrics?.type_accuracy ?? null;
        }});

        const traces = [
            {{
                x: labels,
                y: pdpData,
                name: 'PDP',
                type: 'bar',
                marker: {{ color: COLORS.pdp }},
                hovertemplate: '%{{x}}<br>PDP Type Acc: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: cdtlData,
                name: 'CDTL',
                type: 'bar',
                marker: {{ color: COLORS.cdtl }},
                hovertemplate: '%{{x}}<br>CDTL Type Acc: %{{y:.3f}}<extra></extra>',
            }},
        ];

        // Add 100% reference line
        traces.push({{
            x: [labels[0], labels[labels.length-1]],
            y: [1, 1],
            mode: 'lines',
            name: 'Perfect',
            line: {{ color: '#22c55e', dash: 'dash', width: 2 }},
            hoverinfo: 'skip',
            showlegend: false,
        }});

        Plotly.newPlot('type-classification', traces, {{
            ...defaultLayout,
            barmode: 'group',
            xaxis: {{ ...defaultLayout.xaxis, tickangle: -30 }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'Accuracy', standoff: 10 }}, range: [0, 1.05] }},
            legend: {{ x: 1, xanchor: 'right', y: 1, bgcolor: 'rgba(255,255,255,0.8)' }},
            margin: {{ t: 30, r: 30, b: 80, l: 60 }},
        }}, defaultConfig);
    }}

    // Transform Detection (both schemas - scatter plot)
    function renderTransformDetection() {{
        const pdpRuns = getLLMRuns('pdp');
        const cdtlRuns = getLLMRuns('cdtl');

        if (!pdpRuns.length && !cdtlRuns.length) {{
            document.getElementById('transform-detection').innerHTML = '<p class="text-slate-400 text-center py-10">No LLM runs available</p>';
            return;
        }}

        // Get unique model IDs
        const allModelIds = [...new Set([...pdpRuns, ...cdtlRuns].map(r => r.model_id))].sort();
        const labels = allModelIds.map(id => {{
            const run = pdpRuns.find(r => r.model_id === id) || cdtlRuns.find(r => r.model_id === id);
            return getModelLabel(run);
        }});

        // Build data - PDP accuracy
        const pdpAcc = allModelIds.map(id => {{
            const run = pdpRuns.find(r => r.model_id === id);
            return run?.tier2_metrics?.transform_accuracy ?? null;
        }});
        // Build data - CDTL accuracy
        const cdtlAcc = allModelIds.map(id => {{
            const run = cdtlRuns.find(r => r.model_id === id);
            return run?.tier2_metrics?.transform_accuracy ?? null;
        }});

        const traces = [
            {{
                x: labels,
                y: pdpAcc,
                name: 'PDP',
                type: 'bar',
                marker: {{ color: COLORS.pdp }},
                hovertemplate: '%{{x}}<br>PDP Transform Acc: %{{y:.3f}}<extra></extra>',
            }},
            {{
                x: labels,
                y: cdtlAcc,
                name: 'CDTL',
                type: 'bar',
                marker: {{ color: COLORS.cdtl }},
                hovertemplate: '%{{x}}<br>CDTL Transform Acc: %{{y:.3f}}<extra></extra>',
            }},
        ];

        Plotly.newPlot('transform-detection', traces, {{
            ...defaultLayout,
            barmode: 'group',
            xaxis: {{ ...defaultLayout.xaxis, tickangle: -30 }},
            yaxis: {{ ...defaultLayout.yaxis, title: {{ text: 'Transform Accuracy', standoff: 10 }}, range: [0, 1.05] }},
            legend: {{ x: 1, xanchor: 'right', y: 1, bgcolor: 'rgba(255,255,255,0.8)' }},
            margin: {{ t: 30, r: 30, b: 80, l: 60 }},
        }}, defaultConfig);
    }}

    // LLM Metrics Heatmaps - 2x2 grid (PDP/CDTL x Standard/Batch)
    function renderLLMHeatmap() {{
        const allRuns = getLLMRuns();  // All schemas
        if (!allRuns.length) {{
            ['pdp-std', 'pdp-batch', 'cdtl-std', 'cdtl-batch'].forEach(id => {{
                document.getElementById(`llm-heatmap-${{id}}`).innerHTML = '<p class="text-slate-400 text-center py-10">No data</p>';
            }});
            return;
        }}

        const shortNames = SHORT_BY_ID;

        const metrics = ['precision', 'recall', 'f05', 'mcc', 'type_accuracy', 'transform_accuracy'];
        const metricLabels = ['Precision', 'Recall', 'F0.5', 'MCC', 'Type Acc', 'Xform Acc'];

        // Helper to render a single heatmap
        function renderSingleHeatmap(elementId, runs, showScale) {{
            if (!runs.length) {{
                document.getElementById(elementId).innerHTML = '<p class="text-slate-400 text-center py-4">No data</p>';
                return;
            }}

            const sorted = [...runs].sort((a, b) => a.model_id.localeCompare(b.model_id));
            const modelLabels = sorted.map(r => `${{r.model_id}} ${{shortNames[r.model_id] || r.model_id}}`);

            const z = sorted.map(r => {{
                const t2 = r.tier2_metrics || {{}};
                return [
                    r.precision ?? 0,
                    r.recall ?? 0,
                    r.f05 ?? 0,
                    r.mcc ?? 0,
                    t2.type_accuracy ?? 0,
                    t2.transform_accuracy ?? 0,
                ];
            }});

            const text = z.map((row, i) => row.map((val, j) => `${{modelLabels[i]}}<br>${{metricLabels[j]}}: ${{val.toFixed(3)}}`));

            Plotly.newPlot(elementId, [{{
                z: z,
                x: metricLabels,
                y: modelLabels,
                type: 'heatmap',
                colorscale: [[0, '#ef4444'], [0.5, '#fef3c7'], [1, '#22c55e']],
                zmin: 0,
                zmax: 1,
                text: text,
                hovertemplate: '%{{text}}<extra></extra>',
                showscale: showScale,
            }}], {{
                ...defaultLayout,
                margin: {{ t: 10, r: showScale ? 50 : 20, b: 50, l: 100 }},
                xaxis: {{ ...defaultLayout.xaxis, title: '', side: 'bottom' }},
                yaxis: {{ ...defaultLayout.yaxis, title: '', autorange: 'reversed' }},
                annotations: z.flatMap((row, i) => row.map((val, j) => ({{
                    x: metricLabels[j],
                    y: modelLabels[i],
                    text: val.toFixed(2),
                    showarrow: false,
                    font: {{ color: val < 0.3 || val > 0.7 ? 'white' : 'black', size: 10 }}
                }})))
            }}, defaultConfig);
        }}

        // Filter runs by schema and variant
        const pdpStd = allRuns.filter(r => r.schema === 'pdp' && r.variant === 'standard');
        const pdpBatch = allRuns.filter(r => r.schema === 'pdp' && r.variant === 'batch');
        const cdtlStd = allRuns.filter(r => r.schema === 'cdtl' && r.variant === 'standard');
        const cdtlBatch = allRuns.filter(r => r.schema === 'cdtl' && r.variant === 'batch');

        // Render all 4 heatmaps (only rightmost ones show the color scale)
        renderSingleHeatmap('llm-heatmap-pdp-std', pdpStd, false);
        renderSingleHeatmap('llm-heatmap-pdp-batch', pdpBatch, true);
        renderSingleHeatmap('llm-heatmap-cdtl-std', cdtlStd, false);
        renderSingleHeatmap('llm-heatmap-cdtl-batch', cdtlBatch, true);
    }}

    // Render other experiments section
    function renderOtherExperiments() {{
        const container = document.getElementById('other-experiments-container');
        const experimentDocs = [
            ['batch_report', 'Batch Mapping Experiment (All Fields in One Call)'],
            ['t2s_report', 'Target-to-Source (T2S) Mapping Experiment'],
            ['multi_run_report', 'Multi-Run Variance Pilot'],
            ['silver_quality_report', 'Silver Data Quality Report'],
            ['transform_report', 'Transform Analysis Report'],
        ];

        for (const [key, title] of experimentDocs) {{
            if (!DOCS[key]) continue;
            const details = document.createElement('details');
            details.className = 'bg-white rounded-lg shadow';
            details.innerHTML = `
                <summary class="px-6 py-4 cursor-pointer font-semibold text-slate-700 hover:bg-slate-50">${{title}}</summary>
                <div class="px-6 pb-6 border-t border-slate-100 markdown-body">${{marked.parse(DOCS[key])}}</div>
            `;
            container.appendChild(details);
        }}

        // If no experiments, show placeholder
        if (container.children.length === 0) {{
            container.innerHTML = '<p class="text-slate-400 text-center py-4">No additional experiments documented yet.</p>';
        }}
    }}

    // Render interpretation reports section
    function renderInterpretationReports() {{
        const container = document.getElementById('interpretation-reports-container');
        const reportDocs = [
            ['tier1_interpretation', 'Tier 1: Embedding Methods Interpretation'],
            ['tier23_interpretation', 'Tier 2/3: LLM Methods Interpretation'],
        ];

        for (const [key, title] of reportDocs) {{
            if (!DOCS[key]) continue;
            const details = document.createElement('details');
            details.className = 'bg-white rounded-lg shadow';
            details.innerHTML = `
                <summary class="px-6 py-4 cursor-pointer font-semibold text-slate-700 hover:bg-slate-50">${{title}}</summary>
                <div class="px-6 pb-6 border-t border-slate-100 markdown-body">${{marked.parse(DOCS[key])}}</div>
            `;
            container.appendChild(details);
        }}

        // If no reports, show placeholder
        if (container.children.length === 0) {{
            container.innerHTML = '<p class="text-slate-400 text-center py-4">No interpretation reports available yet.</p>';
        }}
    }}

    // Render documentation
    function renderDocs() {{
        const container = document.getElementById('docs-container');
        const docOrder = [
            ['sprint1', 'Sprint 1 Plan (Sprint1.md)'],
            ['design', 'Experiment Design (DESIGN.md)'],
            ['code_readme', 'Code Documentation (README.md)'],
            ['E-01_fuzzy_matching', 'E-01: Fuzzy Matching'],
            ['E-02_static_embeddings', 'E-02: Static Embeddings'],
            ['E-03_E-04_sentence_transformers', 'E-03/E-04: Sentence Transformers'],
            ['L-01_to_L-08_LLM_Mapper', 'L-01 to L-08: LLM-Based Schema Mapping'],
            ['L-01_to_L-08_batch', 'L-01 to L-08: Batch Mapping (All Fields at Once)'],
        ];

        for (const [key, title] of docOrder) {{
            if (!DOCS[key]) continue;
            const details = document.createElement('details');
            details.className = 'bg-white rounded-lg shadow';
            details.innerHTML = `
                <summary class="px-6 py-4 cursor-pointer font-semibold text-slate-700 hover:bg-slate-50">${{title}}</summary>
                <div class="px-6 pb-6 border-t border-slate-100 markdown-body">${{marked.parse(DOCS[key])}}</div>
            `;
            container.appendChild(details);
        }}
    }}

    // Initialize all charts
    document.addEventListener('DOMContentLoaded', () => {{
        renderSummaryTable();
        // Tier 1: Embedding charts
        renderPRCurves('pdp', 'pr-curves-pdp');
        renderPRCurves('cdtl', 'pr-curves-cdtl');
        renderF05Threshold('pdp', 'f05-threshold-pdp');
        renderF05Threshold('cdtl', 'f05-threshold-cdtl');
        renderMCCThreshold('pdp', 'mcc-threshold-pdp');
        renderMCCThreshold('cdtl', 'mcc-threshold-cdtl');
        renderAccThreshold('pdp', 'acc-threshold-pdp');
        renderAccThreshold('cdtl', 'acc-threshold-cdtl');
        renderKeyMetricsBars();
        renderHeatmap('pdp', 'heatmap-pdp');
        renderHeatmap('cdtl', 'heatmap-cdtl');
        renderConfusion('pdp', 'confusion-pdp');
        renderConfusion('cdtl', 'confusion-cdtl');
        // Tier 2/3: LLM charts
        renderBatchComparisonChart();
        renderLLMMetricsBars();
        renderCostVsPerformance();
        renderTypeClassification();
        renderTransformDetection();
        renderLLMHeatmap();
        // Other experiments
        renderOtherExperiments();
        // Interpretation reports
        renderInterpretationReports();
        // Documentation
        renderDocs();
    }});
    </script>
</body>
</html>
'''
