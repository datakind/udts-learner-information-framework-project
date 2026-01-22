# Post-Experiment 1: Improvement Directions

**Context:** Experiment 1 established baseline performance for schema mapping. Key finding: models achieve high recall (79-86%) but low precision (41-63%), resulting in ~50% false positive rates. This document outlines alternative approaches to address the precision bottleneck.

## Current Approach Limitations

The Exp1 methodology:
1. Dumps full LIF schema (521 fields) into prompt context
2. Processes each source field independently
3. Asks model to find best match from entire target space

**Structural issues:**
- 521 fields is a large search space - many opportunities for plausible-looking but wrong matches
- No leverage of what embeddings do well (similarity search) vs what LLMs do well (semantic judgment)
- Each field processed in isolation - no cross-field context

---

## Alternative Approaches

### Option 1: Retrieval-Augmented Pipeline (Recommended)

**Architecture:**
```
Stage 1: Embedding Retrieval
  - For each source field, use Tier 1 embeddings to retrieve top-k candidates (k=5-10)
  - Use lower similarity threshold to ensure high recall at this stage

Stage 2: LLM Verification
  - Present only the k candidates to LLM
  - Task: "Which of these (if any) is the correct mapping? Classify type."
```

**Prompt sketch:**
```
SOURCE FIELD:
- Name: {source_field_name}
- Description: {source_field_description}

CANDIDATE TARGET FIELDS (ranked by similarity):
1. Person.identifier - Unique identifier for a person
2. Person.Identifier.identifier - The identifier value
3. Organization.identifier - Unique identifier for an organization
...

TASK:
- Select the correct target field from the candidates above, or indicate NO_MATCH
- Classify: CLEAN_MATCH, SPLIT, MERGE, or NO_MATCH
```

**Hypothesis:** Precision improves because:
- Search space reduced from 521 → ~10 candidates
- LLM focuses on semantic judgment, not search
- Embeddings handle broad similarity; LLM handles fine-grained distinction

**Expected tradeoffs:**
- Recall bounded by Stage 1 retrieval quality
- Need to tune k (too small = miss correct answer; too large = back to original problem)

**Experiment design:**
- Test k ∈ {3, 5, 10, 15, 20}
- Compare precision/recall/F0.5 against Exp1 baselines
- Measure impact of different Stage 1 embeddings (MiniLM vs BGE)

---

### Option 2: Reverse Direction Mapping

**Architecture:**
```
Instead of: For each source → find target in 521 LIF fields
Do:         For each mappable LIF field → find source in 141 PDP fields
```

**Rationale:**
- Search space is 141 PDP fields (smaller than 521 LIF)
- Question becomes: "What PDP field maps to LIF.Person.identifier?"

**Hypothesis:** Models may perform better at recognition (given specific target, find source) than generation (given source, search large target space).

**Considerations:**
- Changes evaluation methodology - need to think through metrics
- Doesn't naturally handle NO_MATCH cases from source perspective
- Could combine: forward pass for recall, reverse pass for verification

---

### Option 3: Schema-Aware Hierarchical Mapping

**Architecture:**
```
Stage 1: Top-Level Classification
  - Classify each source field into LIF top-level schema
  - Options: Person, Organization, Credential, Competency, Course, etc., or NONE

Stage 2: Within-Schema Search
  - Search only within the classified schema's fields
  - E.g., if classified as "Person", search only ~80 Person.* fields
```

**Hypothesis:** Narrowing search space by schema category reduces noise and improves precision.

**Considerations:**
- Requires accurate Stage 1 classification
- Some fields may span schemas (edge cases)
- May need fallback for uncertain classifications

---

### Option 4: Pairwise Verification

**Architecture:**
```
Stage 1: Candidate Generation
  - Use embeddings to generate candidate pairs
  - Lower threshold to maximize recall (accept more potential matches)

Stage 2: Binary Verification
  - For each candidate pair, ask: "Is this a valid mapping? Yes/No"
  - If yes, classify type and transform requirement
```

**Prompt sketch:**
```
PROPOSED MAPPING:
  Source: PDP.student_id - "Unique identifier assigned to each student"
  Target: LIF.Person.identifier - "A unique identifier for a person"

Is this a valid schema mapping?
- If YES: What type? (CLEAN_MATCH, SPLIT, MERGE)
- If NO: Explain why not.
```

**Hypothesis:** Binary verification is cognitively simpler than open-ended search. Models should have higher accuracy on yes/no decisions.

**Considerations:**
- More API calls (one per candidate pair vs one per source field)
- Need to manage candidate generation carefully
- Could batch multiple pairs per call

---

### Option 5: Batch Context Mapping

**Architecture:**
```
Present multiple source fields together in single prompt:

"Map ALL of these PDP fields to the LIF schema:
1. student_id - Unique student identifier
2. first_name - Student's first name
3. last_name - Student's last name
4. enrollment_date - Date of enrollment
..."
```

**Hypothesis:** Models make better decisions with full context:
- Can avoid mapping multiple sources to same target
- Can recognize field groups that should map together
- Better understanding of source schema structure

**Considerations:**
- Context length constraints
- May need to chunk large schemas
- Evaluation becomes more complex (batch vs individual)

---

## Recommendation

**Start with Option 1 (Retrieval-Augmented Pipeline)** because:

1. **Directly targets precision problem** - reduces search space dramatically
2. **Leverages existing code** - Tier 1 embeddings already implemented
3. **Clear hypothesis** - easy to measure success/failure
4. **Low implementation cost** - add retrieval stage, modify prompt
5. **Generalizable** - this pattern works for many schema mapping scenarios

**Proposed experiment:**
- Run retrieval stage with BGE embeddings (best Tier 1 performer)
- Test k ∈ {5, 10, 15} candidates
- Use Claude Haiku (best cost/performance from Exp1) for verification
- Compare against Exp1 Haiku baseline

**Success criteria:**
- Precision improves from 0.51 → 0.70+ (target: reduce FP by half)
- Recall remains ≥ 0.75 (acceptable drop from 0.86)
- F0.5 improves from 0.56 → 0.65+

---

## Future Considerations

### Ensemble Approaches
Combine multiple methods:
- Embedding retrieval + LLM verification + reverse-direction confirmation
- Only accept mappings that agree across approaches

### Active Learning
Use model uncertainty to prioritize human review:
- Low confidence predictions → human verification
- High confidence predictions → auto-accept
- Build better training signal over time

### Fine-Tuning
If patterns emerge:
- Fine-tune smaller model on verified mappings
- Potentially achieve Tier 3 quality at Tier 2 cost

### Multi-Schema Generalization
Test whether improvements generalize:
- CDTL → LIF (different source schema)
- Other education data standards
- Non-education domains
