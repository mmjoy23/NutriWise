# NW-DATA-06: FCT Extraction & Mapping Specification (Design Only)

> **Status:** Design specification only — no extraction code has been implemented, no existing pipeline code was modified, and no optimization integration has started.
>
> **Source workbook:** `FCDB_7_4_14.xlsx` (Food Composition Table for Bangladesh, ISBN `978-984-33-7522-3`, `775,096` bytes, SHA-256 `899a0346fd8a8e0cc65c87688ae719cd7d3f0c99bf15c2aa8a53ce2314cfa9e0`). The raw workbook is stored outside Git and is never modified.
>
> **Reference audit:** [docs/data_audit_fcdb_7_4_14.md](data_audit_fcdb_7_4_14.md)
>
> **Existing pipeline references:** `src/nutriwise/data/schemas.py`, `loader.py`, `validators.py`, `consistency.py`, `audit_fct.py`

## Guiding Principles

1. **Zero invented or imputed values:** Blank source cells remain `NaN`; never replace missing values with `0`.
2. **Full provenance preservation:** Original FCT `Code` values, Bengali/scientific names, `Source/BiblioID`, food group membership, `*` recipe flags, `[x]` alternate-method flags, and `Tr` trace flags must survive extraction.
3. **Explicit semantic decisions:** Every lossy mapping (e.g., `boiled` → `cooked`, or pairing dual-ID raw/boiled entries) must be documented and approved before extraction code is written.
4. **Row filtering boundary:** Only the **381** records matching `^\d{2}_\d{4}$` in `UserDB_Main_table` (rows >= 3) are food rows. The **2** header rows, **15** food-group divider rows, **309** `SD or min- max` rows, **324** `n` rows, and **12** blank XML rows are excluded from `food_composition` output (SD and `n` rows may optionally be extracted later into a separate statistics artifact, never mixed into food rows).
5. **Nutrient basis:** Per the `Components` sheet (rows 3 and 5), all values — including beverages and other liquids — are reported **per 100 g edible portion of fresh weight**. Every extracted row therefore receives fixed metadata:
   - `basis_unit = "100g"`
   - `nutrient_basis = "per_100g_edible_portion"`

---

## Mapping Matrix (Overview)

| # | Area | Source Sheet / Column | Target Field(s) | Status |
| --- | --- | --- | --- | --- |
| 1 | Food ID | `UserDB_Main_table` col `A` (`Code`) | `food_id` (and/or `source_food_id`) | Decision needed for raw/boiled pairs |
| 2 | Food Names | `UserDB_Main_table` cols `B`, `C`, `D` | `food_name`, `local_name`, `scientific_name`, `is_calculated_recipe` | Ready (metadata registration needed) |
| 3 | Food Groups & Provenance | `UserDB_Main_table` group dividers & col `E` (`Source/BiblioID`); `Bibliography` cols `A`–`B` | `food_group`, `food_group_code`, `source` | Ready (metadata registration needed) |
| 4 | Food States | Embedded in `UserDB_Main_table` col `B` (`Foodname in English`) | `state`, `preparation_detail`, `processing_modifiers` | Policy decision required |
| 5 | Nutrient Components & Units | `UserDB_Main_table` cols `H`–`AK`; `Components` Table 1 | Standardized snake_case columns with unit suffix (see §5) | Ready (exact naming sign-off needed) |
| 6 | Energy (`ENERC`) | `UserDB_Main_table` col `G` (`ENERC (kcal) kJ`) | `energy_kcal`, `energy_kj`, `energy_parse_flag` | Ready (anomaly flagged) |
| 7 | Special Nutrient Markers | `UserDB_Main_table` cols `H`–`AK` (`Tr`, `[x]`) | Numeric value (`NaN` for `Tr`; parsed float for `[x]` **only with flag**) + companion `*_flag` or long-form table | Policy decision required |
| 8 | Edible Portion | `UserDB_Main_table` col `F` (`EDIBLE`) | `edible_portion` | Ready (28 missing remain `NaN`) |
| 9 | Dual-ID Raw/Boiled Entries | `UserDB_Main_table` col `A` + col `B` (33 pairs) | Preserved `source_food_id` + optional `canonical_food_id` | Policy decision required |
| 10 | Pipeline Compatibility | Cross-cutting | `FOOD_COMPOSITION_SCHEMA`, `ALLOWED_FOOD_STATES`, `metadata_columns` | Changes scoped for extraction task |

---

## 1. FCT `Code` → NutriWise `food_id`

- **Source column/sheet:** `UserDB_Main_table`, column `A` (`Code`). Format `^\d{2}_\d{4}$` (381 unique codes; 315 start with leading `'0'`). Zero duplicates, zero leading/trailing whitespace.
- **Target field:** `food_id` (and preserved verbatim as `source_food_id` if a separate `canonical_food_id` is ever introduced; see §9).
- **Transformation rule:**
  - Read strictly as `str` (never integer/float) to preserve leading zeros such as `"01_0001"`.
  - Apply `.strip()` only; preserve exact casing and underscore format.
- **Missing/special-value handling:**
  - Blank/missing `Code` or any string failing `^\d{2}_\d{4}$` is **not** a food row; route to row classifier (group divider, `SD`, `n`, blank) or raise an extraction error if unclassified.
- **Validation rule:**
  - Non-blank required string (`validate_required_string_columns`).
  - Unique across `(food_id, state)` (`validate_no_duplicates`).
  - Must remain `str` dtype across CSV save/reload (`load_csv` already sets `dtype={"food_id": str}`).
- **Unresolved decisions:**
  - Whether `food_id` stays equal to the original FCT `Code` (1:1 provenance, simplest join if prices map to `Code`) **or** whether paired raw/boiled rows share a synthetic `canonical_food_id` (see §9).

---

## 2. English, Bengali & Scientific Food Names

- **Source column/sheet:** `UserDB_Main_table`, columns:
  - `B`: `Foodname in English` (0 missing; 54 contain `*`; 0 case-insensitive duplicates)
  - `C`: `Foodname in Bengali` (0 missing; romanized transliteration, e.g., `"Jaab, gota"`, `"Chal, BR-28, majhari dana, siddha, kolechata"`)
  - `D`: `Scientific name` (45 missing)
- **Target field:**
  - `B` → `food_name` (required string)
  - `C` → `local_name` (optional text metadata; already listed in `FOOD_COMPOSITION_METADATA_COLUMNS`)
  - `D` → `scientific_name` (optional text metadata; already listed in `FOOD_COMPOSITION_METADATA_COLUMNS`)
  - Derived flag from `B`: `is_calculated_recipe` (boolean/string metadata flag capturing trailing/inline `*`, e.g., `boiled* (without salt)`, `Plain Khichuri*`).
- **Transformation rule:**
  - Trim leading/trailing whitespace and collapse repeated internal spaces only if lossless; **do not** silently drop `*` or parenthetical qualifiers (e.g., `(without salt)`). If a stripped display name is desired later, keep the raw source string in `food_name`.
  - Keep `local_name` verbatim (note: FCTB uses Latin transliteration, not Unicode Bengali script).
- **Missing/special-value handling:**
  - 45 missing `Scientific name` values remain `NaN`.
  - Any unexpected blank `Foodname in English` fails extraction immediately.
- **Validation rule:**
  - `food_name`: required non-blank string (`validate_required_string_columns`).
  - `local_name`, `scientific_name`: optional text metadata (must be excluded from numeric nutrient checks).
  - `is_calculated_recipe`: must be treated as metadata if passed to `validate_food_composition()` (otherwise it would be flagged as a boolean value in a nutrient column!).
- **Unresolved decisions:**
  - Should `*` remain inside `food_name` verbatim, or be moved into a separate boolean flag only? (Recommendation: keep `food_name` verbatim **and** expose `is_calculated_recipe`.)
  - Should a separate Unicode Bengali script name column be added later for frontend display? (Not present in `FCDB_7_4_14.xlsx`; would require a separate verified source.)

---

## 3. Food Groups & Source/Bibliography References

- **Source column/sheet:**
  - `UserDB_Main_table` divider rows (15 rows matching `^\d{2}\s+.+$`, e.g., `"01 Cereals and their products"` … `"15 Miscellaneous"`).
  - `UserDB_Main_table`, column `E` (`Source/BiblioID`, 0 missing; e.g., `"P1, P6(101), DK7(0024),  UK6(11-004), US25(20004)"`).
  - `Bibliography` sheet, columns `A` (`BiblioID`) and `B` (`References`, 198 data rows).
- **Target field:**
  - `food_group_code` (metadata, e.g., `"01"`, preserved as `str` to keep leading zero)
  - `food_group` (metadata; already in `FOOD_COMPOSITION_METADATA_COLUMNS`)
  - `source` (metadata; already in `FOOD_COMPOSITION_METADATA_COLUMNS`, storing raw `Source/BiblioID` string)
- **Transformation rule:**
  - Carry forward the most recent food-group divider row to every subsequent food row until the next divider row.
  - Split group code (`"01"`) and group label (`"Cereals and their products"`), trimming whitespace (note trailing spaces in source headers like `'01 Cereals and their products '`).
  - Keep `Source/BiblioID` verbatim as `source` (do not discard sub-identifiers in parentheses).
- **Missing/special-value handling:**
  - A food row appearing before any group divider row fails extraction as an ungrouped structural error.
  - Missing `Source/BiblioID` remains `NaN` (currently 0 missing).
- **Validation rule:**
  - `food_group_code` must be declared in `metadata_columns` (and loaded as `str`) so leading zeros survive and numeric checks do not run on it.
  - `food_group` and `source` are already in `FOOD_COMPOSITION_METADATA_COLUMNS`.
  - Optional future audit check: verify every `BiblioID` token in `source` resolves in the `Bibliography` sheet.
- **Unresolved decisions:**
  - Whether to also emit a normalized `bibliography_lookup.csv` from the `Bibliography` sheet for citation provenance in the report/UI.
  - Note source typo `"12 Milk and its product"` (singular) — preserve verbatim as `food_group` or normalize during reporting only.

---

## 4. Food States (Embedded in English Food Names)

`FCDB_7_4_14.xlsx` has **no dedicated `state` column**. Keyword audit across the 381 food rows found:

| Source Keyword | Count | Co-occurrence with `raw` / `boiled` | Examples |
| --- | ---: | --- | --- |
| `raw` | 245 | 12 with `dried`; 9 with `parboiled` | `01_0001 Barley, whole-grain, raw` |
| `boiled` | 43 | 1 with `parboiled`; mostly `boiled* (without salt)` | `01_0039 Rice, brown, parboiled, milled, boiled* (without salt)` |
| `dried` | 28 | 12 with `raw`, 0 with `boiled`, 16 standalone | `01_0005 Maize/corn, yellow, dried, raw` |
| `parboiled` | 10 | 9 with `raw`, 1 with `boiled`, 0 standalone | `01_0012 Rice, BR-28, parboiled, milled, raw` |
| `powder` | 7 | 0 with `raw`/`boiled`, 7 standalone (watch parenthetical matches!) | `12_0005 Milk, cow, powder, skimmed`; `14_0002 Coffee infusion (...milk powder...)` |
| `salted` | 3 | 0 with `raw`/`boiled`, 3 standalone | `01_0023 Rice, puffed, salted`; `13_0001 Butter, salted` |
| `fresh` | 1 | 0 with `raw`/`boiled`, 1 standalone | `07_0019 Spearmint leaves, fresh` |
| `<unspecified>` | 66 | No keyword matched | `01_0034 Biscuit, sweet*`; `01_0035 Plain Khichuri*`; `15_0001 Baking powder` |

- **Source column/sheet:** `UserDB_Main_table`, column `B` (`Foodname in English`).
- **Target field:**
  - `state` (pipeline join/validation key; currently restricted to `{"raw", "cooked"}` in `ALLOWED_FOOD_STATES`)
  - `preparation_detail` (metadata string preserving exact extracted preparation cue, e.g., `"boiled (without salt)"`, `"raw"`, `"dried"`, `"unspecified"`)
  - `processing_modifiers` (metadata string for orthogonal modifiers: `"dried"`, `"parboiled"`, `"powder"`, `"salted"`, `"fresh"`)
- **Transformation rule (proposed conservative mapping — requires approval before coding):**
  1. Treat `dried`, `parboiled`, `powder`, `salted`, and `fresh` as **modifiers**, NOT mutually exclusive cooking states (because `dried` and `parboiled` frequently co-occur with `raw`, and `powder` can appear inside an ingredient description like `Coffee infusion`).
  2. `raw` → `state = "raw"`, `preparation_detail = "raw"`.
  3. `boiled` → **candidate mapping** `state = "cooked"`, `preparation_detail = "boiled"` (plus preserve `(without salt)` / `*`). *Do NOT assume `boiled == cooked` silently:* this abstraction intentionally maps a specific wet-heat method (`boiled`, EuroFIR RF/YF-calculated) into NutriWise's coarser `cooked` category.
  4. `dried` (standalone, 16 rows), `powder` (7), `salted` (3), `fresh` (1), and `<unspecified>` (66): **do NOT guess `"raw"` or `"cooked"` silently.** Either assign an explicit unresolved state (e.g., `"unspecified"` / `"unknown"`, requiring an `ALLOWED_FOOD_STATES` update) OR maintain a manually reviewed item-level mapping file (e.g., `Plain Khichuri*` is cooked, `Biscuit, sweet*` is baked/processed, `Spearmint leaves, fresh` is raw) with human sign-off and provenance.
- **Missing/special-value handling:**
  - Never silently default `<unspecified>` rows to `"raw"`.
  - Keep `raw` and `boiled`/`cooked` strictly distinguishable.
  - Guard against naive regex matches inside parenthetical ingredient lists (e.g., `milk powder` in `14_0002 Coffee infusion`).
- **Validation rule:**
  - `state` must pass `validate_food_states()` against `ALLOWED_FOOD_STATES`.
  - `preparation_detail` and `processing_modifiers` must be declared as metadata columns.
- **Unresolved decisions (must be approved by team):**
  1. Keep `ALLOWED_FOOD_STATES = {"raw", "cooked"}` and maintain a curated manual override table for the 93 non-`raw`/non-`boiled` rows, **OR** expand `ALLOWED_FOOD_STATES` (e.g., add `"boiled"`, `"processed"`, `"dried"`, `"unspecified"`)?
  2. Approve or reject the lossy mapping `boiled` → `cooked` (with `preparation_detail` preserving `"boiled"`).
  3. Define explicit handling for composite/recipe items (`Plain Khichuri*`, `Plain pulao*`, `Biscuit, sweet*`, `Bread`).

---

## 5. Nutrient Component Names, TAGNAMEs & Units

- **Source column/sheet:** `UserDB_Main_table` cols `H`–`AK` (row 1 = TAGNAME + unit; row 2 = description), cross-referenced with `Components` sheet Table 1 (rows 6–36).
- **Important note on column names:** NutriWise `validate_food_composition()` accepts arbitrary numeric nutrient column names (excluding schema/metadata columns), and `synthetic_nutrient_requirements.csv` uses `<name>_<unit>` naming (`nutrient_a_g`, `nutrient_b_mg`). Using lowercase INFOODS-aligned names with explicit unit suffixes keeps units unambiguous and avoids irregular spacing in raw Excel headers (`FATCE  (g)`, `VITB6A  (mg)`).

| Col | Source Header (Row 1) | Description (Row 2) | Unit | Proposed Target Field | Special Markers (`[x]` / `Tr`) |
| --- | --- | --- | --- | --- | --- |
| `H` | `WATER (g)` | Water | `g` | `water_g` | 0 / 1 |
| `I` | `PROT (g)` | Protein | `g` | `protein_g` | 0 / 0 |
| `J` | `FATCE  (g)` | Fat (by Soxhlet) | `g` | `fat_g` | 0 / 0 |
| `K` | `CHOAVLDF  (g)` | Carbohydrate available (by difference) | `g` | `carbohydrate_available_g` | 1 / 2 |
| `L` | `FIBTG or [FIBC]  (g)` | Total dietary fibre, or `[crude fibre]` | `g` | `fibre_g` | 35 / 0 |
| `M` | `ASH  (g)` | Ash | `g` | `ash_g` | 0 / 2 |
| `N` | `CA (mg)` | Calcium | `mg` | `calcium_mg` | 5 / 1 |
| `O` | `FE (mg)` | Iron | `mg` | `iron_mg` | 9 / 3 |
| `P` | `MG (mg)` | Magnesium | `mg` | `magnesium_mg` | 2 / 3 |
| `Q` | `P (mg)` | Phosphorus | `mg` | `phosphorus_mg` | 1 / 3 |
| `R` | `K (mg)` | Potassium | `mg` | `potassium_mg` | 2 / 1 |
| `S` | `NA (mg)` | Sodium | `mg` | `sodium_mg` | 4 / 1 |
| `T` | `ZN (mg)` | Zinc | `mg` | `zinc_mg` | 0 / 2 |
| `U` | `CU (mg)` | Copper | `mg` | `copper_mg` | 0 / 2 |
| `V` | `VITA_RAE (mcg)` | Vitamin A (RAE) | `mcg` | `vitamin_a_rae_mcg` | 1 / 1 |
| `W` | `RETOL (mcg)` | Retinol | `mcg` | `retinol_mcg` | 0 / 0 |
| `X` | `CARTBEQ or [CARTB] (mcg)` | Beta-carotene eq., or `[beta-carotene]` | `mcg` | `beta_carotene_eq_mcg` | 66 / 16 |
| `Y` | `CARTA (mcg)` | Alpha-carotene | `mcg` | `alpha_carotene_mcg` | 0 / 0 |
| `Z` | `CARTB (mcg)` | Beta-carotene | `mcg` | `beta_carotene_mcg` | 4 / 0 |
| `AA` | `CRYPX (mcg)` | Cryptoxanthin, total | `mcg` | `cryptoxanthin_mcg` | 0 / 0 |
| `AB` | `VITD (mcg)` | Vitamin D | `mcg` | `vitamin_d_mcg` | 4 / 8 |
| `AC` | `VITE, or [TOCPHA] (mg)` | Vitamin E, or `[alpha-tocopherol]` | `mg` | `vitamin_e_mg` | 127 / 1 |
| `AD` | `THIA (mg)` | Thiamin | `mg` | `thiamin_mg` | 2 / 2 |
| `AE` | `RIBF (mg)` | Riboflavin | `mg` | `riboflavin_mg` | 0 / 4 |
| `AF` | `NIAEQ, or [NIA] (mg)` | Niacin eq., or `[Niacin]` | `mg` | `niacin_eq_mg` | 121 / 5 |
| `AG` | `NIA (mg)` | Niacin, preformed | `mg` | `niacin_mg` | 1 / 5 |
| `AH` | `NIATRP (mg)` | Niacin eq. from tryptophan | `mg` | `niacin_from_tryptophan_mg` | 0 / 2 |
| `AI` | `VITB6A  (mg)` | Vitamin B6 | `mg` | `vitamin_b6_mg` | 0 / 0 |
| `AJ` | `FOL (mcg)` | Folate | `mcg` | `folate_mcg` | 2 / 2 |
| `AK` | `ASCL (mg)` | L-ascorbic acid (Vitamin C) | `mg` | `vitamin_c_mg` | 0 / 85 |

- **Transformation rule:**
  - Map columns strictly by exact column position + trimmed header match (verify against expected TAGNAME so shifted spreadsheets fail fast).
  - Do **not** alter numeric units during extraction (keep `g`, `mg`, `mcg` as published in `FCDB_7_4_14.xlsx`).
  - Annex sheets (`Annex_Amio acids`, `Annex_ Fatty acids`, `Annex_Antioxidants`, `Annex_Antinutrients`, `Annex_Sugar`) are out of scope for initial main-table extraction; note exact sheet-name typo `'Annex_Amio acids'` and leading space `'Annex_ Fatty acids'` if ingested later.
- **Missing/special-value handling:**
  - Blank cells → `NaN` (never `0`). High missingness columns include `cryptoxanthin_mcg` (50.9%), `alpha_carotene_mcg` (48.0%), `niacin_from_tryptophan_mg` (41.5%), `vitamin_e_mg` (35.4%), `beta_carotene_mcg` (27.3%), `folate_mcg` (22.3%).
  - Note: true published `0` values (e.g., `RETOL = 0` in 267 plant foods) remain `0.0` — distinct from `NaN` (missing) and `Tr` (trace).
- **Validation rule:**
  - Every nutrient column must pass `validate_numeric_column(..., allow_negative=False, allow_missing=True)` — finite, non-boolean, `>= 0`, `NaN` preserved.
  - Note: `UNIT_FAMILIES` in `schemas.py` currently lists `mg`, `g`, `100g`, `kg` (not `mcg`/`µg` or `kcal`/`kJ`). Adding nutrient-level unit families should be considered when aligning with `nutrient_requirements`.
- **Unresolved decisions:**
  - Confirm final column naming convention: human-readable (`protein_g`, `calcium_mg`) vs exact TAGNAME (`prot_g`, `ca_mg`).
  - Confirm which subset of the 30 nutrients + energy will be constrained by the optimization target table (`nutrient_requirements.csv` does not yet exist with real guidelines).
  - Decide whether to keep `fibre_g` (`FIBTG` mixed with `[FIBC]`) in one column with a method flag, or split into two separate columns (`fibtg_g`, `fibc_g`) — same question applies to `CARTBEQ`/`CARTB`, `VITE`/`TOCPHA`, and `NIAEQ`/`NIA`.

---

## 6. Energy Field (`ENERC`) Parsing & Anomaly Handling

- **Source column/sheet:** `UserDB_Main_table`, column `G` (`ENERC (kcal) kJ`).
- **Observed formats (all 381 rows are strings):**
  - **380 rows:** `(kcal)kJ`, e.g., `(324)1360`.
  - **1 anomaly:** Row 1014 (`15_0001`, `Baking powder`) = **`172(731)`** (parentheses reversed: `kcal` outside, `kJ` inside; sanity check: `172 * 4.184 = 719.65 kJ` and `731 / 4.184 = 174.71 kcal`, matching the ~2–3% rounding seen in FCTB energy values).
- **Target fields:**
  - `energy_kcal` (numeric, kcal per 100 g edible portion)
  - `energy_kj` (numeric, kJ per 100 g edible portion)
  - `energy_parse_flag` (optional metadata: `"standard"`, `"reversed_parens"`, `"unparsed"`)
- **Transformation rule:**
  1. First match standard pattern `^\(\s*([\d.]+)\s*\)\s*([\d.]+)$` → `(group1=kcal, group2=kJ)`, `energy_parse_flag = "standard"`.
  2. Only if standard fails, match reversed pattern `^([\d.]+)\s*\(\s*([\d.]+)\s*\)$` → **verify** physical plausibility `|kcal * 4.184 - kJ| / kJ <= 0.05` (or explicit row allowlist `{"15_0001"}`), emit `(kcal, kJ)`, and set `energy_parse_flag = "reversed_parens"` with an audit warning logged.
  3. Any other non-blank pattern fails extraction (do not guess).
- **Missing/special-value handling:**
  - Blank cells → `(NaN, NaN)` (currently 0 blank).
  - Never compute missing `kJ` from `kcal` or vice versa during extraction without explicit provenance.
- **Validation rule:**
  - `energy_kcal` and `energy_kj`: finite, non-boolean, `>= 0`.
  - Cross-field sanity check (warning, not silent overwrite): flag any row where `kcal > 0` and `kJ > 0` diverge from `4.184` factor by more than an approved tolerance (e.g., 5–10%, since source rounding may differ slightly).
  - `energy_parse_flag`: must be treated as metadata (excluded from numeric validation).
- **Unresolved decisions:**
  - Confirm whether `15_0001` should be parsed via the plausibility-checked reversed regex rule or an explicit code-specific correction entry in the extractor config.

---

## 7. Special Nutrient Markers (`Tr`, `[x]`, Alternate-Method Markers)

Across `UserDB_Main_table` columns `H`–`AK`, **539** non-numeric marker cells exist (0 dashes, 0 negative numbers):

- **`Tr` (trace): 152 cells** — heaviest in `ASCL` (85), `CARTBEQ` (16), `VITD` (8), `NIA` (5), `RIBF` (4), `FE` (3), `MG` (3), `P` (3), `CHOAVLDF` (2), `ASH` (2), `ZN` (2), `CU` (2), `THIA` (2), `NIATRP` (2), `FOL` (2), `WATER` (1), `CA` (1), `K` (1), `NA` (1), `VITA_RAE` (1), `VITE` (1).
- **`[x]` (bracketed numeric value): 387 cells** — concentrated in the 4 alternate-method columns (`VITE/[TOCPHA]`: 127, `NIAEQ/[NIA]`: 121, `CARTBEQ/[CARTB]`: 66, `FIBTG/[FIBC]`: 35), **plus 38 cells across 13 other columns** (`FE`: 9, `CA`: 5, `NA`: 4, `CARTB`: 4, `VITD`: 4, `MG`: 2, `K`: 2, `THIA`: 2, `FOL`: 2, `CHOAVLDF`: 1, `P`: 1, `VITA_RAE`: 1, `NIA`: 1).

- **Source column/sheet:** `UserDB_Main_table`, columns `H`–`AK` (and `Components` sheet definitions, e.g., row 14 `FIBTG or [FIBC]`, row 28 `CARTBEQ or [CARTB]`, row 30 `VITE or [TOCPHA]`, row 33 `NIAEQ [NIA]`, row 218 explaining `[ ]` for beta-carotene).
- **Target field:**
  - Numeric nutrient column (`<nutrient>_<unit>`)
  - **Recommended companion provenance representation** (choose one before implementation):
    - *Option A (long-form sidecar file, cleanest for existing validators):* `fct_value_flags.csv` with `(food_id, nutrient, raw_value, flag)` where `flag ∈ {"trace", "bracketed_alternate_method"}`. Keeps `food_composition.csv` strictly numeric + metadata columns!
    - *Option B (wide companion flag columns):* `<nutrient>_<unit>_flag` in the same CSV (requires registering all 30 `*_flag` columns in `metadata_columns`).
- **Transformation rule:**
  - **`Tr`:** Preserve numeric cell as `NaN` and record `flag = "trace"`, `raw_value = "Tr"`. Do **not** silently convert `Tr` to `0`! (Trace indicates presence below quantification limit, distinct from analytical zero and from missing/unmeasured.)
  - **`[x]`:** Strip outer brackets **only** when parsing to numeric `float(x)` **and simultaneously** recording `flag = "bracketed_alternate_method"`, `raw_value = "[x]"`. Never silently discard the bracket distinction.
  - **Any other non-numeric text:** Fail extraction loudly (zero other text markers currently exist in `FCDB_7_4_14.xlsx`).
- **Missing/special-value handling:**
  - Distinguish **four** states accurately: (1) measured numeric value (including published `0`), (2) `NaN` (blank/missing), (3) `trace` (`Tr`, numeric `NaN` + flag), (4) `bracketed_alternate_method` (`[x]`, parsed numeric + flag, or split column).
- **Validation rule:**
  - Parsed numeric values must satisfy `validate_numeric_column(..., allow_negative=False, allow_missing=True)` (finite, non-boolean, `>= 0`).
  - Raw `Tr` or `[x]` strings intentionally fail `validate_food_composition()` until transformed, preventing accidental unflagged ingestion.
- **Unresolved decisions (must be approved by team):**
  1. **Sidecar `fct_value_flags.csv` (Option A)** vs **wide `*_flag` columns (Option B)**?
  2. For optimization later, should `Tr` be treated conservatively as lower-bound `0` / excluded from minimum-nutrient credit (documented as an optimization-layer policy, **not** baked into the cleaned CSV)?
  3. For the 4 dual-method columns (`FIBTG/[FIBC]`, `CARTBEQ/[CARTB]`, `VITE/[TOCPHA]`, `NIAEQ/[NIA]`), should bracketed values be kept in the same column with flags, or excluded/separated when strict method comparability is required?
  4. Verify in the `Components`/published PDF text what `[x]` signifies for the 13 non-dual-method columns (e.g., `FE`: 9, `CA`: 5, `NA`: 4) — typically borrowed/tentative/alternate-method values; confirm before documenting a single uniform label.

---

## 8. Missing Edible Portion (`EDIBLE`) Values

- **Source column/sheet:** `UserDB_Main_table`, column `F` (`EDIBLE`). `Components` row 7 defines it as: *"Edible portion coefficient (calculated as the edible portion of the total food as purchased)"* (unit: `ratio`).
- **Audit facts:** 353 valid numeric values in `[0.3, 1.0]`, 0 non-numeric, 0 `<= 0`, 0 `> 1`, **28 missing (7.3%)**:
  - `09 Fish, shellfish and their products`: **23 / 72**
  - `10 Meat, poultry and their products`: **2 / 16**
  - `04 Leafy vegetables`: **1 / 36**
  - `08 Fruits`: **1 / 43**
  - `15 Miscellaneous`: **1 / 8**
- **Target field:** `edible_portion` (already declared in `FOOD_COMPOSITION_SCHEMA.numeric_columns`, `strictly_positive_columns`, `nullable_numeric_columns`, and `upper_bounded_columns=(("edible_portion", 1.0),)`).
- **Transformation rule:** Direct numeric parse (`float`) preserving blank cells as `NaN`.
- **Missing/special-value handling:**
  - Leave all 28 missing values as `NaN`. **Never** impute `1.0` or food-group averages.
  - Note: because FCTB nutrients are already `per_100g_edible_portion`, `EDIBLE` is required only when converting between **as-purchased market weight** and **edible nutrient content**.
- **Validation rule:**
  - `validate_food_composition()` accepts `NaN` and enforces `0 < edible_portion <= 1` for all present values.
  - Existing guard `require_edible_portion(df)` **blocks** AP↔EP conversion on any DataFrame slice containing missing `edible_portion` values (must filter or explicitly resolve missing fish/meat edible factors before market-price weight conversion!).
- **Unresolved decisions:**
  - Should the 28 rows with missing `edible_portion` be (a) excluded from the optimizable food basket until authoritative Bangladeshi EP coefficients are sourced, or (b) retained in the master FCT CSV with `NaN` and filtered only at the optimization-input assembly step? (Recommendation: **(b)** — keep all 381 rows in the cleaned FCT CSV, and exclude/block at conversion time via `require_edible_portion()`.)

---

## 9. Raw / Boiled Food Entries with Separate FCT IDs

- **Source column/sheet:** `UserDB_Main_table` columns `A` (`Code`) and `B` (`Foodname in English`).
- **Audit facts:** **33** base food names appear in both `raw` and `boiled` variants under **separate** FCT `Code` IDs. Examples:
  - `01_0021 Rice, brown, parboiled, milled, raw` ↔ `01_0039 Rice, brown, parboiled, milled, boiled* (without salt)`
  - `03_0005 Brinjal, purple, long, raw` ↔ `03_0033 Brinjal, purple, long, boiled* (without salt)`
  - `04_0005 Amaranth, leaves, green, raw` ↔ `04_0033 Amaranth, leaves, green, boiled* (without salt)`
  - `11_0001 Egg, chicken, farmed, raw` ↔ `11_0005 Egg, chicken, farmed, boiled* (without salt)`
- **Structural mismatch with NutriWise:**
  - NutriWise's schema key is `(food_id, state)` (`FOOD_COMPOSITION_SCHEMA.key_columns`, `MARKET_PRICE_SCHEMA.key_columns`, `consistency.py`).
  - Under NutriWise's model, one conceptual food (e.g., farmed chicken egg) shares a `food_id` across `state="raw"` and `state="cooked"`, whereas FCTB assigns two unrelated codes (`11_0001` and `11_0005`).
- **Target field:**
  - **Option A (recommended for initial extraction — lossless, zero invented IDs):** Keep `food_id = Code` (`"11_0001"`, `"11_0005"`), keep `source_food_id = Code`, and assign `state` per §4. No IDs are merged or lost.
  - **Option B (paired canonical ID sidecar table):** Create a manually verified mapping table `food_state_pairs.csv` (`canonical_food_id`, `source_food_id`, `state`, `pairing_verified`) linking the 33 pairs (and keeping all unpaired foods 1:1). **Do not** auto-merge via regex alone without human verification (e.g., `01_0037 Rice, BR-28, boiled*` vs `01_0012 Rice, BR-28, parboiled, milled, raw` differ in wording).
- **Missing/special-value handling:** Never merge two FCT records into one row or drop the boiled row; keep every published record distinct.
- **Validation rule:**
  - Uniqueness holds under both Option A (`(Code, state)` is unique because `Code` is unique) and Option B (if and only if every verified `canonical_food_id` has at most one row per `state`).
  - Downstream `check_dataset_consistency()` compares `(food_id, state)` against `market_prices`; whichever ID strategy is selected **must** be adopted consistently by the market-price mapping layer.
- **Unresolved decisions:**
  - Choose Option A vs Option B before acquiring/mapping Bangladeshi market price data.
  - Note: in Bangladesh markets, households buy **raw** food items (as-purchased), so optimization must carefully decide whether to price raw items and apply FCT retention/yield factors (from the `Retention & Yield Factors` sheet) OR price raw items mapped to their `raw` FCT entry (or manually pair to `boiled` with explicit yield factor — never silently!).

---

## 10. Compatibility with Existing NutriWise Schemas & Validators

| Existing Component | Current Behavior | Impact / Required Change in Future Implementation Task (NOT this PR) |
| --- | --- | --- |
| `schemas.py` — `FOOD_COMPOSITION_SCHEMA` | `required_columns=("food_id", "food_name", "state", "basis_unit")`; `numeric_columns=("edible_portion",)` | Compatible once FCT headers are mapped and `basis_unit="100g"`, `nutrient_basis="per_100g_edible_portion"` are attached. |
| `schemas.py` — `FOOD_COMPOSITION_METADATA_COLUMNS` | Lists `food_group`, `category`, `local_name`, `scientific_name`, `region`, `source`, `citation`, `notes`, `remarks`, `data_quality` | Does **not** include proposed fields: `source_food_id`, `food_group_code`, `preparation_detail`, `processing_modifiers`, `is_calculated_recipe`, `energy_parse_flag` (or any `*_flag` columns). Either add them to `FOOD_COMPOSITION_METADATA_COLUMNS` or pass via `metadata_columns={...}` when calling `validate_food_composition()` / `load_food_composition()`. |
| `schemas.py` — `ALLOWED_FOOD_STATES` | `frozenset({"raw", "cooked"})` | Rejects `"boiled"`, `"dried"`, `"unspecified"`, etc. Must either map conservatively via reviewed override table or expand `ALLOWED_FOOD_STATES` (and update tests). |
| `schemas.py` — `ALLOWED_NUTRIENT_BASES` | `frozenset({"per_100g_edible_portion", "per_100g_as_purchased"})` | Exact match! FCTB is `per_100g_edible_portion`. |
| `schemas.py` — `UNIT_FAMILIES` | Mass (`mg`, `g`, `100g`, `kg`), volume (`ml`, `100ml`, `l`, `litre`, `liter`), count (`piece`, `pcs`, `dozen`) | Missing `mcg`/`µg` and energy (`kcal`, `kJ`) if nutrient-level unit checks are added later. Also note FCTB reports **beverages/liquids per 100 g**, not per 100 ml — pairing a liquid FCTB row (`basis_unit="100g"`) with a litre market price (`unit="litre"`) will correctly trigger `Incompatible units` unless density is sourced! |
| `loader.py` — `load_csv()` | Preserves `dtype=str` on schema string & metadata columns with `keep_default_na=True` | Already preserves leading-zero `food_id`s (`"01_0001"`). Must also preserve `food_group_code` (`"01"`) and `source_food_id` as `str`. |
| `validators.py` — `validate_food_composition()` | Rejects `Tr`, `[x]`, combined `(kcal)kJ`, and non-numeric unlisted metadata columns; preserves `NaN` | Works cleanly once extraction outputs clean numeric columns, flags, and registered metadata columns. |
| `validators.py` — `require_edible_portion()` | Blocks conversion if any `edible_portion` is `NaN` | Will correctly block the 28 FCTB rows missing `EDIBLE` unless filtered or explicitly supplied with verified values. |
| `consistency.py` — `check_dataset_consistency()` | Matches `(food_id, state)` strictly between composition and market prices | Requires market prices to use the same ID convention chosen in §9 and compatible unit families (`100g` vs `kg`/`g`, with explicit attention to liquids sold in `litre`). |

---

## Summary of Unresolved Decisions Requiring Approval Before Extraction Coding

1. **Food state taxonomy (§4):** Keep `ALLOWED_FOOD_STATES = {"raw", "cooked"}` with a manually reviewed mapping table for the 93 non-`raw`/non-`boiled` rows, or expand `ALLOWED_FOOD_STATES`? Confirm whether `boiled` → `cooked` (with `preparation_detail="boiled"`) is approved.
2. **Raw/boiled dual-ID pairs (§9):** Keep `food_id = Code` (Option A) or introduce a verified `canonical_food_id` mapping table for the 33 raw/boiled pairs (Option B)?
3. **Trace (`Tr`) & bracketed (`[x]`) provenance storage (§7):** Sidecar `fct_value_flags.csv` (Option A) vs wide `*_flag` columns (Option B)? Confirm meaning of `[x]` in the 13 non-dual-method columns against the published FCTB documentation PDF.
4. **Dual-method nutrient columns (§5):** Keep merged columns (`fibre_g`, `beta_carotene_eq_mcg`, `vitamin_e_mg`, `niacin_eq_mg`) with alternate-method flags, or split into separate TAGNAME columns?
5. **Nutrient column naming (§5):** Human-readable (`protein_g`, `calcium_mg`) vs TAGNAME-based (`prot_g`, `ca_mg`)?
6. **`ENERC` reversed anomaly (§6):** Plausibility-checked reversed regex vs explicit allowlist for `15_0001` (`172(731)`)?
7. **28 missing `EDIBLE` rows (§8):** Retain in cleaned FCT CSV as `NaN` and filter only at AP↔EP conversion (recommended), vs exclude earlier?
8. **Beverages/liquids basis mismatch (§10):** How to handle FCTB liquids reported per `100g` against market prices sold per `litre` (do not invent density values).
9. **Missing datasets:** Real Bangladeshi market price CSV and authoritative daily nutrient requirement CSV (`min_daily`/`max_daily` matching exact target nutrients/units) are still required prior to consistency integration and optimization.
