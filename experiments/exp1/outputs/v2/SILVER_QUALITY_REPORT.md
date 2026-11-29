# Silver Data Quality Report

*This appendix is unchanged from v1. It describes the reference datasets (Silver, Gold, Gold-B), which v2 reuses without modification; no v2 model output is involved.*

**Summary:** Silver (Opus-generated) mappings achieve **95.7% agreement with gold** on PDP but only **61.2% on CDTL**. Human expert partial verification (~30% of each) confirms silver is reliable for PDP but identifies significant issues with CDTL. This report informs the creation of Gold-B, an enhanced reference dataset.

---

## Data Sources

| Dataset | Description | Records |
|---------|-------------|---------|
| **Gold** | Human expert original manual mappings | PDP: 29, CDTL: 66 |
| **Silver** | Opus-generated AI mappings | PDP: 141, CDTL: 134 |
| **Human Verification** | Human review of silver vs gold | PDP: 42, CDTL: 42 |

---

## Silver vs Gold Agreement

### Overall Agreement Rates

| Schema | Matches Gold | Differs from Gold | Agreement Rate |
|--------|--------------|-------------------|----------------|
| **PDP** | 135 | 6 | **95.7%** |
| **CDTL** | 85 | 54 | **61.2%** |

**Key Insight:** Silver performs significantly better on PDP than CDTL. This is likely because:
- PDP has simpler, more direct field name correspondences
- CDTL's technical vocabulary (Competency, Credential, Assessment) overlaps with LIF terminology, causing confusion

### Where Silver Disagrees with Gold

**PDP (6 disagreements):**
- Most are cases where silver found a valid mapping that gold marked as NO_MATCH
- Example: `course_type` → silver mapped to `Course.courseLevelCharacteristic`, gold said NO_MATCH

**CDTL (54 disagreements):**
- Many involve subtle semantic distinctions silver missed
- Common pattern: silver maps fields that share vocabulary but differ in context
- Example: `Credential.audienceLevelType` → silver mapped to `Credential.level`, but "level type" vs "level" is different

---

## Human Expert Verification Results

### Verification Coverage

| Schema | Verified | Not Verified | Coverage |
|--------|----------|--------------|----------|
| **PDP** | 42 | 99 | 29.8% |
| **CDTL** | 42 | 97 | 30.2% |

### Mapping Type Verification (on verified rows)

| Schema | CORRECT | INCORRECT | Accuracy |
|--------|---------|-----------|----------|
| **PDP** | 41 | 1 | **97.6%** |
| **CDTL** | 31 | 11 | **73.8%** |

**Key Insight:** Silver's mapping type classification is highly reliable for PDP but problematic for CDTL.

### Transform Verification (on verified rows with transform data)

| Schema | CORRECT | INCORRECT | Accuracy |
|--------|---------|-----------|----------|
| **PDP** | 11 | 0 | **100%** |
| **CDTL** | 24 | 1 | **96%** |

**Key Insight:** Transform detection is reliable across both schemas.

---

## Fields Recommended for Gold-B Addition

The human expert flagged these fields for potential addition to gold (flag_change_gold = YES or MAYBE):

### PDP (2 fields)

| Source Field | Silver Target | Gold Target | Flag | Notes |
|--------------|---------------|-------------|------|-------|
| `country` | `Person.Contact.Address.countryCode` | `Person.Contact.Address.residenceCountry` | MAYBE | Both valid; silver's mapping may be more precise |
| `course_type` | `Course.courseLevelCharacteristic` | NO_MATCH | **YES** | Valid mapping missed by original gold |

### CDTL (5 fields)

| Source Field | Silver Target | Gold Target | Flag |
|--------------|---------------|-------------|------|
| `QACredentialOrganization.accredits` | `Credential.Accreditation.accredits` | NO_MATCH | **YES** |
| `Credential.@type` | `Credential.level` | NO_MATCH | **YES** |
| `Learning Program.deliveryType` | `Program.distanceEducationProgram` | NO_MATCH | **YES** |
| `Credential.subjectWebpage` | `Credential.uri` | NO_MATCH | **YES** |
| `Credential.alternateName` | `Credential.abbreviation` | NO_MATCH | **YES** |

---

## Common Error Patterns

### Pattern 1: Semantic Precision (CDTL)

Silver maps fields that share vocabulary but have different semantic scope:
- `Credential.audienceLevelType` → `Credential.level` (INCORRECT: "type of level" ≠ "level")
- `Course.audienceLevelType` → `Course.courseLevelType` (INCORRECT: same issue)

**Verification Note:** "Think this is incorrect because source_field is for _type_ of level whereas target_field is for level."

### Pattern 2: Context Ambiguity (CDTL)

Silver misses context constraints:
- `IdentifierValue.identifier` → `Person.Identifier.identifier` (INCORRECT: nothing indicates person)
- `DurationProfile.minimumDuration` → `Credential.Requirements.minimumDuration` (INCORRECT: duration could be for assessment/learning opportunity)

**Verification Note:** "The source_description is ambiguous as to whether or not the duration refers to a credential."

### Pattern 3: Redundant PDP Fields

PDP has apparent redundancy that complicates mapping:
- `street_line_1` and `current_street_1` both exist
- `zip_postal_code` and `current_zip_postal_code` both exist

**Verification Note:** "SPECIAL CASE; I THINK BOTH ARE VALID; PDP HAS APPARENT (POTENTIAL) REDUNDANCY"

### Pattern 4: Transform Precision

One case where silver incorrectly flagged transformation as needed:
- `CredentialOrganization.agentType` → `Credential.Accreditation.ctdlOrganizationType`

**Verification Note:** "I believe this mapping needs no transformation because the target_source for LIF specifies CDTL/Credential Engine as supplying the credentialing organization type"

---

## Summary Statistics

| Metric | PDP | CDTL |
|--------|-----|------|
| Total source fields | 141 | 139 |
| Original gold mappings | 29 | 66 |
| Silver-gold agreement | 95.7% | 61.2% |
| Human-verified mappings | 42 | 42 |
| Mapping type accuracy (verified) | 97.6% | 73.8% |
| Transform accuracy (verified) | 100% | 96% |
| Fields to add to Gold-B | 2 | 5 |
| INCORRECT mappings found | 1 | 11 |

---

## Recommendations

### 1. Create Gold-B Reference Dataset

Gold-B should incorporate:
- All original gold mappings
- Human expert corrections (11 CDTL fields marked INCORRECT → revert to gold)
- Human expert additions (7 total: 2 PDP + 5 CDTL with flag_change_gold = YES/MAYBE)
- Type and transform corrections from verified rows

### 2. Use Appropriate Reference by Schema

| Schema | Recommended Reference | Rationale |
|--------|----------------------|-----------|
| PDP | Silver or Gold-B | 95.7% agreement makes silver reliable |
| CDTL | Gold-B only | 61.2% agreement means silver is unreliable |

### 3. Caution for Future Silver Generation

When generating silver data for CDTL-like schemas:
- Add explicit disambiguation prompts for "type of X" vs "X"
- Include context constraints in field descriptions
- Consider multi-step verification for ambiguous mappings

---

*Report generated January 30, 2026*
*Data sources: pdp_silver_batch_verified_by_gold_tara_additions_20260126.csv, cdtl_silver_batch_verified_by_gold_tara_additions_20260126.csv*
