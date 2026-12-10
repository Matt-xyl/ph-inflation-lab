"""Exact sign of the weighted year-on-year CPI gap over the three-weight simplex."""
from fractions import Fraction as F
import argparse
import csv
from pathlib import Path
from basket_case import read_levels, paired_levels, basket_gap

ROOT=Path(__file__).resolve().parent
TOL=F(1,10**8)

def sign_numerator(levels, weights):
    if len(weights)!=3 or min(weights)<0 or sum(weights)!=1: raise ValueError("invalid weights")
    a,b,c,d=(sum(i*w for i,w in zip(row,weights,strict=True)) for row in levels)
    if min(b,d)<=0: raise ValueError("nonpositive prior index")
    return a*d-c*b

def crossings(poly,tol=TOL):
    """All roots of a*x*x+b*x+c on [0,1]. Exact point roots or enclosing brackets."""
    a,b,c=map(F,poly)
    if tol<=0: raise ValueError("positive tolerance required")
    if a==b==c==0: return "all", []
    fn=lambda x:(a*x+b)*x+c
    knots=[F(0),F(1)]
    if a and 0<(-b/(2*a))<1: knots.insert(1,-b/(2*a))
    roots=[(x,x) for x in knots if fn(x)==0]
    for left,right in zip(knots,knots[1:]):
        sl=fn(left)
        if sl*fn(right)>=0: continue
        while right-left>tol:
            mid=(left+right)/2
            sm=fn(mid)
            if not sm: left=right=mid; break
            if sl*sm<0: right=mid
            else: left,sl=mid,sm
        roots.append((left,right))
    return ("isolated" if roots else "none"), sorted(roots)

def slice_roots(levels,transport):
    """Solve along a line of fixed transport weight. Return brackets in *food* weight."""
    t=F(transport)
    if not 0<=t<=1: raise ValueError("transport must be in [0,1]")
    def value(x):
        f=(1-t)*x
        return sign_numerator(levels,(f,t,1-f-t))
    if t==1:
        return ("point-tie",[(F(0),F(0))]) if not value(F(0)) else ("none",[])
    c,m,e=(value(x) for x in (F(0),F(1,2),F(1)))
    a=2*(e+c-2*m)
    kind,roots=crossings((a,e-c-a,c))
    return kind,[(l*(1-t),r*(1-t)) for l,r in roots]

def draw(levels,month,path):
    # A sampled sign map, not a contour or an area estimate.
    width,height=580,400
    colors={1:"#1e6073",-1:"#aa4b28",0:"#202020"}
    dots=[]
    for i in range(21):
        for j in range(21-i):
            f,t=F(i,20),F(j,20)
            n=sign_numerator(levels,(f,t,1-f-t))
            x=60+float(f)*440+float(t)*220
            y=330-float(t)*235
            color=colors[(n>0)-(n<0)]
            if n<0: dots.append(f'<path fill="{color}" d="M{x:.1f} {y-3.4:.1f} l3.4 3.4 -3.4 3.4 -3.4 -3.4Z"/>')
            else: dots.append(f'<circle fill="{color}" cx="{x:.1f}" cy="{y:.1f}" r="3"/>')
    svg=f'''<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" role="img" aria-labelledby="title desc"><title id="title">Which basket grew faster in {month}?</title><desc id="desc">Triangle sampled every five percentage points. Blue circles show faster Baguio CPI growth; orange diamonds faster Pangasinan growth. Exact ties are black. CSV slice results are available.</desc>
<rect width="580" height="400" fill="white"/><g fill="#182d34" font-family="system-ui, sans-serif"><text x="22" y="31" font-size="22" font-weight="600">Which basket grew faster in {month}?</text><text x="22" y="55" font-size="13">Blue circle: Baguio · Orange diamond: Pangasinan · Black: tie</text><path d="M60 330 L500 330 280 95 Z" stroke="#ccd2d4" fill="none"/><text x="280" y="82" text-anchor="middle" font-size="13">100% transport</text><text x="40" y="358" font-size="13">100% housing</text><text x="515" y="358" text-anchor="end" font-size="13">100% food</text><text x="22" y="387" font-size="12">Dots are sampled weights, not estimates of household spending.</text></g>{''.join(dots)}</svg>'''
    path.write_bytes((svg+"\n").encode())

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--month",default="2026-11",help="month for the sampled SVG")
    args=ap.parse_args()
    data=read_levels()
    if args.month not in {k[1] for k in data}: ap.error("month unavailable")
    try: levels=paired_levels(data,args.month)
    except KeyError: ap.error("no full prior-year basket for month")
    out=ROOT/"outputs"
    draw(levels,args.month,out/"simplex-atlas.svg")
    rows=[]
    flips=available=0
    for month in sorted({k[1] for k in data}):
        try: levels=paired_levels(data,month)
        except KeyError: continue
        available+=1
        n=sign_numerator(levels,(F(2,5),F(1,4),F(7,20)))
        q=sign_numerator(levels,(F(1,2),F(1,4),F(1,4)))
        flips+=n*q<0
        for t in map(F,("0","0.1","0.25","0.5","0.75","1")):
            kind,rs=slice_roots(levels,t)
            for l,r in rs or [(None,None)]:
                rows.append((month,str(t),kind,"" if l is None else str(l),"" if r is None else str(r)))
    with (out/"simplex-slices.csv").open("w",newline="",encoding="utf-8") as f:
        w=csv.writer(f,lineterminator="\n");w.writerow(("month","transport_weight","type","food_lower_exact","food_upper_exact"));w.writerows(rows)
    print(f"{flips}/{available} months reversed between 40% and 50% food at 25% transport.")
    kind,rs=slice_roots(paired_levels(data,args.month),F(1,4))
    print(f"{args.month}, 25% transport: {kind}, food-share brackets =",[(str(l),str(r)) for l,r in rs])

if __name__=="__main__": main()
