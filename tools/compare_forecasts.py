import sys,pandas as pd,numpy as np
a=pd.read_parquet(sys.argv[1]);b=pd.read_parquet(sys.argv[2])
k=['event','region','origin','target_month','horizon','model','run'];q=[c for c in a.columns if c.startswith('q')]
m=a.merge(b,on=k,suffixes=('_old','_new'));print(sys.argv[2].split('/')[-1],'rows',len(a),len(b),'merged',len(m))
d=max(float((m[c+'_old']-m[c+'_new']).abs().max()) for c in q);print('  max abs diff over quantiles:',d)
for (mod,run),g in m.groupby(['model','run']):
    print('   ',mod,run,max(float((g[c+'_old']-g[c+'_new']).abs().max()) for c in q))
