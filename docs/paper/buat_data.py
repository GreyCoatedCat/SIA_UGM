"""Bangkitkan angka (angka.tex), tabel (tabel/*.tex), dan grafik (gambar/*.pdf) paper dari berkas di results/.

    ../../.venv/bin/python buat_data.py
Tidak ada angka hasil pengukuran yang diketik tangan di paper.tex.
"""
import csv
import glob
import json
import re
import statistics as st
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import matplotlib.ticker  # noqa: E402,F401

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from tools.compare import latest_builds, token_stats  # noqa: E402
from ui import results as R  # noqa: E402

RES = ROOT / "results"
TAB, FIG = HERE / "tabel", HERE / "gambar"
TAB.mkdir(exist_ok=True)
FIG.mkdir(exist_ok=True)
M: dict[str, str] = {}
U = (1, 10, 50, 100)
BLN = "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split()


def koma(v, d=1):
    s = f"{v:,.{d}f}"
    return s.replace(",", "_").replace(".", "{,}").replace("_", ".")


def put(name, v, d=1):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    assert name not in M, name
    M[name] = v if isinstance(v, str) else koma(v, d)


def tgl(s):
    return f"{int(s[6:8])} {BLN[int(s[4:6]) - 1]} {s[:4]}"


def summary(folder):
    return json.loads((RES / "loadtest" / folder / "summary.json").read_text())


def users(folder):
    return {int(r["users"]): r for r in summary(folder)["summary"]}


# ------------------------------------------------------------------ run yang dirujuk laporan
cmp_md = (RES / "comparison.md").read_text()
secs = R.sections(cmp_md)
dirs = {}
for stamp, tag in re.findall(r"`(\d{8}-\d{6})_((?:baseline|optimized)_\w+)`", cmp_md):
    dirs[tag] = f"{stamp}_{tag}"
hari = dirs["baseline_ugm_retrieval"][:8]
for tag in ("baseline_ugm", "optimized_ugm"):
    dirs[tag] = Path(sorted(glob.glob(str(RES / "loadtest" / f"{hari}-*_{tag}")))[-1]).name
LLM_REF = "20261120-120322_baseline_ugm"
bu, ou = users(dirs["baseline_ugm_retrieval"]), users(dirs["optimized_ugm_retrieval"])
bl, ol = users(dirs["baseline_dummy_l_retrieval"]), users(dirs["optimized_dummy_l_retrieval"])
be, oe, re_ = users(dirs["baseline_ugm"]), users(dirs["optimized_ugm"]), users(LLM_REF)
put("tglUkur", tgl(hari))
runs = [r for t in dirs for r in users(dirs[t]).values()]
reps = summary(dirs["baseline_ugm"])["config"]["repeats"]
put("nRun", len(runs) * reps, 0)
put("nGagal", sum(r["failures"] for r in runs), 0)
put("nUlang", reps, 0)
put("durRetr", summary(dirs["baseline_ugm_retrieval"])["config"]["duration"], 0)
put("durLlm", summary(dirs["baseline_ugm"])["config"]["duration"], 0)

stg = lambda r, k: r[1]["stage_mean_ms"].get(k, 0.0)
STAGES = ("embed_query", "search_vector", "search_bm25", "fusion", "fetch_chunks", "rerank")
tot = lambda r: sum(stg(r, k) for k in STAGES)
for p, r in (("uB", bu), ("uO", ou), ("lB", bl), ("lO", ol)):
    put(f"{p}tot", tot(r), 0)
    for nm, k in (("Vek", "search_vector"), ("Bm", "search_bm25"), ("Rr", "rerank"), ("Emb", "embed_query")):
        put(f"{p}{nm}", stg(r, k))
for nm, k in (("Vek", "search_vector"), ("Bm", "search_bm25"), ("Rr", "rerank")):
    put(f"lX{nm}", stg(bl, k) / stg(ol, k))
    put(f"lP{nm}", 100 * stg(bl, k) / tot(bl), 0)
    put(f"uP{nm}", 100 * stg(bu, k) / tot(bu), 0)
put("uXRr", stg(bu, "rerank") / stg(ou, "rerank"))
put("uXtot", tot(bu) / tot(ou))
put("lXtot", tot(bl) / tot(ol))
llm_share = lambda r: 100 * (r[1]["stage_mean_ms"]["llm_decode"] + r[1]["stage_mean_ms"]["llm_prefill"]) / r[1]["stage_mean_ms"]["server_e2e"]
put("llmPct", llm_share(be), 0)

# ------------------------------------------------------------------ beban retrieval
q = lambda r, u: r[u]["qps"]
p95 = lambda r, u: r[u]["e2e_p95_ms"]
p50 = lambda r, u: r[u]["e2e_p50_ms"]
put("qLb", q(bl, 100)); put("qLo", q(ol, 100)); put("qLx", q(ol, 100) / q(bl, 100))
put("qUb", q(bu, 50)); put("qUo", q(ou, 50)); put("qUx", q(ou, 50) / q(bu, 50))
put("pLb", p95(bl, 50) / 1000); put("pLo", p95(ol, 50) / 1000, 2); put("pLx", p95(bl, 50) / p95(ol, 50))
px = [p95(bl, u) / p95(ol, u) for u in U]
put("pLxMin", min(px)); put("pLxMax", max(px))
put("pUx", p95(bu, 50) / p95(ou, 50))
put("mLb", p50(bl, 1), 0); put("mLo", p50(ol, 1), 0); put("mLx", p50(bl, 1) / p50(ol, 1))
put("mUb", p50(bu, 1), 0); put("mUo", p50(ou, 1), 0); put("mUx", p50(bu, 1) / p50(ou, 1))
put("qLsd", 100 * bl[50]["qps_std"] / q(bl, 50))


def per_run_p95(folder, u):
    out = []
    for f in sorted((RES / "loadtest" / folder / "raw").glob(f"u{u}_r*_stats.csv")):
        for row in csv.DictReader(f.open()):
            if row["Type"] == "METRIC" and row["Name"] == "e2e":
                out.append(float(row["95%"]))
    return sorted(out)


rb, ro = per_run_p95(dirs["baseline_dummy_l_retrieval"], 50), per_run_p95(dirs["optimized_dummy_l_retrieval"], 50)
assert len(rb) == len(ro) == reps, (rb, ro)
put("pRunA", rb[2] / 1000); put("pRunB", rb[1] / 1000); put("pRunC", rb[0] / 1000); put("pLxMed", st.median(rb) / st.median(ro))

# ------------------------------------------------------------------ variasi antar-sesi
SES = {"20 Nov.": ("20261120-114418_baseline_dummy_l_retrieval", None),
       "23 Nov.": ("20261123-141758_baseline_dummy_l_retrieval", "20261123-145112_optimized_dummy_l_retrieval"),
       tgl(hari).replace(" Desember 2026", " Des.").replace(" 2026", ""): (dirs["baseline_dummy_l_retrieval"], dirs["optimized_dummy_l_retrieval"])}
rows = []
for lab, (b, o) in SES.items():
    B = users(b)
    O = users(o) if o else None
    rows.append(f"{lab} & {koma(stg(B, 'search_vector'))} & {koma(stg(B, 'search_bm25'))} & {koma(q(B, 100), 2)} & "
                + (f"{koma(q(O, 100), 2)} & {koma(q(O, 100) / q(B, 100))}$\\times$ \\\\" if O else "-- & -- \\\\"))
(TAB / "sesi.tex").write_text("\n".join(rows) + "\n")
o23 = users("20261123-145112_optimized_dummy_l_retrieval")
b23 = users("20261123-141758_baseline_dummy_l_retrieval")
put("oldVek", stg(b23, "search_vector")); put("oldQx", q(o23, 100) / q(b23, 100)); put("oldVx", stg(b23, "search_vector") / stg(o23, "search_vector"))
put("optDelta", 100 * (q(ol, 100) / q(o23, 100) - 1), 0)

# ------------------------------------------------------------------ end-to-end
req = RES / "requests"
tk = {lab: token_stats(RES / "loadtest" / d, summary(d), req) for lab, d in
      (("ref", LLM_REF), ("ser", dirs["baseline_ugm"]), ("opt", dirs["optimized_ugm"]))}
E = {"ref": re_, "ser": be, "opt": oe}
rows = []
for u in U:
    t = [tk[k][u]["tok_s"] for k in ("ref", "ser", "opt")]
    tt = [E[k][u]["ttft_p50_ms"] / 1000 for k in ("ref", "ser", "opt")]
    rows.append(f"{u} & {koma(t[0])} & {koma(t[1])} & {koma(t[2])} & {koma(tt[0])} & {koma(tt[1])} & {koma(tt[2])} \\\\")
(TAB / "e2e.tex").write_text("\n".join(rows) + "\n")
put("tOll", tk["ref"][50]["tok_s"]); put("tSer", tk["ser"][50]["tok_s"]); put("tOpt", tk["opt"][50]["tok_s"])
put("tXoll", tk["opt"][50]["tok_s"] / tk["ref"][50]["tok_s"]); put("tXser", tk["opt"][50]["tok_s"] / tk["ser"][50]["tok_s"])
put("tXrt", tk["ser"][50]["tok_s"] / tk["ref"][50]["tok_s"])
put("tPeak", max(tk["opt"][u]["tok_s"] for u in U))
med = lambda k: st.median([v["tok_per_answer"] for v in tk[k].values() if v.get("tok_per_answer")])
put("ansRef", med("ref"), 0); put("ansSer", med("ser"), 0); put("ansOpt", med("opt"), 0)
put("ttOne", E["ref"][1]["ttft_p50_ms"] / 1000); put("ttOneO", E["opt"][1]["ttft_p50_ms"] / 1000)
put("eLo", min(E["opt"][u]["e2e_p50_ms"] for u in (10, 50, 100)) / 1000, 0)
put("eHi", max(E["opt"][u]["e2e_p50_ms"] for u in (10, 50, 100)) / 1000, 0)
put("ttHs", E["ser"][100]["ttft_p50_ms"] / 1000, 0); put("ttHo", E["opt"][100]["ttft_p50_ms"] / 1000, 0)
put("ansX", st.median([E["opt"][u]["qps"] / E["ser"][u]["qps"] for u in (10, 50, 100)]))

# ------------------------------------------------------------------ ablation
abl_name = re.search(r"ablation/(ablation-[\w-]+)\.md", cmp_md)[1]
abl = json.loads((RES / "ablation" / f"{abl_name}.json").read_text())
A, Au = abl["collections"]["dummy_l"], abl["collections"]["ugm"]
put("ablUsers", abl["users"], 0)
for nm, a in zip("ABCDE", A):
    put(f"abT{nm}", a["single_ms"]["total"]); put(f"abQ{nm}", a["throughput"]["qps"])
for nm, a in zip("ABCDE", Au):
    put(f"auT{nm}", a["single_ms"]["total"]); put(f"auQ{nm}", a["throughput"]["qps"])
b0 = A[0]["single_ms"]
T0 = b0["total"]
pv, pb, pr = (b0[k] / T0 for k in ("search_vector", "search_bm25", "rerank"))
put("amP", 100 * (pv + pb), 0); put("amMax", 1 / (1 - pv - pb), 2); put("amGot", T0 / A[2]["single_ms"]["total"], 2)
put("amFp", T0 / A[3]["single_ms"]["total"]); put("amAll", T0 / A[4]["single_ms"]["total"])
put("amR", 100 * pr, 0); put("amRafter", 100 * A[3]["single_ms"]["rerank"] / A[3]["single_ms"]["total"], 0)
put("sVek", b0["search_vector"] / A[2]["single_ms"]["search_vector"]); put("sBm", b0["search_bm25"] / A[2]["single_ms"]["search_bm25"])
put("batQ", 100 * (A[4]["throughput"]["qps"] / A[3]["throughput"]["qps"] - 1), 0)
put("batQu", 100 * (Au[4]["throughput"]["qps"] / Au[3]["throughput"]["qps"] - 1), 0)
put("fpU", Au[2]["single_ms"]["total"] / Au[3]["single_ms"]["total"])
put("rrUb", Au[2]["single_ms"]["rerank"], 0); put("rrUo", Au[3]["single_ms"]["rerank"], 0)
put("rrLb", A[2]["single_ms"]["rerank"], 0); put("rrLo", A[3]["single_ms"]["rerank"], 0)

# ------------------------------------------------------------------ kernel
ker = json.loads(Path(sorted(glob.glob(str(RES / "kernels" / "kernels-*.json")))[-1]).read_text())
ct = {(r["n"], r["dtype"], r["batch"]): r for r in ker["cuda_topk"]}
rows = []
for n in (10**4, 10**5, 10**6):
    for dt in ("float32", "float16"):
        r1, r16 = ct[(n, dt, 1)], ct[(n, dt, 16)]
        lab = {10**4: "$10^4$", 10**5: "$10^5$", 10**6: "$10^6$"}[n]
        rows.append(f"{lab} & {'FP32' if dt == 'float32' else 'FP16'} & {koma(r1['per_query_ms'], 3)} & {koma(r1['bandwidth_gbs'], 0)} & "
                    f"{koma(r1['speedup_vs_numpy'])} & {koma(r16['per_query_ms'], 3)} & {koma(r16['speedup_vs_numpy'])} \\\\")
(TAB / "kernel.tex").write_text("\n".join(rows) + "\n")
put("bwCopy", ker["gpu_copy_bandwidth_gbs"], 0); put("bwFpE", ct[(10**5, "float32", 1)]["bandwidth_gbs"], 0)
put("bwHalf", ct[(10**6, "float16", 1)]["bandwidth_gbs"], 0); put("bwFull", ct[(10**6, "float32", 1)]["bandwidth_gbs"], 0)
k1, k16 = ct[(10**6, "float16", 1)], ct[(10**6, "float16", 16)]
put("kOne", k1["per_query_ms"], 2); put("kSix", k16["per_query_ms"], 2); put("kX", k1["per_query_ms"] / k16["per_query_ms"])
put("kSel", k1["select_ms"], 2); put("kScore", k1["score_kernel_ms"], 2); put("kNp", k1["numpy_1thread_ms"])
put("kFpX", ct[(10**6, "float32", 1)]["per_query_ms"] / k1["per_query_ms"])
put("memFp", 1000006 * 384 * 2 / 2**20, 0); put("memFpD", 1000006 * 384 * 4 / 2**20, 0)
om = {r["threads"]: r for r in ker["bm25_omp"]["rows"]}
put("omSci", ker["bm25_omp"]["scipy_ms"]); put("omOne", om[1]["ms_per_query"]); put("omOneX", om[1]["speedup_vs_scipy"])
for nm, t in (("Dua", 2), ("Empat", 4), ("Delapan", 8), ("Enam", 16)):
    put(f"om{nm}", om[t]["speedup_vs_1thread"]); put(f"omE{nm}", 100 * om[t]["efficiency"], 0)
put("omPost", ker["bm25_omp"]["nnz"] / 1e6, 0)
cpu, gpu = ker["cpu"], ker["gpu"]
put("gpuSm", gpu["sm_count"], 0); put("cpuThr", cpu["logical_cpus"], 0); put("cpuCore", cpu["physical_cores"], 0)
prof = Path(sorted(glob.glob(str(RES / "profiling" / "profile-*.md")))[-1]).read_text()
put("profRr", 100 * float(re.search(r"5_rerank \| ([\d.]+)", prof)[1]) / float(re.search(r"waktu dinding (\d+) ms", prof)[1]), 0)
put("profSim", float(re.search(r"scores_kernel.*?\| ([\d.]+)% \|", prof)[1]))
put("profGemm", sum(float(m[1]) for line in prof.splitlines() if ("cutlass" in line or "fmha" in line)
                    for m in [re.search(r"\| ([\d.]+)% \|", line)] if m), 0)

# ------------------------------------------------------------------ build indeks
bd = latest_builds(RES, hari)
for nm, src in (("a", "raw"), ("b", "files_pdf_1000")):
    b, o = bd[("baseline", src)]["summary"], bd[("optimized", src)]["summary"]
    put(f"bd{nm}B", b["total"]["mean_ms"] / 1000); put(f"bd{nm}O", o["total"]["mean_ms"] / 1000)
    put(f"bd{nm}X", b["total"]["mean_ms"] / o["total"]["mean_ms"])
    put(f"pr{nm}B", b["ingest_wall"]["mean_ms"] / 1000); put(f"pr{nm}O", o["ingest_wall"]["mean_ms"] / 1000)
    put(f"pr{nm}X", b["ingest_wall"]["mean_ms"] / o["ingest_wall"]["mean_ms"])
    put(f"em{nm}B", b["index_embed"]["mean_ms"] / 1000); put(f"em{nm}O", o["index_embed"]["mean_ms"] / 1000)
    put(f"em{nm}X", b["index_embed"]["mean_ms"] / o["index_embed"]["mean_ms"])
    put(f"emP{nm}", 100 * o["index_embed"]["mean_ms"] / o["total"]["mean_ms"], 0)

# ------------------------------------------------------------------ korpus & kualitas
for nm, col in (("Ugm", "ugm"), ("S", "dummy_s"), ("L", "dummy_l")):
    meta = json.loads((ROOT / "data/kb" / col / "index/index_meta.json").read_text())
    put(f"n{nm}", meta["n_chunks"], 0)
    if col == "dummy_l":
        put("vocL", meta["bm25_vocab"], 0); put("nnzL", meta["bm25_nnz"] / 1e6, 0)
recs = R._recall_pair()
assert recs and recs[0]["results"] == recs[1]["results"], "Recall baseline/optimized berbeda"
rq = recs[0]
put("rcN", rq["n_questions"], 0)
put("rcTgl", tgl(min(sorted(p.stem[-15:] for p in (RES / "recall").glob(f"recall-{rq['collection']}-{m}-*.json"))[-1] for m in ("baseline", "optimized"))))
rows = []
for nm, k in (("Vektor (padat)", "vector"), ("BM25", "bm25"), ("Hibrida (RRF)", "hybrid_rrf"), ("Setelah rerank", "reranked")):
    r = rq["results"][k]
    rows.append(f"{nm} & {koma(r['recall']['1'], 3)} & {koma(r['recall']['5'], 3)} & {koma(r['recall']['10'], 3)} & {koma(r['mrr'], 3)} \\\\")
(TAB / "recall.tex").write_text("\n".join(rows) + "\n")

# ------------------------------------------------------------------ grafik
SURF, INK, INK2, GRID = "#ffffff", "#111111", "#4d4d4d", "#e3e3e3"
CB, CO, CR, CL = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
plt.rcParams.update({
    "font.family": "Liberation Serif", "font.size": 7.5, "axes.titlesize": 7.5, "axes.labelsize": 7.5,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "axes.edgecolor": "#b8b8b8",
    "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID,
    "grid.linewidth": .5, "axes.axisbelow": True, "axes.spines.top": False, "axes.spines.right": False,
    "legend.frameon": False, "lines.linewidth": 1.3, "lines.markersize": 3.6, "pdf.fonttype": 42,
    "figure.dpi": 200, "savefig.bbox": "tight", "savefig.pad_inches": .02,
})
COL = 3.45
fmt = lambda v, d=1: f"{v:,.{d}f}".replace(",", "_").replace(".", ",").replace("_", ".")


def save(fig, name):
    fig.savefig(FIG / f"{name}.pdf")
    plt.close(fig)


# profil tahap baseline
fig, ax = plt.subplots(figsize=(COL, 1.25))
rowsP = [("KB resmi\n(%s chunk)" % fmt(json.loads((ROOT / 'data/kb/ugm/index/index_meta.json').read_text())['n_chunks'], 0).replace(',', '.'), bu),
         ("Sintetis\n(10$^6$ chunk)", bl)]
parts = [("Vektor", "search_vector", CB, "white"), ("BM25", "search_bm25", CO, INK), ("Rerank", "rerank", CR, INK)]
for i, (lab, r) in enumerate(rowsP[::-1]):
    left = 0
    for nm, k, c, tc in parts:
        v = stg(r, k)
        ax.barh(i, v, left=left, color=c, height=.62, edgecolor=SURF, linewidth=.8, label=nm if i == 0 else None)
        if v > 14:
            ax.text(left + v / 2, i, fmt(v, 0), ha="center", va="center", color=tc, fontsize=6.6)
        left += v
    rest = tot(r) - left
    ax.barh(i, rest, left=left, color=CL, height=.62, edgecolor=SURF, linewidth=.8, label="Lainnya" if i == 0 else None)
    ax.text(left + rest + 2.5, i, f"{fmt(tot(r), 0)} ms", va="center", fontsize=6.8, color=INK)
ax.set_yticks(range(2), [l for l, _ in rowsP[::-1]])
ax.set_xlabel("Waktu per pertanyaan, 1 pengguna (ms)")
ax.set_xlim(0, max(tot(bu), tot(bl)) * 1.17)
ax.grid(axis="y", visible=False)
ax.legend(ncol=4, loc="lower left", bbox_to_anchor=(0, 1.0), handlelength=1, columnspacing=1)
save(fig, "profil")

# ablation
labs = ["baseline", "+CUDA", "+OpenMP", "+FP16", "+batching"]
fig, axs = plt.subplots(1, 2, figsize=(COL, 1.45))
for ax, vals, ttl, d in ((axs[0], [a["single_ms"]["total"] for a in A], "Latensi 1 permintaan (ms)", 0),
                         (axs[1], [a["throughput"]["qps"] for a in A], "Throughput jenuh (QPS)", 1)):
    bars = ax.bar(range(5), vals, color=[CB] + [CO] * 4, width=.62)
    for i, v in enumerate(vals):
        ax.text(i, v, fmt(v, d), ha="center", va="bottom", fontsize=6.4, color=INK)
    ax.set_xticks(range(5), labs, rotation=35, ha="right")
    ax.set_title(ttl, loc="left", color=INK)
    ax.grid(axis="x", visible=False)
    ax.set_ylim(0, max(vals) * 1.18)
fig.tight_layout(w_pad=1.0)
save(fig, "ablasi")

# OpenMP scaling
th = sorted(om)
fig, ax = plt.subplots(figsize=(COL, 1.55))
ax.plot([1, 8.5], [1, 8.5], ls="--", color="#999999", lw=.8)
ax.text(8.6, 8.3, "ideal", fontsize=6.6, color=INK2)
ax.plot(th, [om[t]["speedup_vs_1thread"] for t in th], color=CO, marker="o", markeredgecolor=SURF, markeredgewidth=.6)
for t in (2, 4, 8, 16):
    ax.annotate(f"{fmt(om[t]['speedup_vs_1thread'])}$\\times$ ({om[t]['efficiency'] * 100:.0f}%)", (t, om[t]["speedup_vs_1thread"]),
                xytext=(3, -10), textcoords="offset points", ha="left", fontsize=6.4, color=INK)
ax.set_xticks([1, 2, 4, 6, 8, 10, 12, 16])
ax.set_xlabel("Jumlah thread OpenMP")
ax.set_ylabel("Speedup vs 1 thread")
ax.set_ylim(0, 9)
save(fig, "omp")

# beban retrieval: QPS & p95, dua korpus
fig, axs = plt.subplots(1, 4, figsize=(7.1, 1.55))
for j, (ttl, B, O) in enumerate((("KB resmi", bu, ou), ("Sintetis 10$^6$ chunk", bl, ol))):
    for i, (met, lab, log) in enumerate((("qps", "QPS", False), ("e2e_p95_ms", "p95 (s)", True))):
        ax = axs[2 * j + i]
        for r, c, m, nm in ((B, CB, "o", "Baseline"), (O, CO, "s", "Optimized")):
            ys = [r[u][met] / (1000 if log else 1) for u in U]
            ax.plot(U, ys, color=c, marker=m, markeredgecolor=SURF, markeredgewidth=.6, label=nm)
        ax.set_xscale("log")
        ax.set_xticks(U, [str(u) for u in U])
        ax.minorticks_off()
        if log:
            ax.set_yscale("log")
            ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: fmt(v, 1 if v < 1 else 0)))
        ax.set_title(f"{ttl}: {lab}", loc="left", color=INK)
        ax.set_xlabel("Pengguna konkuren")
axs[0].legend(loc="upper left")
fig.tight_layout(w_pad=.8)
save(fig, "beban")

# token/s end-to-end
fig, ax = plt.subplots(figsize=(COL, 1.55))
for k, c, m, nm in (("ref", CR, "^", "Ollama bawaan"), ("ser", CB, "o", "llama-server, serial"), ("opt", CO, "s", "llama-server, 4 slot")):
    ax.plot(U, [tk[k][u]["tok_s"] for u in U], color=c, marker=m, markeredgecolor=SURF, markeredgewidth=.6, label=nm)
ax.set_xscale("log"); ax.set_xticks(U, [str(u) for u in U]); ax.minorticks_off()
ax.set_ylim(0, 38); ax.set_xlabel("Pengguna konkuren"); ax.set_ylabel("Token per detik (sistem)")
ax.legend(loc="center right", bbox_to_anchor=(1.0, .62))
save(fig, "token")

(HERE / "angka.tex").write_text("% DIBANGKITKAN oleh buat_data.py dari results/ -- jangan diedit tangan\n"
                                + "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(M.items())) + "\n")
print(len(M), "angka,", len(list(TAB.glob("*.tex"))), "tabel,", len(list(FIG.glob("*.pdf"))), "grafik")
