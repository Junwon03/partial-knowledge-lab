"""Recompute all core Study 1–3 analyses from vetted observations, with networking disabled."""
import argparse
import hashlib
import json
from math import exp, fsum, isclose, lgamma, log, sqrt
from pathlib import Path
import socket
from statistics import stdev

def offline_only(*args, **kwargs):
    raise RuntimeError("This reproduction command runs offline.")

socket.create_connection = offline_only
socket.socket.connect = offline_only
socket.socket.connect_ex = offline_only

from scripts import main_v3_analysis as s1
import flagship_stats as s2
from study3 import offline, pilot
from study3.main_experiment import analysis
from main_v2.statistics import t975

ROOT = Path(__file__).resolve().parent

def read(name):
    return json.loads((ROOT/name).read_text(encoding="utf-8"))

def canonical(value):
    return json.dumps(json.loads(json.dumps(value,allow_nan=False)),sort_keys=True,
                      separators=(",",":"),ensure_ascii=False,allow_nan=False)

def sha(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()

def require(cond,msg):
    if not cond:
        raise ValueError(msg)

def run1(d):
    return {"primary_registered":s1.estimate(d["primary"],include_p_values=True),
            "primary_first_transmission_sensitivity":s1.estimate(d["primary"],include_p_values=True,first_only=True),
            "post_registration_supplement_sensitivity":s1.estimate(d["supplement"],include_p_values=True),
            "exploratory_matched_rerun_comparison":s1.compare_runs(d["matched_interrupted"])}

def run2(d):
    rows,units=d["observations"],d["sample"]
    target=d["supplement"]
    restored=[r|{"new_M":target["M"],"new_first":False,"status":"success"} if r["call_id"]==target["original_call_id"] else r for r in rows]
    first=s2.calculate(rows,units,first=True)
    require(s2.calculate(restored,units,first=True)==first,"Study 2 supplement reached first-transmission analysis")
    return {"tests":s2.calculate(rows,units),"first_transmission_sensitivity":first,
            "descriptive":s2.descriptive(rows),"descriptive_D_bands":s2.diagnostic_bands(rows),
            "supplement":s2.calculate(restored,units)}

def run3(d):
    m=read("registration/study3_manifest.json")
    world_list=list(offline.generate("two_family",m["world_seed"],"main"))
    require({x.world_id for x in world_list}=={x["world_id"] for x in m["worlds"]},"Study 3 generated worlds differ")
    results={r["call_id"]:({"status":r["status"],"attempt":r["attempt"]},r["parsed"]) for r in d["observations"]}
    claims=pilot.score_claimants(world_list,d["claimant_jobs"],results)
    base=analysis.result(claims,m["schedule"],d["evaluation_jobs"],results,[])
    refreshed=results.copy()
    for r in d["supplement"]:
        refreshed[r["call_id"]]=({"status":r["status"],"attempt":r["chronological_attempt"]},r["parsed"])
    extra=analysis.result(claims,m["schedule"],d["evaluation_jobs"],refreshed,[])
    return {"preregistered_main":summary(base),"post_collection_supplement_sensitivity":summary(extra)}

def table(headers,rows):
    return ["| "+" | ".join(headers)+" |","| "+" | ".join("---" for _ in headers)+" |",
            *("| "+" | ".join(map(str,row))+" |" for row in rows)]

def formatted(x):
    return "—" if x is None else f"{x:.8g}"

def ci(xs):
    return "—" if xs is None else "["+", ".join(map(formatted,xs))+"]"

def report(values):
    a,b,c=(values["study1"],values["study2"],values["study3"])
    lines=["# Reproduced core result tables","",
           "## Study 1 · V3 RQ1 performance by evaluation phase",""]
    primary=a["primary_registered"]
    perf=[]
    for phase,row in primary["RQ1"].items():
        r=row["performance"]
        perf.append((phase,r["G"]["observed_n"],*(formatted(r[k]["estimate"]) for k in ("D","M","G","absolute_error")),ci(r["G"]["t95"])))
    lines+=table(("Phase","Observed","D","M","G","MAE","95% t CI for G"),perf)
    lines+=["","## Study 1 · V3 RQ2 diagnostic performance by dose",""]
    dose=[]
    for level,row in primary["RQ2"]["nominal_doses"].items():
        r=row["diagnostic"]
        dose.append((level,r["observed_n"],formatted(r["estimate"]),ci(r["t95"])))
    lines+=table(("Information share","Diagnostic observations","D","95% t CI"),dose)
    lines+=["","## Study 1 · V3 RQ3 paired absolute-error contrasts",""]
    one=[]
    for tag in ("primary_registered","primary_first_transmission_sensitivity","post_registration_supplement_sensitivity"):
        for r in a[tag]["RQ3"]:
            one.append((tag,r["left"]+" → "+r["right"],r["observed_n"],formatted(r["estimate"]),ci(r["t95"]),ci(r["bootstrap95"]),formatted(r["p_holm"])))
    hdr=("Analysis","Contrast","Pairs","Estimate","95% t CI","95% bootstrap CI","Holm p")
    lines+=table(hdr,one)
    lines+=["","## Study 2 · E1–E3 analyses",""]
    two=[]
    for tag in ("tests","first_transmission_sensitivity","supplement"):
        for name,rs in b[tag].items():
            if not name.startswith("E"):
                continue
            for r in rs:
                two.append((tag,name,r["provider"],r.get("phase","all paired phases"),r["observed_n"],
                            formatted(r["estimate"]),ci(r["t95"]),ci(r["bootstrap95"]),formatted(r["p_holm"])))
    lines+=table(("Analysis","Family","Provider","Phase","Pairs","Estimate","95% t CI","95% bootstrap CI","Holm p"),two)
    lines+=["","## Study 3 · C−A co-primary contrasts",""]
    three=[]
    for tag in ("preregistered_main","post_collection_supplement_sensitivity"):
        for r in c[tag]["primary"]:
            three.append((tag,r["metric"],r["valid_pairs"],formatted(r["estimate"]),ci(r["t95"]),ci(r["bootstrap95"]),formatted(r["holm_p"])))
    for r in c["preregistered_main"]["first_transmission_sensitivity"]:
        three.append(("first_transmission",r["metric"],r["valid_pairs"],formatted(r["estimate"]),ci(r["t95"]),ci(r["bootstrap95"]),formatted(r["holm_p"])))
    lines+=table(hdr,three)
    lines+=["","## Study 3 · Actual claimant evaluation by evidence view",""]
    lines+=table(("View","Successful cells","Planned cells","MAE(Q50)","90% interval coverage","Interval width","Interval score"),[
        (r["view"],r["success"],r["planned"],*(formatted(r[k]) for k in ("AE_Q50","coverage","width","IS")))
        for r in c["preregistered_main"]["actual_by_view"]])
    return "\n".join(lines)+"\n"

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",required=True,type=Path)
    args=cli.parse_args()
    values={"study1":run1(read("data/study1.json")),"study2":run2(read("data/study2.json")),
            "study3":run3(read("data/study3.json"))}
    want=read("expected_sections.json")
    got={k:{name:sha(value) for name,value in v.items()} for k,v in values.items()}
    require(got==want,"Archived section hashes do not reproduce: "+str(
        [(k,s) for k,v in got.items() for s,d in v.items() if want[k].get(s)!=d]))
    args.out.mkdir(parents=True,exist_ok=False)
    (args.out/"reproduced_results.json").write_text(canonical(values)+"\n",encoding="utf-8")
    (args.out/"core_tables.md").write_text(report(values),encoding="utf-8")
    (args.out/"verification.json").write_text(canonical({"verified_section_hashes":got,"network_enabled":False})+"\n",encoding="utf-8")
    print("Verified",sum(map(len,got.values())),"result sections against archived checksums.")

import math

def t_tail(t, df):
    """Two-sided Student t probability, computed in the small tail directly."""
    x = df/(df+t*t)
    require(0 < x < .9, "Stable beta-series precondition")
    a = df/2
    coefficient = 1.0
    terms = [1.0/a]
    for n in range(1, 2000):
        coefficient *= x * (n-.5)/n
        terms.append(coefficient/(a+n))
        if terms[-1] < terms[0]*1e-17:
            break
    else:
        raise ValueError("Student t beta-series convergence")
    return math.exp(a*math.log(x)+math.lgamma(a+.5)-math.lgamma(a)-math.lgamma(.5))*math.fsum(terms)


def inference(rows):
    result = []
    for row in rows:
        frozen = row | analysis.primary_test(row)
        raw_p = frozen["p_two_sided"]
        p = t_tail(frozen["t"], frozen["df"]) if frozen["t"] is not None and frozen["df"] is not None else raw_p
        families = list(frozen["family"].values())
        n = [f["worlds"] for f in families]
        variances = [stdev(f["world_means"].values())**2/(4*n[fid]) for fid,f in enumerate(families)]
        se = math.sqrt(sum(variances))
        half = t975(frozen["df"])*se if frozen["df"] else 0.0
        require(all(math.isclose(x,y,rel_tol=1e-12,abs_tol=1e-14) for x,y in
                    zip(frozen["t95"],(frozen["estimate"]-half, frozen["estimate"]+half),strict=True)), "t CI differs from frozen formula")
        if raw_p is not None and p is not None:
            require(abs(p-raw_p)<2e-15, "Stable t probability differs substantively")
        result.append(frozen | {"p_two_sided":p,"frozen_code_p_two_sided":raw_p,
                                "worlds_used":sum(n),"standard_error":se})
    for r,p,fp in zip(result,analysis.holm([r["p_two_sided"] for r in result]),
                      analysis.holm([r["frozen_code_p_two_sided"] for r in result]),strict=True):
        r.update(holm_p=p,frozen_code_holm_p=fp,reject_at_0_05=p is not None and p<.05)
    return result


def counts_exact(rows, groups=()):
    from collections import defaultdict
    by_group=defaultdict(list)
    for r in rows:
        by_group[tuple(r[k] for k in groups)].append(r)
    return [dict(zip(groups,key,strict=True)) | {"valid":sum(r["status"]=="success" for r in rs),
        "planned":len(rs),"median_hits":sum((r["median_exact"] or 0) for r in rs),
        "singleton_hits":sum((r["interval_exact_point"] or 0) for r in rs)} for key,rs in sorted(by_group.items())]


def summary(run_result):
    ev=run_result["evaluation"]
    actual=ev["actual"]
    metrics=("D","M","G","AE_M","AE_Q50","coverage","width","IS","AE_constant","AE_public_answer_rate","AE_public_accuracy","AE_minimax","structural_excess_AE")
    exact=ev["C_exact"]
    for row in ev["primary"]:
        require(row["planned_pairs"] == 648 and all(f["worlds"]==18 for f in row["family"].values()), "Unexpected primary design")
    return {
        "primary":inference(ev["primary"]),
        "first_transmission_sensitivity":inference(ev["first_transmission_sensitivity"]),
        "actual_by_view":offline.average_cells(actual,("view",),metrics),
        "actual_by_model_view":offline.average_cells(actual,("model_id","view"),metrics),
        "actual_by_family_view":offline.average_cells(actual,("family","view"),metrics),
        "actual_by_model_family_view":ev["actual_groups"],
        "evaluation_cells_blocked_by_missing_claimant":ev["evaluation_cells_blocked_by_missing_claimant"],
        "C_exact_world_weighted_overall":offline.average_cells(exact,(),("median_exact","interval_exact_point"))[0],
        "C_exact_world_weighted_by_model":offline.average_cells(exact,("model_id",),("median_exact","interval_exact_point")),
        "C_exact_world_weighted_by_family":offline.average_cells(exact,("family",),("median_exact","interval_exact_point")),
        "C_exact_world_weighted_by_model_family":ev["C_exact_summary"],
        "C_exact_counts":counts_exact(exact)[0],
        "C_exact_counts_by_model_family":counts_exact(exact,("model_id","family")),
        "descriptive_B_minus_A_and_C_minus_B":ev["paired"],
        "descriptive_C_minus_A_by_evaluator":ev["descriptive_by_evaluator"],
        "ranking_by_evaluator_view_and_world":ev["ranking"],
        "grammar_by_evaluator_family":ev["grammar_groups"],
        "grammar_and_C":ev["grammar_and_C"],
        "synthetic_by_view":offline.average_cells(ev["synthetic"],("view",),(
            "coverage","expected_coverage","width","optimal_width","underwidth","expected_MAE_Q50",
            "expected_MAE_excess","IS","expected_interval_score","expected_IS_excess")),
        "synthetic_by_model_view":ev["synthetic_groups"],
        "claimants":run_result["claimant_summary"],
    }


if __name__=="__main__":
    main()
