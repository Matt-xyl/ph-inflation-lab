"""Compare the two study areas to their published regional aggregates, without substitution."""
import argparse
import csv
import hashlib
import io
import json
import urllib.request
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path
from basket_case import read_levels

ROOT = Path(__file__).resolve().parent
API = "https://openstat.psa.gov.ph/PXWeb/api/v1/en/DB/2M/PI/CPI/2018NEW/0012M4ACP22.px"
REGIONS = {"..Cordillera Administrative Region (CAR)": "CAR", "..Region I (Ilocos Region)": "Ilocos"}
LOCAL = {"CAR": "Baguio City", "Ilocos": "Pangasinan"}
MONTHS = dict(zip("Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split(),range(1,13)))
MONTH_RANGE = [f"{y}-{m:02}" for y in range(2018,2027) for m in range(1,13) if (y,m)<=(2026,11)]
DATA = ROOT / "data" / "regional-cpi.csv"
META = ROOT / "data" / "regional-vintage.json"

def api(body=None):
    req = urllib.request.Request(API, data=None if body is None else json.dumps(body).encode(),
                                headers={"Content-Type":"application/json","User-Agent":"ph-inflation-lab/1"})
    with urllib.request.urlopen(req, timeout=45) as r:
        return json.loads(r.read())

def refresh():
    meta = api()
    if "All Income Households by Commodity Group (2018=100)" not in meta["title"]:
        raise ValueError("unexpected CPI base or table")
    lookup = {v["code"]: dict(zip(v["valueTexts"], v["values"], strict=True)) for v in meta["variables"]}
    choose = {"Geolocation": REGIONS, "Commodity Description": {"0 - ALL ITEMS":"headline"},
              "Year":{str(y):y for y in range(2018,2027)}, "Period": MONTHS}
    keys={k:{lookup[k][label]:dest for label,dest in opts.items()} for k,opts in choose.items()}
    raw=api({"query":[{"code":k,"selection":{"filter":"item","values":list(ids)}} for k,ids in keys.items()],
             "response":{"format":"json"}})
    order=[c["code"] for c in raw["columns"] if c["type"]!="c"]
    if set(order)!=set(keys) or len(order)!=len(keys): raise ValueError("unexpected dimensions")
    out={}
    for row in raw["data"]:
        dims={k:keys[k][i] for k,i in zip(order,row["key"],strict=True)}
        month=f'{dims["Year"]}-{dims["Period"]:02}'
        if month not in MONTH_RANGE: continue
        k=dims["Geolocation"],month
        if k in out: raise ValueError(f"duplicate {k}")
        val,=row["values"]
        if val in ("", ".", "..", "...", "-"): out[k]=""; continue
        num=Decimal(val)
        if not num.is_finite() or num<=0: raise ValueError(f"invalid CPI: {k}")
        out[k]=format(num.normalize(),"f")
    buf=io.StringIO(newline="")
    w=csv.writer(buf,lineterminator="\n")
    w.writerow(["region","month","cpi","status"])
    for r in sorted(LOCAL):
        for m in MONTH_RANGE:
            v=out.get((r,m),"")
            w.writerow([r,m,v,("observed" if v else "missing") if (r,m) in out else "unreturned"])
    data=buf.getvalue().encode()
    frozen={"table":"0012M4ACP22","source":API,"title":meta["title"],"selection_by_label":choose,
            "selected_source_codes":keys,"geography":"Published CAR and Region I aggregates; no reconstructed boundaries.",
            "sha256":hashlib.sha256(data).hexdigest()}
    DATA.write_bytes(data)
    META.write_bytes((json.dumps(frozen,indent=2,sort_keys=True)+"\n").encode())

def read_panel(path=DATA):
    out={}
    with path.open(newline="",encoding="utf-8") as f:
        for row in csv.DictReader(f):
            k=row["region"],row["month"]
            if k in out or k[0] not in LOCAL or k[1] not in MONTH_RANGE: raise ValueError(f"invalid key {k}")
            status=row["status"]
            if status not in ("observed","missing","unreturned"): raise ValueError("invalid status")
            if (status=="observed")!=bool(row["cpi"]): raise ValueError("CPI and status disagree")
            v=Decimal(row["cpi"]) if row["cpi"] else None
            if v is not None and (not v.is_finite() or v<=0): raise ValueError("invalid index")
            out[k]=v
    if set(out)!={(r,m) for r in LOCAL for m in MONTH_RANGE}: raise ValueError("incomplete observation grid")
    return out

def rate(now,old):
    return None if now is None or old is None else 100*(now/old-1)

def compare():
    reg=read_panel()
    local=read_levels()
    findings=[]
    for month in MONTH_RANGE[12:]:
        prior=f"{int(month[:4])-1}-{month[5:]}"
        row=[]
        for r in ("CAR","Ilocos"):
            v=rate(reg[r,month],reg[r,prior])
            a,b=(local.get((LOCAL[r],m,"all_items")) for m in (month,prior))
            lv=None if a is None or b is None else Decimal((a/b-1).numerator)*100/Decimal((a/b-1).denominator)
            row.extend((v,lv))
        findings.append((month,*row))
    return findings

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--refresh",action="store_true",help="refetch published window; inspect revisions before committing")
    if ap.parse_args().refresh: refresh()
    expected=json.loads(META.read_text())["sha256"]
    if hashlib.sha256(DATA.read_bytes().replace(b"\r\n",b"\n")).hexdigest()!=expected: raise ValueError("snapshot checksum mismatch")
    rows=compare()
    f=io.StringIO(newline="")
    w=csv.writer(f,lineterminator="\n")
    w.writerow(["month","CAR_yoy_pct","Baguio_City_yoy_pct","Ilocos_yoy_pct","Pangasinan_yoy_pct"])
    w.writerows((m,*["" if v is None else f"{v:.5f}" for v in vals]) for m,*vals in rows)
    (ROOT/"outputs"/"region-local.csv").write_bytes(f.getvalue().encode())
    valid=[x for x in rows if all(v is not None for v in x[1:])]
    reverse=sum((a-c)*(b-d)<0 for m,a,b,c,d in valid)
    m,a,b,c,d=next(x for x in rows if x[0]=="2026-04")
    def show_rate(value):
        return "unavailable" if value is None else f"{value:.1f}%"
    print(f"April 2026, regional rates: CAR {show_rate(a)}; Ilocos {show_rate(c)}.")
    print(f"Opposite regional and local rankings: {reverse} / {len(valid)} comparable months; ties excluded from numerator.")
if __name__=="__main__": main()
