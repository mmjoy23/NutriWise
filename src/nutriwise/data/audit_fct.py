"""Read-only audit utility for the Food Composition Table for Bangladesh (.xlsx).

Uses only the Python standard library (``zipfile`` and ``xml.etree.ElementTree``)
so workbooks can be audited without modifying the source file, imputing missing
values, or adding extra Excel reader dependencies.
"""

from __future__ import annotations

import argparse
import hashlib
import re
import xml.etree.ElementTree as ET
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"

MAIN_SHEET_NAME = "UserDB_Main_table"
FOOD_CODE_RE = re.compile(r"^\d{2}_\d{4}$")
FOOD_GROUP_RE = re.compile(r"^\d{2}\s+.+$")
ENERC_STANDARD_RE = re.compile(r"^\(\s*[\d.]+\s*\)\s*[\d.]+$")
BRACKETED_NUMBER_RE = re.compile(r"^\[[\d.]+\]$")

STATE_KEYWORDS: tuple[str, ...] = (
    "raw",
    "cooked",
    "boiled",
    "fried",
    "deep-fried",
    "deep fried",
    "stir-fried",
    "steamed",
    "roasted",
    "baked",
    "grilled",
    "dried",
    "smoked",
    "salted",
    "canned",
    "fermented",
    "pickled",
    "fresh",
    "parboiled",
    "toasted",
    "microwaved",
    "stewed",
    "curried",
    "curry",
    "powder",
)


def _col_to_idx(col: str) -> int:
    idx = 0
    for ch in col:
        idx = idx * 26 + (ord(ch.upper()) - ord("A") + 1)
    return idx - 1


def _idx_to_col(idx: int) -> str:
    col = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        col = chr(ord("A") + rem) + col
    return col


def _is_blank(value: object) -> bool:
    return value is None or (isinstance(value, str) and value.strip() == "")


def _try_float(value: object) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        return float(text)
    except ValueError:
        return None


def _load_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    return [
        "".join((t.text or "") for t in si.iter(f"{{{NS_MAIN}}}t"))
        for si in root.findall(f"{{{NS_MAIN}}}si")
    ]


def _read_sheet_rows(
    zf: zipfile.ZipFile, target: str, shared: list[str]
) -> tuple[str | None, int, list[tuple[int, dict[int, object]]]]:
    root = ET.fromstring(zf.read(target))
    dim_el = root.find(f"{{{NS_MAIN}}}dimension")
    dimension = dim_el.attrib.get("ref") if dim_el is not None else None
    merges = len(root.findall(f".//{{{NS_MAIN}}}mergeCells/{{{NS_MAIN}}}mergeCell"))

    rows_out: list[tuple[int, dict[int, object]]] = []
    for row_el in root.findall(f".//{{{NS_MAIN}}}sheetData/{{{NS_MAIN}}}row"):
        r_num = int(row_el.attrib.get("r", 0))
        cells: dict[int, object] = {}
        for c_el in row_el.findall(f"{{{NS_MAIN}}}c"):
            ref = c_el.attrib.get("r")
            if not ref:
                continue
            match = re.match(r"^([A-Za-z]+)(\d+)$", ref)
            if not match:
                continue
            c_idx = _col_to_idx(match.group(1))
            ctype = c_el.attrib.get("t", "")
            v_el = c_el.find(f"{{{NS_MAIN}}}v")
            is_el = c_el.find(f"{{{NS_MAIN}}}is")
            if ctype == "s" and v_el is not None and v_el.text is not None:
                val: object = shared[int(v_el.text)]
            elif ctype == "inlineStr" and is_el is not None:
                val = "".join((t.text or "") for t in is_el.iter(f"{{{NS_MAIN}}}t"))
            elif ctype == "b" and v_el is not None:
                val = v_el.text == "1"
            elif ctype == "str" and v_el is not None:
                val = v_el.text
            elif v_el is not None and v_el.text is not None:
                val = v_el.text
            else:
                val = None
            cells[c_idx] = val
        rows_out.append((r_num, cells))
    return dimension, merges, rows_out


@dataclass(frozen=True)
class SheetSummary:
    """Metadata summary for one worksheet."""

    name: str
    state: str
    dimension: str | None
    xml_rows: int
    merged_ranges: int


@dataclass(frozen=True)
class ColumnAudit:
    """Quantitative audit metrics for one numeric/value column in the main table."""

    column_letter: str
    header: str
    description: str
    missing_count: int
    numeric_count: int
    zero_count: int
    negative_count: int
    min_value: float | None
    max_value: float | None
    text_count: int
    bracketed_count: int
    trace_count: int
    dash_count: int
    other_text_count: int


@dataclass(frozen=True)
class AnnexOverlap:
    """Overlap check between an Annex worksheet's food codes and the main table."""

    sheet_name: str
    food_rows: int
    unique_codes: int
    duplicate_code_count: int
    missing_in_main: tuple[str, ...]


@dataclass(frozen=True)
class FctAuditReport:
    """Complete read-only audit report for an FCTB Excel workbook."""

    filename: str
    size_bytes: int
    sha256: str
    worksheets: tuple[SheetSummary, ...]
    food_record_count: int
    food_group_rows: tuple[str, ...]
    sd_row_count: int
    sample_count_row_count: int
    blank_row_count: int
    other_row_count: int
    non_empty_cells_beyond_header: int
    unique_food_ids: int
    duplicate_food_ids: tuple[str, ...]
    leading_zero_food_id_count: int
    whitespace_food_id_count: int
    missing_english_names: int
    missing_bengali_names: int
    missing_scientific_names: int
    missing_source_ids: int
    asterisk_english_names: int
    duplicate_english_names: int
    state_keyword_counts: tuple[tuple[str, int], ...]
    unspecified_state_count: int
    raw_boiled_pair_count: int
    edible_missing_by_group: tuple[tuple[str, int, int], ...]
    enerc_format_counts: tuple[tuple[str, int], ...]
    enerc_anomalies: tuple[tuple[int, str, str], ...]
    column_audits: tuple[ColumnAudit, ...]
    annex_overlaps: tuple[AnnexOverlap, ...]

    def format_markdown(self) -> str:
        """Render the audit report as deterministic GitHub-flavored Markdown."""
        total = self.food_record_count
        lines = [
            f"# Audit Report: `{self.filename}`",
            "",
            "> Generated read-only by `src/nutriwise/data/audit_fct.py`. "
            "No source cells were modified, imputed, or integrated into the optimization pipeline.",
            "",
            "## 1. Source File Integrity",
            "",
            f"- **Filename:** `{self.filename}`",
            f"- **Size (bytes):** `{self.size_bytes:,}`",
            f"- **SHA-256:** `{self.sha256}`",
            "- **Note:** Raw Excel workbook is NOT committed to the repository.",
            "",
            "## 2. Worksheet Inventory",
            "",
            "| Worksheet | State | Declared Dimension | XML Rows | Merged Ranges |",
            "| --- | --- | --- | ---: | ---: |",
        ]
        for sh in self.worksheets:
            lines.append(
                f"| `{sh.name}` | {sh.state} | `{sh.dimension or 'n/a'}` | {sh.xml_rows} | {sh.merged_ranges} |"
            )

        lines.extend(
            [
                "",
                f"## 3. Main Table Row Structure (`{MAIN_SHEET_NAME}`)",
                "",
                f"- **Food records (`XX_XXXX`):** {self.food_record_count}",
                f"- **Food group divider rows:** {len(self.food_group_rows)}",
                f"- **SD / min-max rows:** {self.sd_row_count}",
                f"- **Sample count (`n`) rows:** {self.sample_count_row_count}",
                f"- **Blank XML rows:** {self.blank_row_count}",
                f"- **Other/unclassified rows:** {self.other_row_count}",
                f"- **Non-empty cells beyond header columns:** {self.non_empty_cells_beyond_header}",
                "",
                "## 4. Identifiers, Names & Provenance",
                "",
                f"- **Unique food IDs:** {self.unique_food_ids} / {total}",
                f"- **Duplicate food IDs:** {len(self.duplicate_food_ids)}",
                f"- **Food IDs starting with `0`:** {self.leading_zero_food_id_count} / {total}",
                f"- **Food IDs with leading/trailing whitespace:** {self.whitespace_food_id_count}",
                f"- **Missing English names:** {self.missing_english_names}",
                f"- **Missing Bengali names:** {self.missing_bengali_names}",
                f"- **Missing Scientific names:** {self.missing_scientific_names}",
                f"- **Missing `Source/BiblioID`:** {self.missing_source_ids}",
                f"- **English names with `*` (recipe/calculated marker):** {self.asterisk_english_names}",
                f"- **Duplicate English names (case-insensitive):** {self.duplicate_english_names}",
                "",
                "## 5. Food States (Embedded in English Names — No Dedicated `state` Column)",
                "",
                f"- **Entries with no state keyword (`<unspecified>`):** {self.unspecified_state_count}",
                f"- **Base food names with both `raw` and `boiled` under separate IDs:** {self.raw_boiled_pair_count}",
                "",
                "| Keyword | Count |",
                "| --- | ---: |",
            ]
        )
        for kw, count in self.state_keyword_counts:
            lines.append(f"| `{kw}` | {count} |")

        lines.extend(
            [
                "",
                "## 6. Energy (`ENERC`) Format Audit",
                "",
            ]
        )
        for pat, count in self.enerc_format_counts:
            lines.append(f"- `{pat}`: {count}")
        if self.enerc_anomalies:
            lines.append("- **Format anomalies:**")
            for rn, code, val in self.enerc_anomalies:
                lines.append(f"  - Row {rn} (`{code}`): `{val}`")

        lines.extend(
            [
                "",
                "## 7. Missing `EDIBLE` Portion Coefficient by Food Group",
                "",
                "| Food Group | Missing | Total |",
                "| --- | ---: | ---: |",
            ]
        )
        for grp, miss, grp_total in self.edible_missing_by_group:
            lines.append(f"| {grp} | {miss} | {grp_total} |")

        lines.extend(
            [
                "",
                "## 8. Column-by-Column Audit (`F`–`AK`)",
                "",
                "| Col | Header | Missing (%) | Numeric | Min | Max | Zeros | Neg | `[x]` | `Tr` | `-` | Other Text |",
                "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
            ]
        )
        for col in self.column_audits:
            pct = (100.0 * col.missing_count / total) if total else 0.0
            min_s = f"{col.min_value:.4g}" if col.min_value is not None else "-"
            max_s = f"{col.max_value:.4g}" if col.max_value is not None else "-"
            lines.append(
                f"| `{col.column_letter}` | `{col.header}` | {col.missing_count} ({pct:.1f}%) "
                f"| {col.numeric_count} | {min_s} | {max_s} | {col.zero_count} | {col.negative_count} "
                f"| {col.bracketed_count} | {col.trace_count} | {col.dash_count} | {col.other_text_count} |"
            )

        lines.extend(
            [
                "",
                "## 9. Annex Worksheet Code Overlap",
                "",
                "| Worksheet | Food Rows | Unique Codes | Duplicates | Missing in Main Table |",
                "| --- | ---: | ---: | ---: | ---: |",
            ]
        )
        for ov in self.annex_overlaps:
            lines.append(
                f"| `{ov.sheet_name}` | {ov.food_rows} | {ov.unique_codes} "
                f"| {ov.duplicate_code_count} | {len(ov.missing_in_main)} |"
            )

        return "\n".join(lines) + "\n"


def audit_fct_workbook(path: str | Path) -> FctAuditReport:
    """Perform a read-only structural and data-quality audit of an FCTB `.xlsx` workbook."""
    xlsx_path = Path(path)
    if not xlsx_path.is_file():
        raise FileNotFoundError(f"Excel workbook not found: {xlsx_path}")

    raw_bytes = xlsx_path.read_bytes()
    sha256 = hashlib.sha256(raw_bytes).hexdigest()

    sheet_summaries: list[SheetSummary] = []
    sheet_rows_by_name: dict[str, list[tuple[int, dict[int, object]]]] = {}

    with zipfile.ZipFile(xlsx_path, "r") as zf:
        shared = _load_shared_strings(zf)
        wb = ET.fromstring(zf.read("xl/workbook.xml"))
        rels = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))
        rel_map = {el.attrib["Id"]: el.attrib["Target"] for el in rels}

        for sh in wb.findall(f"{{{NS_MAIN}}}sheets/{{{NS_MAIN}}}sheet"):
            name = sh.attrib["name"]
            state = sh.attrib.get("state", "visible")
            rid = sh.attrib[f"{{{NS_REL}}}id"]
            target = rel_map[rid].lstrip("/")
            if not target.startswith("xl/"):
                target = "xl/" + target
            dimension, merges, rows = _read_sheet_rows(zf, target, shared)
            sheet_summaries.append(
                SheetSummary(
                    name=name,
                    state=state,
                    dimension=dimension,
                    xml_rows=len(rows),
                    merged_ranges=merges,
                )
            )
            sheet_rows_by_name[name] = rows

    if MAIN_SHEET_NAME not in sheet_rows_by_name:
        raise ValueError(f"Required worksheet '{MAIN_SHEET_NAME}' not found in {xlsx_path.name}.")

    main_rows = sheet_rows_by_name[MAIN_SHEET_NAME]
    row_map = {rn: cells for rn, cells in main_rows}
    hdr1 = row_map.get(1, {})
    hdr2 = row_map.get(2, {})
    last_hdr_col = max((idx for idx, val in hdr1.items() if not _is_blank(val)), default=0)

    beyond_header = sum(
        1
        for _, cells in main_rows
        for c_idx, val in cells.items()
        if c_idx > last_hdr_col and not _is_blank(val)
    )

    food_rows: list[tuple[int, str, dict[int, object]]] = []
    food_groups: list[str] = []
    sd_count = 0
    n_count = 0
    blank_count = 0
    other_count = 0
    current_group = "<ungrouped>"
    grp_totals: Counter[str] = Counter()
    grp_edible_missing: Counter[str] = Counter()

    for rn, cells in main_rows:
        if rn <= 2:
            continue
        non_empty = {k: v for k, v in cells.items() if not _is_blank(v)}
        if not non_empty:
            blank_count += 1
            continue
        a_raw = str(cells.get(0) or "")
        a_val = a_raw.strip()
        if FOOD_CODE_RE.match(a_val):
            food_rows.append((rn, a_val, cells))
            grp_totals[current_group] += 1
            if _is_blank(cells.get(5)):
                grp_edible_missing[current_group] += 1
        elif a_val.lower().startswith("sd") or "min-" in a_val.lower() or "min -" in a_val.lower():
            sd_count += 1
        elif a_val.lower() == "n":
            n_count += 1
        elif len(non_empty) == 1 and 0 in non_empty and FOOD_GROUP_RE.match(a_val):
            current_group = a_val
            food_groups.append(a_val)
        else:
            other_count += 1

    raw_codes = [str(c.get(0) or "") for _, _, c in food_rows]
    trimmed_codes = [code.strip() for code in raw_codes]
    code_counts = Counter(trimmed_codes)
    dup_codes = tuple(sorted(k for k, v in code_counts.items() if v > 1))

    eng_names = [str(c.get(1) or "").strip() if not _is_blank(c.get(1)) else "" for _, _, c in food_rows]
    dup_eng = sum(1 for v in Counter(n.lower() for n in eng_names if n).values() if v > 1)

    state_counts: Counter[str] = Counter()
    unspecified_state = 0
    by_base_name: dict[str, list[str]] = {}
    for _, _, cells in food_rows:
        name = str(cells.get(1) or "").strip()
        lower = name.lower()
        found = [kw for kw in STATE_KEYWORDS if re.search(rf"\b{re.escape(kw)}\b", lower)]
        if not found:
            unspecified_state += 1
        else:
            for kw in found:
                state_counts[kw] += 1
        base = re.sub(
            r",?\s*\b(raw|boiled\*?|fried\*?|cooked\*?|steamed\*?|roasted\*?|grilled\*?)\b.*$",
            "",
            name,
            flags=re.IGNORECASE,
        ).strip(" ,*")
        if base:
            by_base_name.setdefault(base.lower(), []).append(lower)

    raw_boiled_pairs = sum(
        1
        for variants in by_base_name.values()
        if len(variants) > 1
        and any("raw" in v for v in variants)
        and any("boiled" in v for v in variants)
    )

    enerc_counts: Counter[str] = Counter()
    enerc_anomalies: list[tuple[int, str, str]] = []
    for rn, code, cells in food_rows:
        val = cells.get(6)
        if _is_blank(val):
            enerc_counts["blank"] += 1
            continue
        text = str(val).strip()
        if ENERC_STANDARD_RE.match(text):
            enerc_counts["(kcal)kJ"] += 1
        elif _try_float(text) is not None:
            enerc_counts["numeric_only"] += 1
        else:
            enerc_counts["anomaly"] += 1
            enerc_anomalies.append((rn, code, text))

    column_audits: list[ColumnAudit] = []
    for c_idx in range(5, last_hdr_col + 1):
        header = str(hdr1.get(c_idx) or "").strip()
        desc = str(hdr2.get(c_idx) or "").strip()
        missing = 0
        numeric = 0
        zeros = 0
        negatives = 0
        text_count = 0
        bracketed = 0
        traces = 0
        dashes = 0
        other_text = 0
        nums: list[float] = []
        for _, _, cells in food_rows:
            val = cells.get(c_idx)
            if _is_blank(val):
                missing += 1
                continue
            num = _try_float(val)
            if num is not None:
                numeric += 1
                nums.append(num)
                if num == 0:
                    zeros += 1
                if num < 0:
                    negatives += 1
            else:
                text_count += 1
                text = str(val).strip()
                if BRACKETED_NUMBER_RE.match(text):
                    bracketed += 1
                elif text.lower() in {"tr", "tr.", "trace"}:
                    traces += 1
                elif text in {"-", "–", "—"}:
                    dashes += 1
                else:
                    other_text += 1
        column_audits.append(
            ColumnAudit(
                column_letter=_idx_to_col(c_idx),
                header=header,
                description=desc,
                missing_count=missing,
                numeric_count=numeric,
                zero_count=zeros,
                negative_count=negatives,
                min_value=min(nums) if nums else None,
                max_value=max(nums) if nums else None,
                text_count=text_count,
                bracketed_count=bracketed,
                trace_count=traces,
                dash_count=dashes,
                other_text_count=other_text,
            )
        )

    main_code_set = set(trimmed_codes)
    annex_overlaps: list[AnnexOverlap] = []
    for sh in sheet_summaries:
        if not sh.name.startswith("Annex"):
            continue
        acodes: list[str] = []
        for rn, cells in sheet_rows_by_name[sh.name]:
            if rn <= 2:
                continue
            a_val = str(cells.get(0) or "").strip()
            if FOOD_CODE_RE.match(a_val):
                acodes.append(a_val)
        acounts = Counter(acodes)
        missing = tuple(sorted(set(acodes) - main_code_set))
        annex_overlaps.append(
            AnnexOverlap(
                sheet_name=sh.name,
                food_rows=len(acodes),
                unique_codes=len(acounts),
                duplicate_code_count=sum(1 for v in acounts.values() if v > 1),
                missing_in_main=missing,
            )
        )

    edible_missing_by_group = tuple(
        (grp, grp_edible_missing[grp], grp_totals[grp])
        for grp in food_groups
        if grp_edible_missing[grp] > 0
    )

    return FctAuditReport(
        filename=xlsx_path.name,
        size_bytes=len(raw_bytes),
        sha256=sha256,
        worksheets=tuple(sheet_summaries),
        food_record_count=len(food_rows),
        food_group_rows=tuple(food_groups),
        sd_row_count=sd_count,
        sample_count_row_count=n_count,
        blank_row_count=blank_count,
        other_row_count=other_count,
        non_empty_cells_beyond_header=beyond_header,
        unique_food_ids=len(code_counts),
        duplicate_food_ids=dup_codes,
        leading_zero_food_id_count=sum(1 for code in trimmed_codes if code.startswith("0")),
        whitespace_food_id_count=sum(1 for code in raw_codes if code != code.strip()),
        missing_english_names=sum(1 for n in eng_names if not n),
        missing_bengali_names=sum(1 for _, _, c in food_rows if _is_blank(c.get(2))),
        missing_scientific_names=sum(1 for _, _, c in food_rows if _is_blank(c.get(3))),
        missing_source_ids=sum(1 for _, _, c in food_rows if _is_blank(c.get(4))),
        asterisk_english_names=sum(1 for n in eng_names if "*" in n),
        duplicate_english_names=dup_eng,
        state_keyword_counts=tuple(state_counts.most_common()),
        unspecified_state_count=unspecified_state,
        raw_boiled_pair_count=raw_boiled_pairs,
        edible_missing_by_group=edible_missing_by_group,
        enerc_format_counts=tuple(sorted(enerc_counts.items())),
        enerc_anomalies=tuple(enerc_anomalies),
        column_audits=tuple(column_audits),
        annex_overlaps=tuple(annex_overlaps),
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Read-only audit for an FCTB .xlsx workbook.")
    parser.add_argument("xlsx_path", type=Path, help="Path to FCDB_7_4_14.xlsx")
    parser.add_argument(
        "--output",
        type=Path,
        default=None,
        help="Optional path to write the Markdown audit report.",
    )
    args = parser.parse_args()
    report = audit_fct_workbook(args.xlsx_path)
    markdown = report.format_markdown()
    if args.output is not None:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(markdown, encoding="utf-8")
    else:
        print(markdown)


if __name__ == "__main__":
    main()
