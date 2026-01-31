Generate a JSONata expression to transform a source field to a target field.

## Source Field
- **Name:** {source_field}
- **Description:** {source_description}

## Target Field
- **Name:** {target_field}
- **Description:** {target_description}

## Transformation Required
{transform_description}

## Response Format

Respond ONLY with valid JSON:
```json
{{
  "jsonata_expression": "<your expression>",
  "explanation": "<brief description, max 20 words>",
  "assumptions": ["<short assumption, max 15 words each>"],
  "confidence": <1-5>
}}
```

**Keep it concise:** Explanation max 20 words. Assumptions max 3, only if needed, max 15 words each.

## Rules
- Use ONLY built-in JSONata functions or the custom LIF functions provided
- Do NOT invent custom functions
- Handle null/missing values gracefully
- Access source data via the field name directly (e.g., `country`, `date_of_birth`)
