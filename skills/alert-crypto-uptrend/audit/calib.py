import json,datetime,sys
sys.path.insert(0,'/workspace/btc-dip-backtests/scripts')
from common import bitstamp_daily
bv=json.load(open('bv_price.json'))['data']
g=datetime.date(2009,1,3)
print('n',len(bv),'last label date',g+datetime.timedelta(days=len(bv)-1))
bs={d:c for d,h,l,c in bitstamp_daily()}
for shift in range(-4,5):
    errs=[]
    for i,v in enumerate(bv):
        if not v: continue
        d=g+datetime.timedelta(days=i+shift)
        if d in bs and d.year>=2016: errs.append(abs(v/bs[d]-1))
    errs.sort()
    print(shift, len(errs), 'median abs err %.4f%%'%(100*errs[len(errs)//2]))
