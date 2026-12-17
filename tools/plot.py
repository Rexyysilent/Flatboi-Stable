"""Regenerate comparison plot with matplotlib, using only the verified rows."""
from verify import results, ROOT
from statistics import median
import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
r=results()
ink='#172f43'
teal='#007c74'
muted='#496379'
fig=plt.figure(figsize=(12.2,6.5),facecolor='white')
def label(x,y,s,sz=11,c=ink,w='normal',**kw):
    fig.text(x,y,s,fontsize=sz,color=c,weight=w,**kw)
label(.04,.923,'FLATBOI    /    CPU BENCHMARK                                      PHerc. 1667   +   PHerc. Paris 4',11,teal,'bold')
speed=median(t['speedup'] for t in r)
mem=100*(1-median(t['rss_fraction'] for t in r))
label(.04,.835,f'{speed:.2f}× median speedup with {mem:.1f}% lower peak memory',23,ink,'bold')
label(.04,.78,'Full flattening application  •  4 logical CPUs  •  4 timed runs per method on each chart',12,muted)
label(.04,.683,'Chart',11,ink,'bold')
label(.224,.683,'Elapsed time (s)',11,ink,'bold')
label(.581,.683,'Peak RSS (MiB)',11,ink,'bold')
label(.958,.683,'Speedup',11,ink,'bold',ha='right')
for x,field,maxval,decimals in [(.224,'s',20,2),(.581,'MiB',1150,0)]:
    ax=fig.add_axes((x,.18,.294,.48))
    ax.set_xlim(0,maxval)
    ax.set_ylim(5.5,-.5)
    for i,t in enumerate(r):
        for mode,offset,color in [('slim',-.154,muted),('stable',.154,teal)]:
            value=t[mode+'_'+field]
            ax.barh(i+offset,value,height=.235,color=color)
            ax.text(value+maxval*.019,i+offset,f'{value:.{decimals}f}',color=color,va='center',fontsize=9)
    ax.axis('off')
for i,t in enumerate(r):
    y=.62-.08*i
    label(.04,y,t['chart'],11,ink,va='center')
    label(.958,y,f"{t['speedup']:.2f}×",13,teal,'bold',ha='right',va='center')
    if i<5: fig.add_artist(mpl.lines.Line2D([.04,.96],[y-.04]*2,transform=fig.transFigure,color='#e7edf0',lw=.65))
label(.04,.114,'■  Stock SLIM',11,muted,'bold')
label(.196,.114,'■  Stable',11,teal,'bold')
label(.04,.055,'Bars show medians. Speedup uses paired time ratios. Timing excludes CT rendering and the separate geometry audit.',10,muted)
fig.savefig(ROOT/'figures/benchmark.png',dpi=145)
