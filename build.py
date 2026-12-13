from pathlib import Path
import random,json,math,os
import polars as pl
from levels import compute_levels
from position_sizer import SizingParameters,calculate_position
os.chdir(Path(__file__).resolve().parent)
data=[]
for i in range(3):
    rng=random.Random(203+i)
    bars=[]
    last=42
    tr=[]
    for j in range(120):
        s=[.54,.32,1.04][i]
        o=round(last+rng.gauss(0,.22*s),2)
        c=round(o+rng.gauss([.095,0,-.025][i],s),2)
        h=round(max(o,c)+rng.uniform(.08,.8)*s,2)
        l=round(min(o,c)-rng.uniform(.08,.8)*s,2)
        tr.append(max(h-l,abs(h-last),abs(l-last)))
        bars.append(dict(open=o,close=c,high=h,low=l,volume=rng.randrange(10000,90000),atr_14=sum(tr[-14:])/len(tr[-14:])))
        last=c
    levels=compute_levels(pl.DataFrame(bars))
    rows=[]
    for level in levels['atr_stop']:
        if level['side']!='support':continue
        stop=level['value']
        grid={}
        for a in [50000,100000,200000,500000]:
            for r in range(1,21):
                result=calculate_position(SizingParameters(a,c,stop,r/10,max_position_pct=100))
                n=result['final_recommended_shares']
                assert 0<=n*c<=a+.001 and n*(c-stop)<=a*r/1000+.001
                grid[f'{a}-{r}']=n
        rows.append(dict(stop=stop,grid=grid))
    assert len(rows)==2 and rows[0]['stop']>rows[1]['stop']
    print(i,c,[(p['stop'],p['grid']['100000-10']) for p in rows])
    data.append(dict(bars=bars[-60:],rows=rows))
if Path('ui.html').exists():
    Path('demo.html').write_text(Path('ui.html').read_text().replace('__DATA__',json.dumps(data)).replace('__LICENSE__','\n\n'.join(p.read_text() for p in sorted(Path('.').glob('*LICENSE')))))
