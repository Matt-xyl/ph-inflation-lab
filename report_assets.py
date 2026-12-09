"""Render two SVG charts and a formula-based Excel cross-check. Python stdlib only."""

import calendar
import csv
import math
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent
PLACES = ("Baguio City", "Pangasinan")
BENCHMARK = Decimal("7.4")  # PSA CAR, revised April 2026 release, p. 6.
CPI_URL = ("https://openstat.psa.gov.ph/PXWeb/pxweb/en/DB/DB__2M__PI__CPI__2018NEW/"
           "0012M4ACP22.px/")
BULLETIN_URL = ("https://rssocar.psa.gov.ph/system/files/"
                "CAR-SSR-2026-026_April-2026_Inflation-Report-Revised.pdf#page=6")
COLORS = ("#116365", "#A54A25")
MAIN = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
OFFICE_REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"


def rows(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f)


def month_num(label):
    d = date.fromisoformat(label + "-01")
    return d.year * 12 + d.month - 1


def month_text(n):
    return f"{calendar.month_abbr[n % 12 + 1]} {n // 12}"


def chart_rows(path):
    data = {}
    for row in rows(path):
        key = (row["location"], month_num(row["month"]), row["series"])
        if key in data:
            raise ValueError(f"Duplicate inflation result: {key}")
        rate = float(row["inflation_pct"]) if row["inflation_pct"].strip() else None
        if rate is not None and not math.isfinite(rate):
            raise ValueError(f"Non-finite inflation result: {key}")
        data[key] = rate
    return data


def ticks(lo, hi):
    """Nice signed axis including zero; 4–8 major intervals for typical ranges."""
    low, high = min(lo, 0), max(hi, 0)
    if low == high:
        return [-1, -0.5, 0, 0.5, 1]
    raw = (high - low) / 6
    unit = 10 ** math.floor(math.log10(raw))
    step = next(v * unit for v in (1, 1.5, 2, 2.5, 5, 10) if v * unit >= raw)
    return [i * step for i in range(math.floor(low / step), math.ceil(high / step) + 1)]


def svg_text(x, y, content, size=16, fill="#263841", extra=""):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" fill="{fill}" {extra}>'
            f'{escape(content)}</text>')


def render_chart(path, months, values, *, section, title, subtitle, names, unit, notes):
    valid = [m for m in months if any(s.get(m) is not None for s in values)]
    if not valid:
        raise ValueError(f"No available months: {title}")
    first, last = valid[0], valid[-1]  # omit leading months that have no prior-year comparison
    months = list(range(first, last + 1))
    levels = [v for s in values for m in months if (v := s.get(m)) is not None]
    axis = ticks(min(levels), max(levels))
    left, right, top, bottom = 73, 956, 157, 413
    px = lambda m: (left + right) / 2 if last == first else left + (m-first)/(last-first)*(right-left)
    py = lambda v: bottom - (v-axis[0])/(axis[-1]-axis[0])*(bottom-top)
    latest = max((m for m in months if all(s.get(m) is not None for s in values)), default=None)
    suffix = "%" if unit == "%" else " pp"
    precision = "+.2f" if unit == "pp" else ".2f"
    caption = "No common month." if latest is None else (
        f"{month_text(latest)}: " + ", ".join(f"{name} {s[latest]:{precision}}{suffix}"
                                              for name, s in zip(names, values)) + ".")
    desc = " ".join((subtitle, caption, *notes))
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="543" '
           'viewBox="0 0 1000 543" role="img" aria-labelledby="title desc">',
           f'<title id="title">{escape(title)}</title><desc id="desc">{escape(desc)}</desc>',
           '<rect width="1000" height="543" rx="10" fill="#FAF9F4"/>',
           '<g font-family="Arial, Helvetica, sans-serif">',
           svg_text(41, 33, "PHILIPPINE INFLATION LAB   /   "+section, 13, "#48605F",
                    'font-weight="bold" letter-spacing="1.4"'),
           svg_text(40, 74, title, 34, "#172E34", 'font-weight="bold"'),
           svg_text(42, 103, subtitle, 17)]
    for i, (name, color) in enumerate(zip(names, COLORS)):
        x = 43 + i*244
        dash = 'stroke-dasharray="7 5"' if i else ""
        out.extend([f'<path d="M{x} 131h31" stroke="{color}" stroke-width="3.5" {dash}/>',
                    svg_text(x+41, 136, name, 16, "#23363D")])
    for val in axis:
        y = py(val)
        line_color = "#748787" if val == 0 else "#D9DEDB"
        out.append(f'<path d="M{left} {y:.2f}H{right}" stroke="{line_color}" '
                   f'stroke-width="{1.5 if val == 0 else 1}"/>')
        out.append(svg_text(left-10, y+4, f"{val:g}", 13, "#4D6161", 'text-anchor="end"'))
    # Calendar spacing is retained even when entire observations are absent.
    if len(months) >= 36:
        # Prefer January ticks and avoid stacking end labels on nearby ticks.
        stride = max(1, math.ceil((last-first) / (12*9)))
        labels = [m for m in months if m % 12 == 0 and (m//12-first//12) % stride == 0]
        label = lambda m: str(m//12)
    else:
        stride = max(1, math.ceil((last-first)/6))
        labels = months[::stride]
        label = month_text
    for m in labels:
        x = px(m)
        out.append(f'<path d="M{x:.2f} {bottom}v5" stroke="#849490"/>')
        out.append(svg_text(x, bottom+23, label(m), 13, "#4D6161", 'text-anchor="middle"'))
    for i, s in enumerate(values):
        run = []
        for m in months + [last+1]:
            v = s.get(m) if m <= last else None
            if v is not None:
                run.append((m, v))
            elif run:
                if len(run) == 1:
                    a, b = run[0]
                    out.append(f'<circle cx="{px(a):.2f}" cy="{py(b):.2f}" r="3.1" fill="{COLORS[i]}"/>')
                else:
                    pts = " ".join(f"{px(a):.2f},{py(b):.2f}" for a, b in run)
                    dash = 'stroke-dasharray="7 5"' if i else ""
                    out.append(f'<polyline points="{pts}" stroke="{COLORS[i]}" stroke-width="3" '
                               f'fill="none" stroke-linejoin="round" stroke-linecap="round" {dash}/>')
                run = []
    out.extend([f'<path d="M41 457H957" stroke="#CCD5D0"/>',
                svg_text(42, 481, caption, 16, "#213C3E", 'font-weight="bold"'),
                svg_text(42, 506, notes[0], 14, "#485B5E"),
                svg_text(42, 527, notes[1], 13, "#485B5E"),
                '</g></svg>'])
    path.write_bytes(("\n".join(out)+"\n").encode("utf-8"))


def charts(source, dest):
    data = chart_rows(source)
    months = sorted({m for _, m, _ in data})
    headline = [{m: data.get((place,m,"all_items")) for m in months} for place in PLACES]
    gaps = []
    for case in ("baseline", "food_heavy"):
        s = {}
        for m in months:
            a, b = [data.get((p,m,case)) for p in PLACES]
            s[m] = None if a is None or b is None else a-b
        gaps.append(s)
    render_chart(dest/"headline.svg", months, headline, section="01   PRICE CHANGE", names=PLACES,
                 title="All-items inflation in Baguio and Pangasinan",
                 subtitle="Percent change from the same month one year earlier, using each place’s official all-items CPI.",
                 unit="%", notes=("A higher line means faster price growth, not a higher cost of living.",
                                  "Source: Philippine Statistics Authority, OpenSTAT. Lines break where observations are missing."))
    render_chart(dest/"basket-gap.svg", months, gaps, section="02   WEIGHT SENSITIVITY",
                 title="How food spending changes the inflation gap",
                 subtitle="Baguio City minus Pangasinan, in percentage points. Above zero means faster inflation in Baguio.",
                 names=("Baseline basket", "Food-heavy basket"), unit="pp",
                 notes=("Weights (food / transport / housing): baseline 40 / 25 / 35%; food-heavy 50 / 25 / 25%.",
                        "Illustrative baskets from PSA OpenSTAT group CPIs, not official inflation. Missing comparisons are not connected."))


# Minimal OOXML package for one sheet: keeping this small cross-check dependency-free
# makes the whole repository runnable offline. Formulas are live, with cached values
# for viewers that do not recalculate. ZIP member timestamps are fixed for reproducibility.
def workbook(source, path):
    periods = ("2025-04", "2026-04")
    cpis = {}
    for r in rows(source):
        if r["location"] != PLACES[0] or r["category"] != "all_items" or r["month"] not in periods:
            continue
        if r["month"] in cpis:
            raise ValueError("Duplicate Baguio benchmark CPI: "+r["month"])
        val = Decimal(r["cpi"])
        if not val.is_finite() or val <= 0:
            raise ValueError("Invalid benchmark CPI: "+r["month"])
        cpis[r["month"]] = val
    if set(cpis) != set(periods):
        raise ValueError("Cross-check needs Baguio all-items CPI for Apr 2025 and Apr 2026")
    prior, current = (cpis[m] for m in periods)
    rate = current / prior - 1
    published = BENCHMARK / 100
    rounded = rate.quantize(Decimal(".001"), rounding=ROUND_HALF_UP)
    status = "Match" if rounded == published else "Does not match"
    # Excel stores percentage cells as fractions: 0.074 displays as 7.4%.
    def txt(addr, val, sty=0):
        return f'<c r="{addr}" s="{sty}" t="inlineStr"><is><t>{escape(val)}</t></is></c>'
    def num(addr, val, sty):
        return f'<c r="{addr}" s="{sty}"><v>{val}</v></c>'
    def fx(addr, formula, cache, sty, text=False):
        typ = ' t="str"' if text else ''
        return f'<c r="{addr}" s="{sty}"{typ}><f>{escape(formula)}</f><v>{cache}</v></c>'
    def row(i, *cells, h=16):
        return f'<row r="{i}" ht="{h}" customHeight="1">{"".join(cells)}</row>'
    sheet_data = [
        row(2,txt("B2","Baguio City inflation check",1),txt("C2","",1),h=22),
        row(3,txt("B3","April check",7)),
        row(5,txt("B5","April 2026 versus April 2025",2),txt("C5","Result",2)),
        row(6,txt("B6","Year-over-year inflation"),fx("C6",'IF(OR(C13="",C14="",C13<=0,C14<=0),"n.a.",C14/C13-1)',rate,4)),
        row(7,txt("B7","Inflation rounded to one decimal place"),fx("C7",'IF(C6="n.a.","n.a.",ROUND(C6,3))',rounded,5)),
        row(8,txt("B8","Reconciliation"),fx("C8",'IF(OR(C7="n.a.",C15=""),"Missing input",IF(C7=C15,"Match","Does not match"))',status,9,True)),
        row(11,txt("B11","Published observations",2),txt("C11","Value",2)),
        row(12,txt("B12","All-items CPI (2018 = 100)",7)),
        row(13,txt("B13","April 2025 CPI"),num("C13",prior,3)),
        row(14,txt("B14","April 2026 CPI"),num("C14",current,3)),
        row(15,txt("B15","April 2026 inflation in PSA bulletin"),num("C15",published,6)),
        row(17,txt("B17","Sources",2),txt("C17","",2)),
        row(18,txt("B18","PSA OpenSTAT: monthly all-items CPI",8)),
        row(19,txt("B19","PSA CAR: revised April 2026 bulletin, p. 6",8)),
    ]
    cols = '<cols><col min="1" max="1" width="2.83" customWidth="1"/><col min="2" max="2" width="45" customWidth="1"/><col min="3" max="3" width="22" customWidth="1"/></cols>'
    sheet = (f'<worksheet xmlns="{MAIN}" xmlns:r="{OFFICE_REL}"><sheetPr><pageSetUpPr fitToPage="1"/></sheetPr>'
             '<dimension ref="B2:C19"/><sheetViews><sheetView showGridLines="0" workbookViewId="0"/></sheetViews>'
             '<sheetFormatPr defaultRowHeight="15"/>'+cols+"<sheetData>"+"".join(sheet_data)+"</sheetData>"
             '<hyperlinks><hyperlink ref="B18" r:id="rId1"/><hyperlink ref="B19" r:id="rId2"/></hyperlinks>'
             '<pageMargins left="0.25" right="0.25" top="0.25" bottom="0.25" header="0" footer="0"/>'
             '<pageSetup orientation="landscape" fitToWidth="1" fitToHeight="0"/></worksheet>')
    def font(size=10, color="243844", mark=""):
        return f'<font>{mark}<sz val="{size}"/><color rgb="FF{color}"/><name val="Helvetica Neue"/></font>'
    fonts = [font(),font(14,"233B50","<b/>"),font(10,"233B50","<b/>"),
             font(10,"52626A","<i/>"),font(10,"195A78","<u/>")]
    def style(font_id=0, fill=0, border=0, fmt=0, align="left"):
        return (f'<xf numFmtId="{fmt}" fontId="{font_id}" fillId="{fill}" borderId="{border}" '
                f'xfId="0" applyNumberFormat="1" applyAlignment="1" applyFont="1" applyFill="1" '
                f'applyBorder="1"><alignment vertical="center" horizontal="{align}"/></xf>')
    styles = [style(), style(1,border=1), style(2,2), style(fill=3,fmt=164,align="right"),
              style(fmt=165,align="right"), style(fmt=166,align="right"),
              style(fill=3,fmt=166,align="right"), style(3), style(4), style(2,align="right")]
    styles_xml = (f'<styleSheet xmlns="{MAIN}"><numFmts count="3">'
                  '<numFmt numFmtId="164" formatCode="0.0"/><numFmt numFmtId="165" formatCode="0.0000%"/>'
                  '<numFmt numFmtId="166" formatCode="0.0%"/></numFmts>'
                  f'<fonts count="{len(fonts)}">{"".join(fonts)}</fonts><fills count="4">'
                  '<fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>'
                  '<fill><patternFill patternType="solid"><fgColor rgb="FFEAF0F0"/></patternFill></fill>'
                  '<fill><patternFill patternType="solid"><fgColor rgb="FFFFF3D6"/></patternFill></fill></fills>'
                  '<borders count="2"><border/><border><bottom style="thin"><color rgb="FFBDD0D3"/></bottom></border></borders>'
                  '<cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs>'
                  f'<cellXfs count="{len(styles)}">{"".join(styles)}</cellXfs>'
                  '<cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles></styleSheet>')
    def rels(spec):
        return f'<Relationships xmlns="{PKG_REL}">' + "".join(
            f'<Relationship Id="rId{i}" Type="{OFFICE_REL}/{kind}" Target={quoteattr(target)}'
            + (' TargetMode="External"' if kind == "hyperlink" else '') + '/>'
            for i,(kind,target) in enumerate(spec,1)) + '</Relationships>'
    content_types = ('<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
                     '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
                     '<Default Extension="xml" ContentType="application/xml"/>')
    for part, typ in (("workbook","sheet.main"),("worksheets/sheet1","worksheet"),("styles","styles")):
        content_types += (f'<Override PartName="/xl/{part}.xml" '
                          f'ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.{typ}+xml"/>')
    contents = {
        "[Content_Types].xml": content_types+'</Types>',
        "_rels/.rels": rels([("officeDocument","xl/workbook.xml")]),
        "xl/workbook.xml": (f'<workbook xmlns="{MAIN}" xmlns:r="{OFFICE_REL}"><bookViews><workbookView/>'
                            '</bookViews><sheets><sheet name="April check" sheetId="1" r:id="rId1"/></sheets>'
                            '<calcPr calcId="191029" calcMode="auto" fullCalcOnLoad="1"/></workbook>'),
        "xl/_rels/workbook.xml.rels": rels([("worksheet","worksheets/sheet1.xml"),("styles","styles.xml")]),
        "xl/worksheets/sheet1.xml":sheet,
        "xl/worksheets/_rels/sheet1.xml.rels": rels([("hyperlink",CPI_URL),("hyperlink",BULLETIN_URL)]),
        "xl/styles.xml": styles_xml,
    }
    with ZipFile(path,"w") as z:
        for name, xml in contents.items():
            info = ZipInfo(name,(2000,1,1,0,0,0))
            info.compress_type = ZIP_DEFLATED
            z.writestr(info, ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'+xml).encode("utf-8"))
    return status


def main(root=ROOT):
    dest = root/"outputs"
    dest.mkdir(parents=True,exist_ok=True)
    charts(dest/"inflation.csv",dest)
    status = workbook(root/"data"/"cpi.csv",dest/"baguio-yoy-check.xlsx")
    print(f"Created headline.svg, basket-gap.svg, baguio-yoy-check.xlsx. Baguio April 2026: {status}.")
    if status != "Match":
        raise SystemExit("CPI-derived result does not reproduce the 7.4% bulletin at published precision.")


if __name__ == "__main__":
    main()
