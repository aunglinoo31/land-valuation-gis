"""Build the Excel workbook used to collect the listings by hand.

    python tools/make_collection_workbook.py
    -> templates/listings_collection_<ilce>.xlsx

The collector fills the 'Listings' sheet and returns the file; save it as
data/private/listings_raw.xlsx and run `python -m src.pipeline all`.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.formatting.rule import CellIsRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from src.config import CFG

SA = CFG["study_area"]
P = CFG["project"]
N = 1000                          # input rows
LAST = N + 1
F = "Arial"
HDR = PatternFill("solid", fgColor="1F4E78")
INP = PatternFill("solid", fgColor="FFF2CC")      # yellow = fill in
AUTO = PatternFill("solid", fgColor="E7E6E6")     # grey = automatic
THIN = Border(*(Side(style="thin", color="BFBFBF"),) * 4)

IMAR = ["Konut", "Ticari", "Ticari + Konut", "Villa", "Sanayi", "Depo & Antrepo", "Tarla", "Bağ & Bahçe",
        "Zeytinlik", "Turizm", "Muhtelif", "Belirtilmemiş"]
TAPU = ["Müstakil Parsel", "Hisseli Tapu", "Tahsis", "Zilliyet", "Kat İrtifakı", "Kat Mülkiyeti", "Belirtilmemiş"]
KIMDEN = ["Sahibinden", "Emlak Ofisinden", "İnşaat Firmasından", "Bankadan"]

# (header, width, help text, fill)
COLS = [
    ("ilan_no", 14, "İlan No from the ad (required, unique)", INP),
    ("ilan_tarihi", 13, "İlan Tarihi, e.g. 15.11.2026 (required)", INP),
    ("url", 40, "Full link of the ad from the address bar (required)", INP),
    ("koordinat", 25, "Parcel centre 'lat, lon'. Google Maps: right-click the parcel, click the coordinates "
                      "(copied), paste here, e.g. 40.765432, 30.358765 (required)", INP),
    ("mahalle", 18, "Mahalle from the location line", INP),
    ("imar_durumu", 17, "İmar Durumu — pick from the list (required)", INP),
    ("area_m2", 11, "m² of the parcel, digits only (required)", INP),
    ("fiyat_tl", 14, "Total asking price in TL, digits only (required)", INP),
    ("emsal", 13, "Kaks (Emsal), e.g. 1,20 — or Belirtilmemiş", INP),
    ("gabari", 13, "Gabari in m, e.g. 9,50 — or Belirtilmemiş", INP),
    ("tapu_durumu", 17, "Tapu Durumu — pick from the list", INP),
    ("kimden", 17, "Seller TYPE only — never a name or phone", INP),
    ("collected_on", 13, "Date you recorded the ad", INP),
    ("notes", 22, "e.g. 'approximate location'", INP),
    ("unit_tl_m2", 12, "Automatic: fiyat_tl / area_m2", AUTO),
    ("check", 22, "Automatic: OK or the problem to fix", AUTO),
]
L = {h: get_column_letter(i + 1) for i, (h, *_rest) in enumerate(COLS)}


def style_header(ws, row, ncol):
    for c in range(1, ncol + 1):
        cell = ws.cell(row, c)
        cell.font = Font(name=F, bold=True, color="FFFFFF")
        cell.fill = HDR
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def build(out: Path):
    wb = Workbook()

    # ------------------------------------------------------------------ Lists (dropdown sources)
    ls = wb.active
    ls.title = "Lists"
    for j, (name, vals) in enumerate((("imar_durumu", IMAR), ("tapu_durumu", TAPU), ("kimden", KIMDEN)), 1):
        ls.cell(1, j, name)
        for i, v in enumerate(vals, 2):
            ls.cell(i, j, v).font = Font(name=F)
        ls.column_dimensions[get_column_letter(j)].width = 20
    style_header(ls, 1, 3)

    # ------------------------------------------------------------------ Listings
    ws = wb.create_sheet("Listings", 0)
    for j, (h, w, tip, fill) in enumerate(COLS, 1):
        c = ws.cell(1, j, h)
        c.comment = Comment(tip, "template")
        ws.column_dimensions[get_column_letter(j)].width = w
    style_header(ws, 1, len(COLS))
    ws.row_dimensions[1].height = 30
    ws.freeze_panes = "B2"
    ws.auto_filter.ref = f"A1:{L['check']}{LAST}"

    for r in range(2, LAST + 1):
        for j, (h, _w, _t, fill) in enumerate(COLS, 1):
            c = ws.cell(r, j)
            c.font = Font(name=F)
            c.fill = fill
            c.border = THIN
        ws[f"{L['ilan_no']}{r}"].number_format = "@"
        ws[f"{L['koordinat']}{r}"].number_format = "@"          # keep '40.765432, 30.358765' as text
        for k in ("ilan_tarihi", "collected_on"):
            ws[f"{L[k]}{r}"].number_format = "dd.mm.yyyy"
        ws[f"{L['area_m2']}{r}"].number_format = "#,##0"
        ws[f"{L['fiyat_tl']}{r}"].number_format = "#,##0"
        ws[f"{L['unit_tl_m2']}{r}"].number_format = "#,##0"
        a, g, h_ = (f"{L[k]}{r}" for k in ("ilan_no", "area_m2", "fiyat_tl"))
        ws[f"{L['unit_tl_m2']}{r}"] = f'=IF(AND(ISNUMBER({g}),ISNUMBER({h_}),{g}>0),{h_}/{g},"")'
        u, k_, im, dt = (f"{L[k]}{r}" for k in ("url", "koordinat", "imar_durumu", "ilan_tarihi"))
        ws[f"{L['check']}{r}"] = (
            f'=IF(COUNTA({L["ilan_no"]}{r}:{L["notes"]}{r})=0,"",'
            f'IF({a}="","missing İlan No",'
            f'IF(COUNTIF(${L["ilan_no"]}$2:${L["ilan_no"]}${LAST},{a})>1,"duplicate İlan No",'
            f'IF(LEFT({u},4)<>"http","missing URL",'
            f'IF(NOT(ISNUMBER({dt})),"date?",'
            f'IF(LEN(TRIM({k_}))<11,"coordinates?",'
            f'IF({im}="","missing imar",'
            f'IF(NOT(ISNUMBER({g})),"m² must be a number",'
            f'IF(NOT(ISNUMBER({h_})),"price must be a number","OK")))))))))')

    def dv_list(col, src):
        dv = DataValidation(type="list", formula1=src, allow_blank=True, showErrorMessage=True,
                            errorTitle="Choose from the list", error="Pick a value from the dropdown.")
        dv.add(f"{L[col]}2:{L[col]}{LAST}")
        ws.add_data_validation(dv)

    dv_list("imar_durumu", f"=Lists!$A$2:$A${len(IMAR) + 1}")
    dv_list("tapu_durumu", f"=Lists!$B$2:$B${len(TAPU) + 1}")
    dv_list("kimden", f"=Lists!$C$2:$C${len(KIMDEN) + 1}")
    for col, msg in (("area_m2", "m² must be a whole number above 0"), ("fiyat_tl", "Price must be a whole number above 0")):
        dv = DataValidation(type="whole", operator="greaterThan", formula1="0", allow_blank=True,
                            showErrorMessage=True, errorTitle="Number needed", error=msg)
        dv.add(f"{L[col]}2:{L[col]}{LAST}")
        ws.add_data_validation(dv)
    for col in ("ilan_tarihi", "collected_on"):
        dv = DataValidation(type="date", operator="between", formula1="DATE(2024,1,1)", formula2="DATE(2027,12,31)",
                            allow_blank=True, showErrorMessage=True, errorTitle="Date needed",
                            error="Type a date such as 15.11.2026")
        dv.add(f"{L[col]}2:{L[col]}{LAST}")
        ws.add_data_validation(dv)
    ck = f"{L['check']}2:{L['check']}{LAST}"
    ws.conditional_formatting.add(ck, CellIsRule(operator="equal", formula=['"OK"'],
                                                 fill=PatternFill("solid", fgColor="C6EFCE"),
                                                 font=Font(name=F, color="006100")))
    ws.conditional_formatting.add(ck, FormulaRule(formula=[f'AND({L["check"]}2<>"",{L["check"]}2<>"OK")'],
                                                  fill=PatternFill("solid", fgColor="FFC7CE"),
                                                  font=Font(name=F, color="9C0006")))

    # ------------------------------------------------------------------ Progress
    pg = wb.create_sheet("Progress", 1)
    pg.column_dimensions["A"].width = 34
    pg.column_dimensions["B"].width = 16
    pg.column_dimensions["C"].width = 30
    pg["A1"] = f"Collection progress — {SA['name']}, {SA['province']}"
    pg["A1"].font = Font(name=F, bold=True, size=14)
    rngA = f"Listings!${L['ilan_no']}$2:${L['ilan_no']}${LAST}"
    rngC = f"Listings!${L['check']}$2:${L['check']}${LAST}"
    rows = [
        ("Target (listings)", 320, "Group target; ≥300 needed after cleaning"),
        ("Listings entered", f"=COUNTA({rngA})", ""),
        ("Rows with check = OK", f'=COUNTIF({rngC},"OK")', ""),
        ("Rows with a problem", f'=COUNTIF({rngC},"<>OK")-COUNTBLANK({rngC})', "fix them (red in 'check')"),
        ("Progress", "=IF(B3=0,0,B5/B3)", "OK rows / target"),
        ("Still to collect", "=MAX(0,B3-B5)", ""),
        ("First listing recorded", f"=IF(COUNT(Listings!${L['collected_on']}$2:${L['collected_on']}${LAST})=0,\"\","
                                   f"MIN(Listings!${L['collected_on']}$2:${L['collected_on']}${LAST}))", "collection start"),
        ("Last listing recorded", f"=IF(COUNT(Listings!${L['collected_on']}$2:${L['collected_on']}${LAST})=0,\"\","
                                  f"MAX(Listings!${L['collected_on']}$2:${L['collected_on']}${LAST}))", "collection end"),
        ("Median unit price (TL/m²)", f"=IF(COUNT(Listings!${L['unit_tl_m2']}$2:${L['unit_tl_m2']}${LAST})=0,\"\","
                                      f"MEDIAN(Listings!${L['unit_tl_m2']}$2:${L['unit_tl_m2']}${LAST}))", ""),
    ]
    pg["A2"], pg["B2"], pg["C2"] = "Measure", "Value", "Note"
    style_header(pg, 2, 3)
    for i, (a, b, c) in enumerate(rows, 3):
        pg.cell(i, 1, a).font = Font(name=F)
        cell = pg.cell(i, 2, b)
        cell.font = Font(name=F, color="0000FF" if i == 3 else "000000")
        pg.cell(i, 3, c).font = Font(name=F, italic=True, color="808080")
    pg["B3"].fill = INP
    pg["C3"] = "Target set by the group — edit if needed"
    pg["B7"].number_format = "0%"
    pg["B9"].number_format = pg["B10"].number_format = "dd.mm.yyyy"
    pg["B11"].number_format = "#,##0"

    r0 = 14
    pg.cell(r0 - 1, 1, "Listings by İmar Durumu").font = Font(name=F, bold=True)
    pg.cell(r0, 1, "imar_durumu"); pg.cell(r0, 2, "count")
    style_header(pg, r0, 2)
    for i, v in enumerate(IMAR, r0 + 1):
        pg.cell(i, 1, v).font = Font(name=F)
        pg.cell(i, 2, f"=COUNTIF(Listings!${L['imar_durumu']}$2:${L['imar_durumu']}${LAST},A{i})").font = Font(name=F)
    r1 = r0 + len(IMAR) + 3
    pg.cell(r1 - 1, 1, "Listings by Tapu Durumu").font = Font(name=F, bold=True)
    pg.cell(r1, 1, "tapu_durumu"); pg.cell(r1, 2, "count")
    style_header(pg, r1, 2)
    for i, v in enumerate(TAPU, r1 + 1):
        pg.cell(i, 1, v).font = Font(name=F)
        pg.cell(i, 2, f"=COUNTIF(Listings!${L['tapu_durumu']}$2:${L['tapu_durumu']}${LAST},A{i})").font = Font(name=F)

    # ------------------------------------------------------------------ Instructions
    ins = wb.create_sheet("Instructions", 0)
    ins.column_dimensions["A"].width = 24
    for c in "BCDEFGHIJKLMN":
        ins.column_dimensions[c].width = 16
    lines = [
        (P["title"], Font(name=F, bold=True, size=14)),
        (f"{P['course']} — Supervisor: {P['supervisor']}", Font(name=F, italic=True)),
        (f"Listing collection workbook — study area: {SA['name']} İlçe, {SA['province']}", Font(name=F, bold=True)),
        ("", None),
        ("HOW TO USE", Font(name=F, bold=True, color="1F4E78")),
        ("1. On the listing site filter Emlak → Arsa → Satılık → Sakarya → Serdivan. Open each ad yourself.", None),
        ("2. Type one ad per row in the 'Listings' sheet. Yellow cells = you fill in. Grey cells = automatic.", None),
        ("3. Coordinates: find the parcel in Google Maps, right-click its centre, click the numbers at the top "
         "of the menu (they are copied), paste into 'koordinat'.", None),
        ("4. The 'check' column turns green (OK) or red with the problem. Fix every red row.", None),
        ("5. Watch the 'Progress' sheet: target 320 OK rows.", None),
        ("6. Hover a column header in 'Listings' to see what to type.", None),
        ("", None),
        ("RULES (graded)", Font(name=F, bold=True, color="C00000")),
        ("• Collect manually from publicly visible ads. No scraping tools, bots, macros or browsing agents.", None),
        ("• Never record seller names or phone numbers — not even in 'notes'.", None),
        ("• Keep the URL of every listing. One row per ad; skip duplicates of the same parcel.", None),
        ("• Skip ads outside Serdivan, rentals, kat karşılığı, and ads you cannot locate.", None),
        ("• This file is PRIVATE (it has URLs and İlan No). Share it only privately; never upload it to GitHub.", None),
        ("", None),
        ("EXAMPLE ROW (format only — do not copy into 'Listings')", Font(name=F, bold=True, color="1F4E78")),
    ]
    for i, (t, font) in enumerate(lines, 1):
        c = ins.cell(i, 1, t)
        c.font = font or Font(name=F)
    er = len(lines) + 1
    ex = ["1234567890", "15.11.2026", "https://www.sahibinden.com/ilan/...-1234567890/detay", "40.765432, 30.358765",
          "Kemalpaşa Mah.", "Konut", 500, 2500000, "1,20", "9,50", "Müstakil Parsel", "Emlak Ofisinden",
          "02.12.2026", ""]
    for j, (h, *_r) in enumerate(COLS[:14], 1):
        ins.cell(er, j, h)
        c = ins.cell(er + 1, j, ex[j - 1])
        c.font = Font(name=F, color="0000FF")
        c.border = THIN
    style_header(ins, er, 14)
    ins.cell(er + 3, 1, "Legend:").font = Font(name=F, bold=True)
    ins.cell(er + 4, 1, "fill in").fill = INP
    ins.cell(er + 5, 1, "automatic").fill = AUTO
    for r in (er + 4, er + 5):
        ins.cell(r, 1).font = Font(name=F)
    ins.cell(er + 7, 1, "When finished: return this file privately. It is saved as data/private/listings_raw.xlsx "
                        "and read directly by the project pipeline.").font = Font(name=F, italic=True)

    wb.active = wb.sheetnames.index("Listings")
    out.parent.mkdir(parents=True, exist_ok=True)
    wb.save(out)
    return out


if __name__ == "__main__":
    name = SA["name"].replace(" ", "_")
    print(build(ROOT / "templates" / f"listings_collection_{name}.xlsx"))
