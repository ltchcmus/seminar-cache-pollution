"""Create focused figures and evidence-linked seminar material from the canonical exports."""
import json
import re
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.colors import TwoSlopeNorm
import numpy as np
from build_f4_analysis import C, NAMES, P, POLICIES, ROOT, S, WORK, READS, SELECTS
from build_f4_analysis import distribution, obs, point, delta, sim_id

DB = ["cluster052-db-c05-s00", "cluster052-db-c05-s25"]
ROOT_RELATIVE = "results/official/thinh/" + ROOT.name
FIGURES = WORK/"seminar-figures"
COLORS = ["#137279","#b84f2a"]
INK = "#1b2e37"
GRAY = "#546873"


def write(name, content):
    (WORK/name).write_text(content.strip()+"\n", encoding="utf8", newline="\n")


def save(fig, name):
    for extension in ("png","svg"):
        fig.savefig(FIGURES/f"{name}.{extension}", dpi=200, bbox_inches="tight", metadata={"Title":name})
    plt.close(fig)


def figures():
    FIGURES.mkdir(exist_ok=True)
    plt.rcParams.update({"font.family":"DejaVu Sans","axes.spines.top":False,"axes.spines.right":False,
                         "axes.labelcolor":INK,"xtick.color":INK,"ytick.color":INK,"text.color":INK,
                         "font.size":12,"axes.titleweight":"bold"})
    fig, ax = plt.subplots(figsize=(9,4.7),layout="constrained")
    x = np.arange(2)
    for offset, policy, color in zip((-.16,.16),POLICIES[:2],COLORS,strict=True):
        nums = [point(s,policy,SELECTS) for s in DB]
        ax.scatter(x+offset,nums,s=155,c=color,label=NAMES[policy],zorder=3)
        for xpos,n in zip(x+offset,nums,strict=True):
            ax.text(xpos,n+3.4,f"{n:.1f}",color=color,ha="center",weight="bold")
    ax.set(title="Two-hit issued more PostgreSQL SELECTs",ylabel="SELECT attempts per 1,000 requests",
           xticks=x,xticklabels=["0% scan","25% scan"],ylim=(721,805),xlim=(-.47,1.47))
    ax.legend(frameon=False,loc="upper left",ncol=2)
    ax.grid(axis="y",alpha=.18)
    fig.supxlabel("Cluster052 · 5% total capacity · five repeats per cell · min = median = max",fontsize=10,color=GRAY)
    save(fig,"db_selects")

    fig, axes = plt.subplots(1,2,figsize=(10.5,4.7),layout="constrained",sharey=True)
    norm=TwoSlopeNorm(vmin=-100,vcenter=0,vmax=100)
    for trace,ax in zip(("017","052"),axes,strict=True):
        grid=np.array([[delta(sim_id(trace,c,f),"lru_twohit",READS) for f in (0,10,25,50)] for c in (1,5,10)])
        image=ax.imshow(grid,cmap="RdBu_r",norm=norm,aspect="auto")
        for (y,x),value in np.ndenumerate(grid):
            ax.text(x,y,f"{value:+.1f}",color="white" if abs(value)>=56 else INK,weight="bold",ha="center",va="center")
        ax.set(title=f"cluster{trace}",xlabel="Scan replacement",xticks=range(4),
               xticklabels=["0%","10%","25%","50%"],yticks=range(3),yticklabels=["1%","5%","10%"])
        for spine in ax.spines.values():
            spine.set_visible(False)
    axes[0].set_ylabel("Total logical capacity")
    fig.colorbar(image,ax=axes,shrink=.72,label="Two-hit − LRU reads per 1,000")
    fig.suptitle("Simulation benefits depended on the trace",weight="bold",fontsize=16)
    fig.supxlabel("Blue means two-hit issued fewer modeled reads. Red means it issued more.",fontsize=10,color=GRAY)
    save(fig,"sim_reads_by_trace")

    scenario=DB[1]
    fig, axes = plt.subplots(1,2,figsize=(9.5,4.2),layout="constrained")
    for ax, metric, multiplier, label, upper in [
        (axes[0],"hot_retention_scan",100,"Own pre-cached hot keys retained (%)",100),
        (axes[1],"recovery_requests",1,"Post requests to recovery",1400)
    ]:
        values=[point(scenario,p,metric)*multiplier for p in POLICIES[:2]]
        ax.bar(range(2),values,color=COLORS,width=.6)
        for xpos,value in enumerate(values):
            ax.text(xpos,value+.025*upper,f"{value:.2f}%" if multiplier==100 else f"{value:,.0f}",ha="center",weight="bold")
        ax.set(ylabel=label,xticks=range(2),xticklabels=["LRU","Two-hit"],ylim=(0,upper))
        ax.grid(axis="y",alpha=.18)
    fig.suptitle("Two-hit retained more hot keys and recovered later",weight="bold",fontsize=16)
    fig.supxlabel("PostgreSQL · cluster052 · 5% capacity · 25% scan · all five repeats recovered",fontsize=10,color=GRAY)
    save(fig,"db_retention_recovery")
    receipt = {
        "source":ROOT_RELATIVE,
        "figures":{
            "db_selects":[obs(s,p,SELECTS) for s in DB for p in POLICIES[:2]],
            "sim_reads_by_trace":[obs(sim_id(t,c,f),"lru_twohit",READS+":delta")
                                  for t in ("017","052") for c in (1,5,10) for f in (0,10,25,50)],
            "db_retention_recovery":[obs(scenario,p,m) for p in POLICIES[:2] for m in ("hot_retention_scan","recovery_requests")],
        },
    }
    (FIGURES/"source_claims.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf8")


def numbers():
    f4=(WORK/"F4_SCIENTIFIC_ANALYSIS.md").read_text(encoding="utf8")
    db=f4[f4.index("| Metric | 0% LRU"):f4.index("### Scan cost by phase")].strip()
    lines=["# Presentation numbers","",
           "Canonical PostgreSQL results for cluster052 at 5% capacity. Five repeats per cell. Values show median [min–max], IQR and claim ID. The ranges and IQR describe repeat spread.",
           "",db,"","## Simulation display table","",
           "Two-hit minus LRU modeled reads per 1,000 measured requests. Negative favors two-hit. Five repeats per cell gave zero min–max spread and zero IQR.",
           "","| Trace | Capacity | 0% scan | 10% scan | 25% scan | 50% scan |","|---|---:|---:|---:|---:|---:|"]
    for t in ("017","052"):
        for c in (1,5,10):
            ss=[sim_id(t,c,f) for f in (0,10,25,50)]
            vals=[f"{delta(s,'lru_twohit',READS):+.2f} ({obs(s,'lru_twohit',READS+':delta')})" for s in ss]
            lines.append("| "+ " | ".join([f"cluster{t}",f"{c}%",*vals])+" |")
    lines.extend(["","See CLAIMS_INDEX.md for source locations and F4_SCIENTIFIC_ANALYSIS.md for all SIM policy medians and interpretation."])
    write("PRESENTATION_NUMBERS.md","\n".join(lines))


def material():
    relative=obs(DB[1],"lru_twohit",SELECTS+":relative_change_pct")
    write("HEADLINE_FINDINGS.md",f"""
# Headline findings

**Two-hit preserved more hot keys and issued more SQL reads in the canonical PostgreSQL case.** At 25% scan and 5% total capacity, LRU issued 758.8 SELECTs per 1,000 requests and two-hit issued 782.1. The five paired runs all showed +23.3 (+3.07%). LRU also led in the zero-scan condition, with a paired difference of +30.1 SELECTs per 1,000 for two-hit. OBS00090 · OBS00131 · OBS03309 · {relative} · OBS03145.

**The modeled read effect had opposite signs on the two traces.** Two-hit improved every one of the 12 cluster017 cells and worsened every one of the 12 cluster052 cells. The paired median ranged from −97.38 to +75.20 modeled reads per 1,000. See the 24 cell references in PRESENTATION_NUMBERS.md and the extremes OBS04057 and OBS10289.

**Retention and recovery gave different results.** At the 25% DB scan boundary, LRU retained 54.55% of its pre-cached hot subset and two-hit retained 84.62% of its own subset. All five repeats recovered for each policy. Median recovery was 800 and 1,200 post requests respectively. OBS00105 · OBS00146 · OBS00116 · OBS00157.

**The measured p95 effect was near zero at 25% scan.** The median paired difference was −0.0025 ms, with repeat differences spanning −0.1776 to +0.4186 ms and IQR 0.0695 ms. This is mixed evidence for a timing advantage. OBS03377.
""")
    write("RECOMMENDATIONS_AND_LIMITATIONS.md","""
# Recommendations and limitations

## Recommendations

- Keep admit-all LRU for the evaluated cluster052 DB setting when minimizing backend reads is the goal. The higher read rate with two-hit appeared at both tested scan levels. OBS03145 · OBS03309.
- Evaluate two-hit on representative traces before changing the policy for a service. The cluster017 simulator cases give grounds for DB validation. Select against the target objective, such as reads per 1,000, and retain timing and recovery as separate outcome checks. OBS04057.
- When hot retention is a separate service requirement, quantify its benefit alongside resident capacity, read cost and recovery. At 25% DB scan, the higher retention fraction co-occurred with extra SELECTs and later recovery. OBS03369 · OBS03309 · OBS03413.

## Limitations

- Production relevance is bounded by two pinned Twitter trace prefixes. The DB layer tested one trace, one capacity, two scan conditions, serial loopback HTTP and one host.
- Scan pollution uses deterministic replacement by unique requests. This isolates a workload perturbation and cannot represent the full distribution of production scans, object mutations or arrivals.
- The fixed logical-byte model compares the complete policies at equal total budget. It cannot attribute the effect separately to ghost size, the two-miss admission rule, or process memory outside the modeled cache.
- Recovery means three consecutive corresponding post-scan windows reach 95% of the policy's own zero-scan hit rate. Windows are 1,000 requests for SIM and 200 for DB. Retention fractions use policy-specific pre-cached subsets. Retention and recovery can therefore move in different directions.
- Quantiles, ranges and IQR summarize five repeats. Those are descriptive statistics. Timing is host-dependent, and deterministic cache outcomes show zero spread even when latency varies.
- All canonical results come from one verified attempt. The external reproduction retains its own observations and timing statistics.
""")
    write("FIGURE_GUIDE.md","""
# Figure guide

All three focused charts are available in PNG and SVG under seminar-figures. Their exact observation IDs are in seminar-figures/source_claims.json. Values come from the verified canonical evaluation/summary.csv and evaluation/paired_summary.csv. The official bundle retains the sealed original plots and source mapping.

| Figure | How to read | Suggested narration |
|---|---|---|
| [DB reads](seminar-figures/db_selects.svg) | X shows two scan conditions. Y is actual SELECT attempts per 1,000 measured requests. The dot plot uses a focused, labeled y-axis. Each point is a five-repeat median with zero spread. | The orange point is higher in both conditions. Compare policies within a scan condition before discussing two-hit's smaller scan-induced increase. |
| [SIM paired grid](seminar-figures/sim_reads_by_trace.svg) | Cells show the paired difference of modeled reads per 1,000. Blue and minus favor two-hit. Red and plus favor LRU. Both panels share a scale centered at zero. Rows vary total capacity and columns vary scan fraction. | The direction changes with the trace throughout the grid. Name the simulation layer. |
| [DB retention and recovery](seminar-figures/db_retention_recovery.svg) | Left shows the percentage of each policy's own pre-cached hot keys remaining at the end of scan. Right shows post-scan requests until recovery. Both policies recovered in all five repeats. | Higher retention and later recovery occurred together. Cite SELECT counts separately when discussing the backend cost. |

### Optional timing slide

Use the p95 paired-effect row from PRESENTATION_NUMBERS.md with the official figures/db_http_latency.svg. The original shows per-run HTTP latency percentile medians and min–max ranges across repeats. Report the paired difference of −0.0025 ms with its range across zero at 25% scan (OBS03377).
""")


def claim_index():
    documents=["F4_SCIENTIFIC_ANALYSIS.md","HEADLINE_FINDINGS.md","PRESENTATION_NUMBERS.md",
               "RECOMMENDATIONS_AND_LIMITATIONS.md","FIGURE_GUIDE.md"]
    referenced=set()
    for doc in documents:
        referenced.update(re.findall(r"\bOBS\d{5}\b",(WORK/doc).read_text(encoding="utf8")))
    mappings=json.loads((FIGURES/"source_claims.json").read_bytes())["figures"]
    referenced.update(claim for claims in mappings.values() for claim in claims)
    keyed={c["claim_id"]:c for c in C.values()}
    assert referenced <= keyed.keys()
    lines=["# Claims index","","These entries resolve each cited observation in the research and seminar documents. The complete official ledger has 11,696 rows. It is at "+ROOT_RELATIVE+"/claims.csv.",
           "","The row number counts data rows below the CSV header. The raw path is relative to "+ROOT_RELATIVE+". The complete source_artifact_paths list in claims.csv contains the other repeats and any matched control.",
           "","| Claim | Scenario and policy | Metric | Value | Summary source | First raw artifact |","|---|---|---|---:|---|---|"]
    for claim in sorted(referenced):
        c=keyed[claim]
        p=json.loads(c["source_artifact_paths"])[0]
        assert (ROOT/p).is_file()
        value=f"{float(c['value']):.7g}" if c["value"] else "unavailable"
        lines.append(f"| {claim} | {c['scenario_id']} / {c['policy']} | {c['metric']} | {value} {c['unit']} | {c['summary_file']} row {c['summary_row']} | {p} |")
    write("CLAIMS_INDEX.md","\n".join(lines))
    print(f"Indexed {len(referenced)} used claims and {len(mappings)} focused figure datasets")


if __name__ == "__main__":
    assert json.loads((ROOT/"verification.json").read_bytes())["official_core_pass"]
    figures()
    numbers()
    material()
    claim_index()
