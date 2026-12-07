"""Recalculate secondary-analysis results from transcribed aggregate data."""
import argparse
import csv
import json
from decimal import Decimal as D
from pathlib import Path

__version__ = '0.5.0'
ROOT = Path(__file__).resolve().parent


def load(name):
    with (ROOT / 'data' / name).open(encoding='utf-8', newline='') as stream:
        return list(csv.DictReader(stream))


def transitions(n, deterministic, assisted):
    if not 0 <= deterministic <= n or not 0 <= assisted <= n:
        raise ValueError('Correctness counts must be between zero and n')
    ed, ea = n - deterministic, n - assisted
    return [(ed - h, ea - h) for h in range(max(0, ed + ea - n), min(ed, ea) + 1)]


def benefit_bounds(pairs, a, b, time_cost, seconds):
    if a <= 0 or b <= 0 or time_cost < 0:
        raise ValueError('a and b must be positive; time cost must be nonnegative')
    values = [a*c-b*r-time_cost*seconds for c, r in pairs]
    return [min(values), max(values)]


def analyze(a=D(1), b=D(1), time_cost=D(0)):
    rows = load('directions.csv')
    configs = load('configurations.csv')
    n = sum(int(r['n']) for r in rows)
    det = sum(int(r['det_correct']) for r in rows)
    assisted = sum(int(r['assisted_correct']) for r in rows)
    tiers = [sum(int(r['model_'+t]) for r in rows) for t in ('easy','medium','hard')]
    model = sum(tiers)
    for r in configs:
        assert sum(int(r[t]) for t in ('easy','medium','hard')) == int(r['total'])
    assert [det, assisted, model] == [int(r['total']) for r in configs[:3]]
    pairs = transitions(80, 70, 71)
    # The affected direction is selected retrospectively from observed outcomes.
    deltas = [D(r['n'])*(D(r['assisted_seconds'])-D(r['det_seconds'])) for r in rows]
    total = sum(deltas)
    restricted = deltas[0]
    rank1 = sum(int(r['rank_one']) for r in rows)
    rank5 = sum(int(r['rank_five']) for r in rows)
    outside = n-rank5
    return {
        'version': __version__, 'n':n,
        'correct': {'deterministic':det,'assisted':assisted,'model_only':model},
        'accuracy': {k:float(D(v)/D(n)) for k,v in [('deterministic',det),('assisted',assisted),('model_only',model)]},
        'model_only_tiers':dict(zip(['easy','medium','hard'],tiers)),
        'net_gain':assisted-det,
        'transition_pairs':[{'corrections':c,'regressions':r} for c,r in pairs],
        'nominal_exact_mcnemar_p':1.0, # all feasible discordant counts differ by one
        'added_case_seconds':str(total),
        'added_case_minutes':str(total/60),
        'restricted_added_case_minutes':str(restricted/60),
        'restricted_time_reduction_percent':float(100*(1-restricted/total)),
        'restricted_correct':int(rows[0]['assisted_correct'])+sum(int(r['det_correct']) for r in rows[1:]),
        'retrospective_tier_ceiling':tiers[0]+int(configs[0]['medium'])+int(configs[0]['hard']),
        'retrieval':{'rank_one':rank1,'rank_five':rank5,'outside':outside,
                     'deterministic_outside_bounds':[max(0,det-rank5),min(det,outside)],
                     'assisted_outside_bounds':[max(0,assisted-rank5),min(assisted,outside)]},
        'prompt_tokens':sum(int(r['prompt_tokens']) for r in rows),
        'completion_tokens':sum(int(r['completion_tokens']) for r in rows),
        'benefit_assumptions':{'a':str(a),'b':str(b),'time_cost_per_second':str(time_cost)},
        'benefit_full_bounds':[str(v) for v in benefit_bounds(pairs,a,b,time_cost,total)],
        'benefit_restricted_bounds':[str(v) for v in benefit_bounds(pairs,a,b,time_cost,restricted)]}


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--a',type=D,default=D(1))
    p.add_argument('--b',type=D,default=D(1))
    p.add_argument('--time-cost',type=D,default=D(0))
    p.add_argument('--output',type=Path)
    args=p.parse_args()
    result=json.dumps(analyze(args.a,args.b,args.time_cost),indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(result,encoding='utf-8')
    else:
        print(result,end='')

if __name__=='__main__':
    main()
