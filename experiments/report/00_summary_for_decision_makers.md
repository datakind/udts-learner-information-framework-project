# Summary for Decision-Makers

## The Challenge

When education organizations share data, they face a fundamental problem: different systems use different formats. A student record in one database might have fields labeled "student_id" and "first_name," while another system expects "Person.Identifier" and "Person.Name.firstName." Before data can flow between systems, someone must create a translation guide, matching each field in the source system to its counterpart in the destination system.

This translation process, called schema mapping, has traditionally required skilled professionals to manually examine hundreds of fields, understand their meaning, and find the correct matches. For a typical dataset with 140 fields, this work takes 8 to 16 hours of expert time and remains prone to human error.

## Why This Matters Now: The Rise of Agentic AI

Recent advances in artificial intelligence have produced systems capable of autonomous reasoning and task execution, often called "agentic AI." These systems can read instructions, reason about problems, and take actions to accomplish goals. However, deploying agentic AI in production requires understanding which underlying components work reliably and cost-effectively.

This study evaluates two foundational capabilities that agentic AI systems need for data integration tasks:

1. **Schema Mapping:** Can AI correctly identify which data fields correspond to each other across different systems?
2. **Code Generation:** Can AI write the transformation logic needed to convert data values between formats?

These capabilities form the building blocks for more sophisticated agentic workflows in data engineering.

## What We Found

### Agentic Components Perform Well on Structured Tasks

Our experiments demonstrated that AI systems can correctly identify approximately 70-80% of field matches, compared to only 40-45% for traditional automated methods. More importantly, AI can process an entire dataset in under one minute at a cost of less than 10 cents, compared to hours of professional labor.

For code generation, AI systems successfully produced valid transformation logic 91-98% of the time at a cost of less than one cent per transformation.

### Human Oversight Remains Essential

AI does not eliminate the need for human review. The remaining 20-30% of mapping cases require expert judgment, and AI occasionally proposes incorrect matches that humans must catch and correct. The practical benefit is transforming the task from "examine every field manually" to "review and verify AI suggestions," reducing total time from 8-16 hours to 1-3 hours.

This finding has implications for agentic AI deployment: even capable systems benefit from human-in-the-loop validation, particularly for consequential decisions.

### Larger AI Systems Are Not Necessarily Better

A surprising finding contradicted common assumptions about AI capabilities. The largest, most expensive AI systems did not perform meaningfully better than smaller, more economical alternatives. In some cases, smaller systems actually produced better results.

For straightforward datasets, the least expensive AI option (costing less than one cent per run) achieved 96% of the accuracy of premium systems costing 24 times more. For code generation tasks, mid-tier systems outperformed premium alternatives while costing 5 to 8 times less.

This suggests that for well-defined agentic tasks, organizations should select AI components based on demonstrated performance rather than assuming that larger models are superior.

## Practical Implications

### Cost Efficiency

For a typical 140-field dataset:
- Traditional manual approach: 8-16 hours of expert time
- AI-assisted approach: Less than $0.20 in AI costs plus 1-3 hours of review time

### Recommended Approach for Agentic Data Integration

1. Use AI to generate initial field matches and transformation code
2. Have human experts review AI suggestions, focusing on low-confidence predictions
3. Verify a sample of high-confidence predictions to catch systematic errors
4. Test transformation code against sample data before production use

### Key Considerations for Agentic AI Deployment

- **Human oversight remains essential.** Agentic AI accelerates work but does not replace the need for domain expertise and validation.
- **Task characteristics matter.** Technically complex datasets require different AI configurations than simpler ones.
- **Cost efficiency favors appropriately-sized systems.** Premium AI services do not provide proportional benefits for well-defined tasks.
- **Component reliability varies.** Different AI providers show different reliability profiles; selection should be based on empirical testing.

## Conclusion

The agentic AI components evaluated in this study can meaningfully assist with data integration tasks in education. The technology reduces costs and accelerates timelines while maintaining accuracy suitable for production use with appropriate human oversight.

Organizations considering agentic AI for data integration should pilot the approach with representative data, establish review procedures appropriate to their accuracy requirements, and select AI components based on demonstrated performance rather than marketing claims about capability.
