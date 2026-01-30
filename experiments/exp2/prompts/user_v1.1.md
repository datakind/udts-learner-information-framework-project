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
  "explanation": "<what this expression does>",
  "assumptions": ["<assumption 1>", "<assumption 2>"],
  "confidence": <1-5>
}}
```

## Rules
- Use ONLY built-in JSONata functions or the custom LIF functions provided
- Do NOT invent custom functions
- Handle null/missing values gracefully
- Access source data via the field name directly (e.g., `country`, `date_of_birth`)
