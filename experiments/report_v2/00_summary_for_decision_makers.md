# Summary for Decision-Makers

## The Challenge

When education organizations share data, they face a fundamental problem: different systems use different formats. A student record in one database might have fields labeled "student_id" and "first_name," while another system expects "Person.Identifier" and "Person.Name.firstName." Before data can flow between systems, someone must create a translation guide, matching each field in the source system to its counterpart in the destination system.

This translation process, called schema mapping, has traditionally required skilled professionals to manually examine hundreds of fields, understand their meaning, and find the correct matches. For a typical dataset with 140 fields, this work is estimated to take 8 to 16 hours of expert time and remains prone to human error.

## About This Edition

This is the second edition (v2) of this study. The first edition (v1, January 2026) evaluated the AI models available at that time. This edition repeats the same experiments, with the same data, instructions and scoring, using the AI models available in November 2026. Only the AI models changed. All AI requests in this edition were sent through a service that guarantees the AI providers do not retain the data.

> **What Changed Since the First Edition**
>
> - **Higher accuracy.** On the same tasks and scoring, the November 2026 AI systems scored higher than the January 2026 systems they replaced in 13 of 16 comparisons, equal in 2 and lower in 1.
> - **More usable options.** In the first edition, only one provider's models worked reliably on the more technical dataset; the others invented non-existent fields. In this edition, every system tested worked reliably on both datasets, and the cheapest options cost under one cent per run.
> - **Corrections to the first edition.** Re-checking the first edition found a labelling error in its main tables and several minor errors (Section 1.4). The corrected figures are higher than those printed, and no conclusion or recommendation of the first edition changes.

## Why This Matters Now: The Rise of Agentic AI

Recent advances in artificial intelligence have produced systems capable of autonomous reasoning and task execution, often called "agentic AI." These systems can read instructions, reason about problems, and take actions to accomplish goals. However, deploying agentic AI in production requires understanding which underlying components work reliably and cost-effectively.

This study evaluates two foundational capabilities that agentic AI systems need for data integration tasks:

1. **Schema Mapping:** Can AI correctly identify which data fields correspond to each other across different systems?
2. **Code Generation:** Can AI write the transformation logic needed to convert data values between formats?

These capabilities form the building blocks for more sophisticated agentic workflows in data engineering.

## What We Found

### Agentic Components Perform Well on Structured Tasks

On the simpler of the two datasets, the best AI systems were correct for 91% to 94% of the field matches they proposed and found about 76% of all real matches. Traditional automated methods were correct for 44% of their proposals. AI processes an entire dataset in a single request costing between less than one cent and 13 cents.

For code generation, three of the four AI systems tested produced valid transformation logic for all 56 test cases; the fourth succeeded in 95% of cases. The cost was less than half a cent per transformation.

### Human Oversight Remains Essential

AI does not eliminate the need for human review. On the more technical of the two datasets, the best AI system was correct for 76% of its proposals and found 58% of the real matches. The practical benefit is transforming the task from "examine every field manually" to "review and verify AI suggestions."

This finding has implications for agentic AI deployment: even capable systems benefit from human-in-the-loop validation, particularly for consequential decisions.

### Larger AI Systems Are Not Necessarily Better

The largest, most expensive AI systems did not perform meaningfully better than smaller, more economical alternatives. On the simpler dataset, a small AI system costing half a cent per run (GLM-5.3-Flash) reached 93% of the accuracy of the best system, which cost 22 times more. A mid-sized open model with 27 billion parameters (Qwen 3.8 27B) reached 98% of the best accuracy at one quarter of its cost.

Size measured in parameters did not predict accuracy either. The 27-billion-parameter Qwen model outscored a 320-billion-parameter model on both datasets. For code generation, the cheapest system (Claude Haiku 5.5) was among the three with a perfect score, at less than one tenth of the cost of the most expensive system.

This suggests that for well-defined agentic tasks, organizations should select AI components based on demonstrated performance rather than assuming that larger models are superior.

## Practical Implications

### Cost Efficiency

For a typical 140-field dataset:
- Traditional manual approach: an estimated 8-16 hours of expert time
- AI-assisted approach: between $0.004 and $0.13 in AI costs per run, plus human review time

### Recommended Approach for Agentic Data Integration

1. Use AI to generate initial field matches and transformation code
2. Have human experts review AI suggestions, focusing on low-confidence predictions
3. Verify a sample of high-confidence predictions to catch systematic errors
4. Test transformation code against sample data before production use

### Key Considerations for Agentic AI Deployment

- **Human oversight remains essential.** Agentic AI accelerates work but does not replace the need for domain expertise and validation.
- **Task characteristics matter.** Technically complex datasets produce lower accuracy than simpler ones for every system tested.
- **Cost efficiency favors appropriately-sized systems.** Premium AI services do not provide proportional benefits for well-defined tasks.
- **Results change quickly.** Between January and November 2026, the AI systems available for this task became more accurate, and the reliability problems that limited model choice in the first edition largely disappeared. Organizations should re-test periodically.

## Conclusion

The agentic AI components evaluated in this study can meaningfully assist with data integration tasks in education. The technology reduces costs and accelerates timelines while maintaining accuracy suitable for production use with appropriate human oversight.

Organizations considering agentic AI for data integration should pilot the approach with representative data, establish review procedures appropriate to their accuracy requirements, and select AI components based on demonstrated performance rather than marketing claims about capability.
