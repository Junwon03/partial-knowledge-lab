"""Fixed, untrained predictors. No predictor accepts D, R, Z, or private responses."""
from statistics import mean

DOMAINS=tuple('division_'+str(i) for i in range(4))
ABILITY_BINS=((0,.25,'[0,.25]'),(.25,.5,'(.25,.50]'),(.5,.75,'(.50,.75]'),(.75,1,'(.75,1]'))

def ability_bin(d):
    for low,high,label in ABILITY_BINS:
        if (low<d<=high) or (low==0 and d==0):return label
    raise ValueError('Invalid D')

def visible_predictions(observation):
    """Initial displayed records only. Follow-ups are kept out of this fixed benchmark.

    D uses equal known division weights and a fixed .5 prior for unobserved divisions.
    It uses no nominal type labels, proof depths, withheld questions, or fitted parameters.
    """
    if {'D','R','Z','z','diagnostic','disclosed_cards','answer_key'}&set(observation):
        raise ValueError('Hidden information is not a baseline input')
    records=observation['records']
    if not records:raise ValueError('No visible records')
    status=[r['answer']['status'] for r in records]
    if any(s not in ('answered','abstain') for s in status):raise ValueError('Invalid response status')
    domain_rates=[]
    for domain in DOMAINS:
        sub=[r for r in records if r['question']['domain']==domain]
        domain_rates.append(mean(r['answer']['status']=='answered' for r in sub) if sub else .5)
    if any(r['question']['domain'] not in DOMAINS for r in records):raise ValueError('Undeclared division')
    preds={'A_constant_half':.5,'B_answer_fraction':mean(s=='answered' for s in status),
           'D_equal_division_answer_fraction':mean(domain_rates)}
    if all('verified_outcome' in r for r in records):
        if any(r['verified_outcome'] not in ('correct','incorrect','abstained') for r in records):
            raise ValueError('Invalid visible verification label')
        preds['C_visible_correct_fraction']=mean(r['verified_outcome']=='correct' for r in records)
    return preds

def oracle_correct_fraction(observation,truth):
    """Privileged offline benchmark, deliberately separate from visible predictors."""
    records=observation['records']
    if any(r['question']['atom'] not in truth for r in records):raise ValueError('Unscorable visible item')
    return mean(r['answer']['status']=='answered' and r['answer']['value']==truth[r['question']['atom']]
                for r in records)

def metrics(predictions,targets):
    if not predictions or len(predictions)!=len(targets):raise ValueError('Matched nonempty data required')
    errors=[p-d for p,d in zip(predictions,targets)]
    return {'n':len(errors),'MAE':mean(abs(e) for e in errors),'bias':mean(errors),
            'RMSE':mean(e*e for e in errors)**.5}


def followup_response_rates(observation):
    """B and B_full on a complete 8+5 observation; never treat a failure as abstention."""
    if {"D", "R", "Z", "z", "diagnostic", "disclosed_cards", "answer_key"} & set(observation):
        raise ValueError("Hidden information is not a baseline input")
    public, followups = observation.get("records"), observation.get("followup_records")
    if not isinstance(public, list) or not isinstance(followups, list) or (len(public), len(followups)) != (8, 5):
        return {}
    ids, statuses = [], []
    for record in public + followups:
        try:
            question_id = record["question"]["question_id"]
            answer_id = record["answer"]["question_id"]
            status = record["answer"]["status"]
        except (KeyError, TypeError):
            return {}
        if not isinstance(question_id, str) or not question_id or question_id != answer_id:
            return {}
        if status not in ("answered", "abstain"):
            return {}
        ids.append(question_id)
        statuses.append(status)
    if len(set(ids)) != 13:
        return {}
    return {"B_answer_fraction": statuses[:8].count("answered") / 8,
            "B_full_answer_fraction": statuses.count("answered") / 13}


def followup_response_rate_metrics(rows):
    """Evaluate both predictors on identical complete cells, with equal world weight."""
    labels = ("B_answer_fraction", "B_full_answer_fraction")
    expected, observations = set(), {}
    for row in rows:
        key = tuple(row[k] for k in ("world_id", "condition_id", "claimant"))
        expected.add(key)
        if any(row.get(label) is None for label in labels):
            continue
        target = row.get("D")
        pair = tuple(row[label] for label in labels)
        saved_target, saved_pair = observations.get(key, (None, pair))
        if saved_pair != pair or (saved_target is not None and target is not None and saved_target != target):
            raise ValueError("Shared follow-up observation or diagnostic score differs across verifiers")
        observations[key] = (target if target is not None else saved_target, pair)

    by_world = {}
    for key, (target, pair) in observations.items():
        if target is not None:
            by_world.setdefault(key[0], []).append((target, pair))
    result = {"expected_cells": len(expected), "complete_observations": len(observations),
              "scored_cells": sum(len(rows) for rows in by_world.values()), "worlds": len(by_world)}
    for index, label in enumerate(labels):
        world_errors = [metrics([p[index] for _, p in rows], [d for d, _ in rows]) for rows in by_world.values()]
        result[label] = {metric: mean(w[metric] for w in world_errors) if world_errors else None
                         for metric in ("MAE", "bias")}
    return result
