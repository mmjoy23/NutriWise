"""Pytest tests for the read-only FCTB Excel audit utility.

Constructs tiny synthetic .xlsx workbooks in tmp_path using only Python stdlib
zipfile/XML so no real dataset files or extra Excel packages are required.
"""

from __future__ import annotations

import zipfile
from pathlib import Path
from xml.sax.saxutils import escape

import pytest

from nutriwise.data.audit_fct import audit_fct_workbook

NS_MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NS_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NS_PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"


def _col_letter(idx: int) -> str:
    col = ""
    n = idx + 1
    while n > 0:
        n, rem = divmod(n - 1, 26)
        col = chr(ord("A") + rem) + col
    return col


def _build_sheet_xml(rows: list[tuple[int, dict[int, str]]]) -> str:
    row_xml: list[str] = []
    for r_num, cells in rows:
        cell_xml: list[str] = []
        for c_idx, text in sorted(cells.items()):
            ref = f"{_col_letter(c_idx)}{r_num}"
            esc = escape(text)
            cell_xml.append(f'<c r="{ref}" t="inlineStr"><is><t>{esc}</t></is></c>')
        row_xml.append(f'<row r="{r_num}">{"".join(cell_xml)}</row>')
    return (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<worksheet xmlns="{NS_MAIN}">'
        f'<dimension ref="A1:I10"/>'
        f'<sheetData>{"".join(row_xml)}</sheetData>'
        f'</worksheet>'
    )


def _write_synthetic_workbook(path: Path) -> Path:
    main_rows = [
        (1, {0: "Code", 1: "Foodname in English", 2: "Foodname in Bengali", 3: "Scientific name", 4: "Source/BiblioID", 5: "EDIBLE", 6: "ENERC (kcal) kJ", 7: "WATER (g)", 8: "ASCL (mg)"}),
        (2, {5: "Edible portion coefficient", 6: "Energy", 7: "Water", 8: "L-ascorbic acid"}),
        (3, {0: "01 Synthetic group"}),
        (4, {0: "01_0001", 1: "Test grain, raw", 2: "Test BN 1", 3: "Genus sp.", 4: "SRC1", 5: "1", 6: "(300)1255", 7: "12.5", 8: "Tr"}),
        (5, {0: "SD or min- max", 7: "11-13"}),
        (6, {0: "n", 7: "2"}),
        (7, {0: "01_0002", 1: "Test grain, boiled*", 2: "Test BN 2", 3: "", 4: "SRC2", 5: "", 6: "150(630)", 7: "[70.0]", 8: ""}),
        (8, {}),
        (9, {0: "15_0001", 1: "Test misc item", 2: "Test BN 3", 3: "Genus sp.", 4: "SRC3", 5: "0.8", 6: "(100)420", 7: "0", 8: "5.2"}),
    ]
    annex_rows = [
        (1, {0: "Code", 1: "Food name in English"}),
        (2, {1: "Desc"}),
        (3, {0: "01 Synthetic group"}),
        (4, {0: "01_0001", 1: "Test grain, raw"}),
        (5, {0: "99_9999", 1: "Orphan annex item"}),
    ]
    wb_xml = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<workbook xmlns="{NS_MAIN}" xmlns:r="{NS_REL}">'
        f'<sheets>'
        f'<sheet name="UserDB_Main_table" sheetId="1" r:id="rId1"/>'
        f'<sheet name="Annex_Test" sheetId="2" r:id="rId2"/>'
        f'</sheets>'
        f'</workbook>'
    )
    rels_xml = (
        f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f'<Relationships xmlns="{NS_PKG_REL}">'
        f'<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
        f'<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet2.xml"/>'
        f'</Relationships>'
    )
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("xl/workbook.xml", wb_xml)
        zf.writestr("xl/_rels/workbook.xml.rels", rels_xml)
        zf.writestr("xl/worksheets/sheet1.xml", _build_sheet_xml(main_rows))
        zf.writestr("xl/worksheets/sheet2.xml", _build_sheet_xml(annex_rows))
    return path


def test_audit_classifies_rows_markers_and_anomalies(tmp_path: Path) -> None:
    """Audit detects interleaved rows, leading-zero IDs, markers, ENERC anomaly, and annex orphan."""
    xlsx = _write_synthetic_workbook(tmp_path / "synthetic_fct.xlsx")
    report = audit_fct_workbook(xlsx)

    assert report.filename == "synthetic_fct.xlsx"
    assert len(report.sha256) == 64
    assert report.food_record_count == 3
    assert report.food_group_rows == ("01 Synthetic group",)
    assert report.sd_row_count == 1
    assert report.sample_count_row_count == 1
    assert report.blank_row_count == 1
    assert report.other_row_count == 0
    assert report.non_empty_cells_beyond_header == 0

    assert report.unique_food_ids == 3
    assert report.duplicate_food_ids == ()
    assert report.leading_zero_food_id_count == 2
    assert report.missing_scientific_names == 1
    assert report.asterisk_english_names == 1
    assert report.unspecified_state_count == 1
    assert report.raw_boiled_pair_count == 1

    assert dict(report.enerc_format_counts) == {"(kcal)kJ": 2, "anomaly": 1}
    assert report.enerc_anomalies == ((7, "01_0002", "150(630)"),)

    by_col = {col.column_letter: col for col in report.column_audits}
    # Missing EDIBLE preserved as missing (not imputed)
    assert by_col["F"].missing_count == 1
    assert by_col["F"].numeric_count == 2
    # Bracketed value counted separately from numeric values
    assert by_col["H"].bracketed_count == 1
    assert by_col["H"].numeric_count == 2
    assert by_col["H"].zero_count == 1
    # Trace value counted separately and never converted to zero
    assert by_col["I"].trace_count == 1
    assert by_col["I"].missing_count == 1
    assert by_col["I"].numeric_count == 1
    assert by_col["I"].zero_count == 0

    assert len(report.annex_overlaps) == 1
    assert report.annex_overlaps[0].missing_in_main == ("99_9999",)

    md = report.format_markdown()
    assert "# Audit Report: `synthetic_fct.xlsx`" in md
    assert report.sha256 in md
    assert "150(630)" in md


def test_audit_missing_file_raises(tmp_path: Path) -> None:
    """Missing Excel path raises FileNotFoundError."""
    with pytest.raises(FileNotFoundError, match="Excel workbook not found"):
        audit_fct_workbook(tmp_path / "does_not_exist.xlsx")
