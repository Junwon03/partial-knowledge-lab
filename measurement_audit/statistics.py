"""Equal-world summaries and paired contrasts, never treating model calls as clusters."""
from collections import defaultdict
from statistics import mean,stdev
import math,random

# Two-sided 95% t criticals for small numbers of worlds. Fixed published quantiles.
T975={2:12.706205,3:4.302653,4:3.182446,5:2.776445,6:2.570582,
      7:2.446912,8:2.364624,9:2.306004,10:2.262157,15:2.144787,20:2.093024}

def world_interval(rows,value,*,repetitions=4000,seed=20261124):
    grouped=defaultdict(list)
    for row in rows:
        if row.get(value) is not None:grouped[row['world_id']].append(row[value])
    worlds={w:mean(v) for w,v in sorted(grouped.items())};values=list(worlds.values());n=len(values)
    result={'worlds':n,'within_world_counts':{w:len(grouped[w]) for w in worlds},
            'world_means':worlds,'estimate':mean(values) if values else None,'t95':None,'bootstrap95':None,
            'warning':'Few-world intervals require caution. One-world results have no world-level CI.'}
    if n<2:return result
    se=stdev(values)/math.sqrt(n)
    if n in T975:
        h=T975[n]*se;result['t95']=[mean(values)-h,mean(values)+h]
    rng=random.Random(seed)
    boot=sorted(mean(rng.choices(values,k=n)) for _ in range(repetitions))
    result['bootstrap95']=[boot[int(.025*(repetitions-1))],boot[int(.975*(repetitions-1))]]
    return result

def paired_contrasts(rows,left,right,value='absolute_error',expected_cells=None):
    """Retain only matched cells, report exclusions; aggregate differences within world."""
    matched=defaultdict(dict)
    for key in expected_cells or []:matched[tuple(key)]={}
    for row in rows:
        if row['phase'] not in (left,right):continue
        key=tuple(row[k] for k in ('world_id','condition_id','claimant','verifier'))
        if row['phase'] in matched[key]:raise ValueError('Duplicate cell; aggregate replicates explicitly first')
        matched[key][row['phase']]=row[value]
    diffs=[];missing=0
    for key,pair in matched.items():
        if set(pair)=={left,right} and all(v is not None for v in pair.values()):
            diffs.append({'world_id':key[0],'change':pair[right]-pair[left]})
        else:missing+=1
    return {'incomplete_pairs':missing,'matched_pairs':len(diffs),**world_interval(diffs,'change')}
