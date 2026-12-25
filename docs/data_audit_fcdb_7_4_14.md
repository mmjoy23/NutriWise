# Audit Report: `FCDB_7_4_14.xlsx`

> Generated read-only by `src/nutriwise/data/audit_fct.py`. No source cells were modified, imputed, or integrated into the optimization pipeline.

## 1. Source File Integrity

- **Filename:** `FCDB_7_4_14.xlsx`
- **Size (bytes):** `775,096`
- **SHA-256:** `899a0346fd8a8e0cc65c87688ae719cd7d3f0c99bf15c2aa8a53ce2314cfa9e0`
- **Note:** Raw Excel workbook is NOT committed to the repository.

## 2. Worksheet Inventory

| Worksheet | State | Declared Dimension | XML Rows | Merged Ranges |
| --- | --- | --- | ---: | ---: |
| `Introduction` | visible | `A1:A44` | 23 | 0 |
| `Components` | visible | `A1:D244` | 244 | 9 |
| `Key Foods` | visible | `A2:F61` | 46 | 12 |
| `Retention & Yield Factors` | visible | `A3:J138` | 133 | 85 |
| `UserDB_Main_table` | visible | `A1:IV1058` | 1043 | 0 |
| `Annex_Amio acids` | visible | `A1:Z50` | 50 | 6 |
| `Annex_ Fatty acids` | visible | `A1:IV80` | 80 | 0 |
| `Annex_Antioxidants` | visible | `A1:HE88` | 88 | 0 |
| `Annex_Antinutrients` | visible | `A1:IG94` | 94 | 0 |
| `Annex_Sugar` | visible | `A1:AA61` | 61 | 0 |
| `Bibliography` | visible | `A1:B199` | 199 | 0 |

## 3. Main Table Row Structure (`UserDB_Main_table`)

- **Food records (`XX_XXXX`):** 381
- **Food group divider rows:** 15
- **SD / min-max rows:** 309
- **Sample count (`n`) rows:** 324
- **Blank XML rows:** 12
- **Other/unclassified rows:** 0
- **Non-empty cells beyond header columns:** 0

## 4. Identifiers, Names & Provenance

- **Unique food IDs:** 381 / 381
- **Duplicate food IDs:** 0
- **Food IDs starting with `0`:** 315 / 381
- **Food IDs with leading/trailing whitespace:** 0
- **Missing English names:** 0
- **Missing Bengali names:** 0
- **Missing Scientific names:** 45
- **Missing `Source/BiblioID`:** 0
- **English names with `*` (recipe/calculated marker):** 54
- **Duplicate English names (case-insensitive):** 0

## 5. Food States (Embedded in English Names — No Dedicated `state` Column)

- **Entries with no state keyword (`<unspecified>`):** 66
- **Base food names with both `raw` and `boiled` under separate IDs:** 33

| Keyword | Count |
| --- | ---: |
| `raw` | 245 |
| `boiled` | 43 |
| `dried` | 28 |
| `parboiled` | 10 |
| `powder` | 7 |
| `salted` | 3 |
| `fresh` | 1 |

## 6. Energy (`ENERC`) Format Audit

- `(kcal)kJ`: 380
- `anomaly`: 1
- **Format anomalies:**
  - Row 1014 (`15_0001`): `172(731)`

## 7. Missing `EDIBLE` Portion Coefficient by Food Group

| Food Group | Missing | Total |
| --- | ---: | ---: |
| 04 Leafy vegetables | 1 | 36 |
| 08 Fruits | 1 | 43 |
| 09 Fish, shellfish and their products | 23 | 72 |
| 10 Meat, poultry and their products | 2 | 16 |
| 15 Miscellaneous | 1 | 8 |

## 8. Column-by-Column Audit (`F`–`AK`)

| Col | Header | Missing (%) | Numeric | Min | Max | Zeros | Neg | `[x]` | `Tr` | `-` | Other Text |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `F` | `EDIBLE` | 28 (7.3%) | 353 | 0.3 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| `G` | `ENERC (kcal) kJ` | 0 (0.0%) | 0 | - | - | 0 | 0 | 0 | 0 | 0 | 381 |
| `H` | `WATER (g)` | 0 (0.0%) | 380 | 0 | 100 | 8 | 0 | 0 | 1 | 0 | 0 |
| `I` | `PROT (g)` | 0 (0.0%) | 381 | 0 | 70.9 | 13 | 0 | 0 | 0 | 0 | 0 |
| `J` | `FATCE  (g)` | 0 (0.0%) | 381 | 0 | 100 | 9 | 0 | 0 | 0 | 0 | 0 |
| `K` | `CHOAVLDF  (g)` | 0 (0.0%) | 378 | 0 | 99.5 | 97 | 0 | 1 | 2 | 0 | 0 |
| `L` | `FIBTG or [FIBC]  (g)` | 3 (0.8%) | 343 | 0 | 53.1 | 125 | 0 | 35 | 0 | 0 | 0 |
| `M` | `ASH  (g)` | 0 (0.0%) | 379 | 0 | 99.8 | 7 | 0 | 0 | 2 | 0 | 0 |
| `N` | `CA (mg)` | 3 (0.8%) | 372 | 0 | 1.13e+04 | 6 | 0 | 5 | 1 | 0 | 0 |
| `O` | `FE (mg)` | 5 (1.3%) | 364 | 0 | 44.52 | 3 | 0 | 9 | 3 | 0 | 0 |
| `P` | `MG (mg)` | 19 (5.0%) | 357 | 0 | 994.2 | 7 | 0 | 2 | 3 | 0 | 0 |
| `Q` | `P (mg)` | 3 (0.8%) | 374 | 0 | 8430 | 7 | 0 | 1 | 3 | 0 | 0 |
| `R` | `K (mg)` | 11 (2.9%) | 367 | 0 | 6040 | 7 | 0 | 2 | 1 | 0 | 0 |
| `S` | `NA (mg)` | 15 (3.9%) | 361 | 0 | 3.934e+04 | 7 | 0 | 4 | 1 | 0 | 0 |
| `T` | `ZN (mg)` | 14 (3.7%) | 365 | 0 | 9.05 | 4 | 0 | 0 | 2 | 0 | 0 |
| `U` | `CU (mg)` | 19 (5.0%) | 360 | 0 | 9.67 | 6 | 0 | 0 | 2 | 0 | 0 |
| `V` | `VITA_RAE (mcg)` | 51 (13.4%) | 328 | 0 | 8250 | 80 | 0 | 1 | 1 | 0 | 0 |
| `W` | `RETOL (mcg)` | 39 (10.2%) | 342 | 0 | 3e+04 | 267 | 0 | 0 | 0 | 0 | 0 |
| `X` | `CARTBEQ or [CARTB] (mcg)` | 55 (14.4%) | 244 | 0 | 1.316e+04 | 92 | 0 | 66 | 16 | 0 | 0 |
| `Y` | `CARTA (mcg)` | 183 (48.0%) | 198 | 0 | 4990 | 146 | 0 | 0 | 0 | 0 | 0 |
| `Z` | `CARTB (mcg)` | 104 (27.3%) | 273 | 0 | 1.54e+04 | 83 | 0 | 4 | 0 | 0 | 0 |
| `AA` | `CRYPX (mcg)` | 194 (50.9%) | 187 | 0 | 3220 | 146 | 0 | 0 | 0 | 0 | 0 |
| `AB` | `VITD (mcg)` | 67 (17.6%) | 302 | 0 | 250 | 267 | 0 | 4 | 8 | 0 | 0 |
| `AC` | `VITE, or [TOCPHA] (mg)` | 135 (35.4%) | 118 | 0 | 42.77 | 13 | 0 | 127 | 1 | 0 | 0 |
| `AD` | `THIA (mg)` | 24 (6.3%) | 353 | 0 | 2.264 | 17 | 0 | 2 | 2 | 0 | 0 |
| `AE` | `RIBF (mg)` | 23 (6.0%) | 354 | 0 | 2.755 | 13 | 0 | 0 | 4 | 0 | 0 |
| `AF` | `NIAEQ, or [NIA] (mg)` | 25 (6.6%) | 230 | 0 | 41.8 | 13 | 0 | 121 | 5 | 0 | 0 |
| `AG` | `NIA (mg)` | 25 (6.6%) | 350 | 0 | 38.63 | 13 | 0 | 1 | 5 | 0 | 0 |
| `AH` | `NIATRP (mg)` | 158 (41.5%) | 221 | 0 | 7.708 | 5 | 0 | 0 | 2 | 0 | 0 |
| `AI` | `VITB6A  (mg)` | 61 (16.0%) | 320 | 0 | 4.07 | 14 | 0 | 0 | 0 | 0 | 0 |
| `AJ` | `FOL (mcg)` | 85 (22.3%) | 292 | 0 | 588 | 17 | 0 | 2 | 2 | 0 | 0 |
| `AK` | `ASCL (mg)` | 4 (1.0%) | 292 | 0 | 453.3 | 103 | 0 | 0 | 85 | 0 | 0 |

## 9. Annex Worksheet Code Overlap

| Worksheet | Food Rows | Unique Codes | Duplicates | Missing in Main Table |
| --- | ---: | ---: | ---: | ---: |
| `Annex_Amio acids` | 40 | 40 | 0 | 0 |
| `Annex_ Fatty acids` | 42 | 42 | 0 | 0 |
| `Annex_Antioxidants` | 63 | 63 | 0 | 0 |
| `Annex_Antinutrients` | 66 | 66 | 0 | 0 |
| `Annex_Sugar` | 36 | 36 | 0 | 0 |

## 10. Compatibility Issues with the Existing NutriWise Pipeline

1. **Multi-row header & interleaved non-food rows (`UserDB_Main_table`):**
   - Cannot be passed directly to `load_food_composition()` (`src/nutriwise/data/loader.py`).
   - Rows 1–2 are dual headers (TAGNAME+unit, then description), followed by 15 food-group divider rows, 309 `SD or min- max` rows, 324 `n` sample-count rows, and 12 blank XML rows alongside the 381 actual food records.
2. **Column name mismatch with `FOOD_COMPOSITION_SCHEMA` (`src/nutriwise/data/schemas.py`):**
   - Source uses `Code`, `Foodname in English`, `Foodname in Bengali`, `Scientific name`, `Source/BiblioID`, `EDIBLE`.
   - NutriWise expects `food_id`, `food_name`, `state`, `basis_unit`, and optional `edible_portion` / `nutrient_basis`.
   - `Foodname in Bengali` and `Source/BiblioID` are not yet in `FOOD_COMPOSITION_METADATA_COLUMNS` (existing list has `local_name`, `scientific_name`, `source`, etc.), so passing them unmapped would trigger numeric validation failure.
3. **Missing dedicated `state` column & state vocabulary gap:**
   - `ALLOWED_FOOD_STATES` only accepts `{"raw", "cooked"}`.
   - FCTB embeds states inside English names (`raw`: 245, `boiled`: 43, `dried`: 28, `parboiled`: 10, `powder`: 7, `salted`: 3, `fresh`: 1, `<unspecified>`: 66).
   - 33 base foods appear in both `raw` and `boiled` variants under **separate** `Code` IDs (e.g., `01_0021` raw vs `01_0039` boiled*), rather than sharing a `food_id` across `(food_id, state)` rows.
4. **Combined energy column (`ENERC (kcal) kJ`):**
   - All 381 rows are strings combining both units: 380 follow `(kcal)kJ` (e.g., `(324)1360`), and 1 anomaly (row 1014, `15_0001` Baking powder) reverses the parentheses to `172(731)`.
   - Must be split into separate numeric columns (e.g., `energy_kcal`, `energy_kj`) during extraction with an explicit anomaly check; raw strings fail `validate_numeric_column()`.
5. **Non-numeric nutrient markers (`[x]` and `Tr`):**
   - **387** bracketed numeric values (`[x]`, alternate definition/method such as `[FIBC]`, `[CARTB]`, `[TOCPHA]`, `[NIA]`) and **152** `Tr` (trace) markers will all be rejected as non-numeric by `validate_food_composition()`.
   - Must NOT be silently converted to `0` or stripped without preserving provenance flags (method/trace status).
6. **Missing `EDIBLE` portion values (28 / 381 = 7.3%):**
   - All 353 present values are valid numeric ratios in `[0.3, 1.0]`, and `validate_food_composition()` preserves the 28 `NaN` values.
   - However, `require_edible_portion()` will rightly block as-purchased ↔ edible-portion conversion for those 28 rows (23 of which are fish/shellfish).
7. **Leading-zero food IDs (`315 / 381 = 82.7%`):**
   - Food groups `01`–`09` use codes starting with `0` (e.g., `01_0001`). Already handled properly by `load_csv()` using `dtype={col: str}`.
8. **Nutrient basis & unit conventions:**
   - Per the `Components` sheet, **all values including beverages/liquids** are reported **`per_100g_edible_portion`** of fresh weight (`basis_unit = "100g"`, `nutrient_basis = "per_100g_edible_portion"`).
   - Headers contain irregular whitespace and unit formatting (`FATCE  (g)`, `mcg` vs `mg` vs `g`).
9. **Worksheet naming & XML dimension anomalies:**
   - `'Annex_Amio acids'` (typo for `Amino`) and `'Annex_ Fatty acids'` (leading space) require exact/normalized lookup if ever ingested.
   - `UserDB_Main_table` XML declares `A1:IV1058` (256 columns), though no non-empty cells exist past column `AK` (37 columns).
10. **No Excel reader dependency in `requirements.txt`:**
    - Neither `openpyxl` nor `xlrd` is installed in `.venv` (`audit_fct.py` uses Python stdlib `zipfile` + `xml.etree.ElementTree`).
11. **Missing market prices & daily nutrient requirements:**
    - `FCDB_7_4_14.xlsx` provides food composition only; Bangladeshi market prices and target daily nutrient requirements are still needed before running `check_dataset_consistency()` or optimization.

## 11. Remaining Limitations & Recommended Next Task (NW-DATA-05B)

- **Do not impute** missing values (especially `EDIBLE` for 28 items, `CARTA` 48.0%, `CRYPX` 50.9%, `NIATRP` 41.5%, `VITE` 35.4%) or replace `Tr` with `0` without explicit documented policy approved by the team.
- **Keep `FCDB_7_4_14.xlsx` out of Git** (store locally or in approved external storage and record its SHA-256).
- **Recommended next task (`NW-DATA-05B`):** Write an explicit, reversible, non-imputing FCTB extraction script that produces a schema-aligned `food_composition` CSV (preserving `raw`/`boiled`/etc. state flags, splitting `ENERC` safely including the `15_0001` reversed format, recording `[x]` and `Tr` provenance flags in companion columns rather than discarding them, setting `basis_unit="100g"` and `nutrient_basis="per_100g_edible_portion"`, and validating cleanly with `validate_food_composition()`). Also decide as a team whether to expand `ALLOWED_FOOD_STATES` and how to model the 33 `raw`/`boiled` pairs.

