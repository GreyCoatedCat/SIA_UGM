"""Bangkitkan angka (data.tex) dan grafik TikZ (grafik/*.tex) presentasi langsung dari berkas di results/.

    ../../.venv/bin/python buat_data.py
Tidak ada angka hasil pengukuran yang diketik tangan di presentasi.tex.
"""
import glob
import json
import math
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))
from ui import results as R  # noqa: E402  (pembaca comparison.md yang sama dengan halaman 04)

RES, OUT = ROOT / "results", HERE / "grafik"
OUT.mkdir(exist_ok=True)
M: dict[str, str] = {}


def koma(v, d=1):
    s = f"{v:,.{d}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def put(name, v, d=1):
    assert re.fullmatch(r"[A-Za-z]+", name), name
    M[name] = v if isinstance(v, str) else koma(v, d)


def load(tag):
    f = sorted(glob.glob(str(RES / "loadtest" / f"2*_{tag}" / "summary.json")))[-1]
    return {int(r["users"]): r for r in json.loads(Path(f).read_text())["summary"]}, Path(f).parent.name


cmp_md = (RES / "comparison.md").read_text()
secs = R.sections(cmp_md)
BLN = "Januari Februari Maret April Mei Juni Juli Agustus September Oktober November Desember".split()
tgl = lambda s: f"{int(s[6:8])} {BLN[int(s[4:6]) - 1]} {s[:4]}"
put("tglUkur", tgl(re.search(r"— (\d{4}-\d{2}-\d{2})", cmp_md)[1].replace("-", "")))
# folder yang benar-benar dirujuk laporan, bukan sekadar yang terbaru
dirs = dict(re.findall(r"`(\d{8}-\d{6})_((?:baseline|optimized)_\w+)`", cmp_md)[i][::-1] for i in range(4))


def ref(tag):
    f = RES / "loadtest" / f"{dirs[tag]}_{tag}" / "summary.json"
    return {int(r["users"]): r for r in json.loads(f.read_text())["summary"]}



hari = dirs["baseline_ugm_retrieval"][:8]  # end-to-end sesi yang sama tidak disebut dengan nama folder di laporan
for tag in ("baseline_ugm", "optimized_ugm"):
    dirs[tag] = sorted(Path(x).name for x in glob.glob(str(RES / "loadtest" / f"{hari}-*_{tag}")))[-1][:15]
runs = [r for t in dirs for r in ref(t).values()]
rep_n = json.loads((RES / "loadtest" / f"{dirs['baseline_ugm']}_baseline_ugm" / "summary.json").read_text())["config"]["repeats"]
put("nRun", len(runs) * rep_n, 0); put("nGagal", sum(r["failures"] for r in runs), 0)
bu, ou = ref("baseline_ugm_retrieval"), ref("optimized_ugm_retrieval")
bl, ol = ref("baseline_dummy_l_retrieval"), ref("optimized_dummy_l_retrieval")
abl = json.loads((RES / "ablation" / (re.search(r"ablation/(ablation-[\w-]+)\.md", cmp_md)[1] + ".json")).read_text())["collections"]
ker = json.loads(Path(sorted(glob.glob(str(RES / "kernels" / "kernels-*.json")))[-1]).read_text())

# ------------------------------------------------------------------ angka
U = (1, 10, 50, 100)
st = lambda r, k: r[1]["stage_mean_ms"].get(k, 0.0)
for nm, k in (("Vek", "search_vector"), ("Bm", "search_bm25"), ("Rr", "rerank"), ("Emb", "embed_query"), ("Fetch", "fetch_chunks")):
    put(f"lB{nm}", st(bl, k)); put(f"lO{nm}", st(ol, k)); put(f"uB{nm}", st(bu, k)); put(f"uO{nm}", st(ou, k))
    if st(ol, k): put(f"lX{nm}", st(bl, k) / st(ol, k))
tot = lambda r: sum(v for k, v in r[1]["stage_mean_ms"].items() if k not in ("server_e2e", "queue_retrieval"))
put("lBtot", tot(bl), 0); put("lOtot", tot(ol), 0); put("uBtot", tot(bu), 0); put("uOtot", tot(ou), 0)
put("uRrPct", 100 * st(bu, "rerank") / tot(bu), 0)
for nm, k in (("Vek", "search_vector"), ("Bm", "search_bm25"), ("Rr", "rerank")):
    put(f"l{nm}Pct", 100 * st(bl, k) / tot(bl), 0)
put("qLb", bl[100]["qps"]); put("qLo", ol[100]["qps"]); put("qLx", ol[100]["qps"] / bl[100]["qps"])
put("qUb", bu[50]["qps"]); put("qUo", ou[50]["qps"]); put("qUx", ou[50]["qps"] / bu[50]["qps"])
put("pLb", bl[50]["e2e_p95_ms"] / 1000); put("pLo", ol[50]["e2e_p95_ms"] / 1000, 2)
px = {u: bl[u]["e2e_p95_ms"] / ol[u]["e2e_p95_ms"] for u in U}
put("pLx", px[50]); put("pLxMin", min(px.values())); put("pLxMax", max(px.values()))
put("pUx", bu[50]["e2e_p95_ms"] / ou[50]["e2e_p95_ms"])
# p95 per run (baseline 50 pengguna) -> median, karena satu run menyimpang
import csv  # noqa: E402


def per_run(tag, u):
    out = []
    for f in sorted((RES / "loadtest" / f"{dirs[tag]}_{tag}" / "raw").glob(f"u{u}_r*_stats.csv")):
        for row in csv.DictReader(f.open()):
            if row["Name"].split("/")[-1] == "e2e" and "METRIC" in (row["Type"] + row["Name"]):
                out.append(float(row["95%"]))
    return out


rb, ro = sorted(per_run("baseline_dummy_l_retrieval", 50)), sorted(per_run("optimized_dummy_l_retrieval", 50))
assert len(rb) == len(ro) == 3, (rb, ro)
put("pRunMax", rb[2] / 1000); put("pRunMed", rb[1] / 1000); put("pRunMin", rb[0] / 1000); put("pLxMed", rb[1] / ro[1])
sl = {u: bl[u]["e2e_p50_ms"] / ol[u]["e2e_p50_ms"] for u in U}
put("mLb", bl[1]["e2e_p50_ms"], 0); put("mLo", ol[1]["e2e_p50_ms"], 0); put("mLx", sl[1])
put("mUb", bu[1]["e2e_p50_ms"], 0); put("mUo", ou[1]["e2e_p50_ms"], 0); put("mUx", bu[1]["e2e_p50_ms"] / ou[1]["e2e_p50_ms"])

te = R.tables(R.find_section(secs, "End-to-end"))
tok = {int(r[0]): [R.num(c) for c in r[1:4]] for r in te[0][1:]}
put("tOll", tok[50][0]); put("tSer", tok[50][1]); put("tOpt", tok[50][2])
put("tXoll", tok[50][2] / tok[50][0]); put("tXser", tok[50][2] / tok[50][1])
ttft = {int(r[0]): r[1:4] for r in te[2][1:]}
put("ttOll", R.num(ttft[1][0])); put("ttOpt", R.num(ttft[1][2]))
put("ttOllH", R.num(ttft[100][0]), 0); put("ttSerH", R.num(ttft[100][1]), 0); put("ttOptH", R.num(ttft[100][2]), 0)
e2e50 = {i: [R.num(x) for x in re.findall(r"[\d.]+", ttft[u][i])][1] for u in (50,) for i in range(3)}
put("eOptLo", min(float(re.findall(r"[\d.]+", ttft[u][2])[1]) for u in (10, 50, 100)), 0)
put("eOptHi", max(float(re.findall(r"[\d.]+", ttft[u][2])[1]) for u in (10, 50, 100)), 0)
eb = ref("baseline_ugm")
s1 = eb[1]["stage_mean_ms"]
put("llmPct", 100 * (s1["llm_decode"] + s1["llm_prefill"]) / s1["server_e2e"], 0)

tb = R.tables(R.find_section(secs, "build"))[0][1:]
for nm, r in (("a", tb[0]), ("b", tb[1])):
    put(f"bd{nm}B", R.num(r[1])); put(f"bd{nm}O", R.num(r[2])); put(f"bd{nm}X", R.num(r[3]))
    p = [float(x) for x in re.findall(r"[\d.]+", r[4])]; e = [float(x) for x in re.findall(r"[\d.]+", r[5])]
    put(f"pr{nm}B", p[0]); put(f"pr{nm}O", p[1]); put(f"pr{nm}X", p[0] / p[1]); put(f"em{nm}B", e[0]); put(f"em{nm}O", e[1]); put(f"em{nm}X", e[0] / e[1])

A, Au = abl["dummy_l"], abl["ugm"]
for nm, a in zip("ABCDE", A):
    put(f"abT{nm}", a["single_ms"]["total"], 0); put(f"abQ{nm}", a["throughput"]["qps"])
base = A[0]["single_ms"]; T = base["total"]
pv, pb, pr = (base[k] / T for k in ("search_vector", "search_bm25", "rerank"))
put("amV", 100 * pv, 0); put("amB", 100 * pb, 0); put("amR", 100 * pr, 0); put("amVB", 100 * (pv + pb), 0)
put("amMax", 1 / (1 - pv - pb), 2); put("amGot", T / A[2]["single_ms"]["total"], 2); put("amAll", T / A[4]["single_ms"]["total"]); put("amFp", T / A[3]["single_ms"]["total"])
put("sVek", base["search_vector"] / A[2]["single_ms"]["search_vector"]); put("sBm", base["search_bm25"] / A[2]["single_ms"]["search_bm25"])
put("amRafter", 100 * A[3]["single_ms"]["rerank"] / A[3]["single_ms"]["total"], 0)
put("batQ", 100 * (A[4]["throughput"]["qps"] / A[3]["throughput"]["qps"] - 1), 0)
put("rrUb", Au[2]["single_ms"]["rerank"], 0); put("rrUo", Au[3]["single_ms"]["rerank"], 0); put("rrUx", Au[2]["single_ms"]["rerank"] / Au[3]["single_ms"]["rerank"])
put("rrLb", A[2]["single_ms"]["rerank"], 0); put("rrLo", A[3]["single_ms"]["rerank"], 0); put("rrLx", A[2]["single_ms"]["rerank"] / A[3]["single_ms"]["rerank"])

ct = {(r["n"], r["dtype"], r["batch"]): r for r in ker["cuda_topk"]}
k1, k4, k16 = (ct[(10**6, "float16", m)] for m in (1, 4, 16))
put("kOne", k1["per_query_ms"], 2); put("kFour", k4["per_query_ms"], 2); put("kSix", k16["per_query_ms"], 2); put("kX", k1["per_query_ms"] / k16["per_query_ms"])
put("kNp", k1["numpy_1thread_ms"]); put("kNpX", k1["speedup_vs_numpy"]); put("kNpXb", k16["speedup_vs_numpy"], 0)
put("kSel", k1["select_ms"], 2); put("kScore", k1["score_kernel_ms"], 2); put("kFpX", ct[(10**6, "float32", 1)]["per_query_ms"] / k1["per_query_ms"])
put("bwFp", ct[(10**5, "float32", 1)]["bandwidth_gbs"], 0); put("bwHalf", k1["bandwidth_gbs"], 0); put("bwCopy", ker["gpu_copy_bandwidth_gbs"], 0)
put("memFp", 1000006 * 384 * 2 / 2**20, 0); put("memFpD", 1000006 * 384 * 4 / 2**20, 0)
om = {r["threads"]: r for r in ker["bm25_omp"]["rows"]}
put("omSci", ker["bm25_omp"]["scipy_ms"]); put("omOne", om[1]["ms_per_query"]); put("omOneX", om[1]["speedup_vs_scipy"])
for nm, t in (("Dua", 2), ("Empat", 4), ("Delapan", 8), ("Enam", 16)):
    put(f"om{nm}", om[t]["speedup_vs_1thread"]); put(f"omE{nm}", 100 * om[t]["efficiency"], 0)
put("omPost", ker["bm25_omp"]["nnz"] / 1e6, 0)
idx = json.loads((ROOT / "data/kb/ugm/index/index_meta.json").read_text())
put("nUgm", idx["n_chunks"], 0)
recs = R._recall_pair()
rq = recs[0]
put("rcN", rq["n_questions"], 0); put("rcCol", rq["collection"].replace("_", r"\_"))
for nm, k in (("Vek", "vector"), ("Bm", "bm25"), ("Hyb", "hybrid_rrf"), ("Rr", "reranked")):
    for i, d in enumerate(recs):
        put(f"rc{nm}{'BO'[i]}", d["results"][k]["recall"]["1"], 3); put(f"rf{nm}{'BO'[i]}", d["results"][k]["recall"]["5"], 3); put(f"rm{nm}{'BO'[i]}", d["results"][k]["mrr"], 3)
put("rcChunk", rq["n_chunks"], 0)
put("rcTgl", tgl(min(sorted(p.stem[-15:] for p in (RES / "recall").glob(f"recall-{rq['collection']}-{m}-*.json"))[-1] for m in ("baseline", "optimized"))))
put("vocL", json.loads((ROOT / "data/kb/dummy_l/index/index_meta.json").read_text())["bm25_vocab"], 0)
old = {t: json.loads((RES / "loadtest" / d / "summary.json").read_text())["summary"] for t, d in (("b", "20261123-141758_baseline_dummy_l_retrieval"), ("o", "20261123-145112_optimized_dummy_l_retrieval"))}
pick = lambda t, u: next(r for r in old[t] if int(r["users"]) == u)
put("oldVek", pick("b", 1)["stage_mean_ms"]["search_vector"], 0); put("oldQx", pick("o", 100)["qps"] / pick("b", 100)["qps"])
prof = Path(sorted(glob.glob(str(RES / "profiling" / "profile-*.md")))[-1]).read_text()
put("profRr", 100 * float(re.search(r"5_rerank \| ([\d.]+)", prof)[1]) / float(re.search(r"waktu dinding (\d+) ms", prof)[1]), 0)
put("profSim", float(re.search(r"scores_kernel.*?\| ([\d.]+)% \|", prof)[1]))
assert recs[0]["results"] == recs[1]["results"], "Recall baseline/optimized berbeda: perbarui slide kualitas"

# ------------------------------------------------------------------ grafik
def w(name, body):
    (OUT / f"{name}.tex").write_text("\\begin{tikzpicture}[x=1cm,y=1cm]\n" + "\n".join(body) + "\n\\end{tikzpicture}\n")


def legend(items, x, y, gap=0.0):
    out, cx = [], x
    for color, label in items:
        out.append(f"\\fill[{color}]({cx:.2f},{y:.2f})rectangle++(.22,.22);\\node[lbl,anchor=west]at({cx + .24:.2f},{y + .11:.2f}){{{label}}};")
        cx += .66 + len(label) * .116 + gap
    return out


def vbars(name, labels, vals, colors, W, H, fmt, ymax=None, title=""):
    ymax, n = ymax or max(vals) * 1.14, len(vals)
    step = W / n; bw = min(.62, step * .58); b = []
    if title: b.append(f"\\node[font=\\scriptsize\\bfseries,text=ink,anchor=south west,inner sep=0]at(0,{H + .28:.2f}){{{title}}};")
    b.append(f"\\draw[garis](0,0)--({W:.2f},0);")
    for i, (l, v, c) in enumerate(zip(labels, vals, colors)):
        x = step * (i + .5); h = H * v / ymax
        b.append(f"\\fill[{c},rounded corners=.5mm]({x - bw / 2:.2f},0)rectangle({x + bw / 2:.2f},{h:.3f});\\fill[{c}]({x - bw / 2:.2f},0)rectangle({x + bw / 2:.2f},{min(h, .12):.3f});")
        b.append(f"\\node[lbl,anchor=south]at({x:.2f},{h:.3f}){{{fmt(v)}}};\\node[lbl,anchor=north,align=center,text width={step * 10:.1f}mm,font=\\fontsize{{6.4}}{{7.4}}\\selectfont]at({x:.2f},-.06){{{l}}};")
    w(name, b)


def stacked(name, rows, series, W, rowh, scale, unit, fmt, minlab, lx=0):
    """rows=[(label, [nilai...])]; batang horizontal bertumpuk, celah 2px antarsegmen, label langsung bila muat."""
    b = []; y = 0
    for lab, vals in rows:
        b.append(f"\\node[lbl,anchor=east,align=right]at(-.1,{y + rowh / 2:.2f}){{{lab}}};"); x = 0
        for (sn, c, tc), v in zip(series, vals):
            wd = v * scale
            if wd > .03:
                b.append(f"\\fill[{c}]({x:.3f},{y:.2f})rectangle({x + wd - .03:.3f},{y + rowh:.2f});")
                if wd > minlab: b.append(f"\\node[font=\\scriptsize\\bfseries,text={tc},inner sep=0]at({x + wd / 2 - .015:.3f},{y + rowh / 2:.2f}){{{fmt(v)}}};")
            x += wd
        b.append(f"\\node[lbl,anchor=west,font=\\scriptsize\\bfseries]at({x + .05:.2f},{y + rowh / 2:.2f}){{{fmt(sum(vals))} {unit}}};"); y -= rowh + .28
    b += legend([(c, sn) for sn, c, _ in series], lx, rowh + .22)
    w(name, b)


def lines(name, series, W, H, ymax, ticks, fmt, title, logy=False, ymin=None, xs=U, xlab="Pengguna konkuren", ylab=lambda v: v, endgap=.1):
    lx = lambda u: W * math.log10(u) / math.log10(max(xs))
    ly = (lambda v: H * (math.log10(v) - math.log10(ymin)) / (math.log10(ymax) - math.log10(ymin))) if logy else (lambda v: H * v / ymax)
    b = [f"\\node[font=\\scriptsize\\bfseries,text=ink,anchor=south west,inner sep=0]at(-.5,{H + .25:.2f}){{{title}}};"]
    for t in ticks: b.append(f"\\draw[garis,line width=.3pt](0,{ly(t):.2f})--({W:.2f},{ly(t):.2f});\\node[ket,anchor=east]at(-.02,{ly(t):.2f}){{{fmt(t)}}};")
    for u in xs: b.append(f"\\node[ket,anchor=north]at({lx(u):.2f},-.04){{{u}}};")
    b.append(f"\\node[ket,anchor=north]at({W / 2:.2f},-.34){{{xlab}}};")
    for nm, c, vals, lab, dy in series:
        pts = [(lx(u), ly(v)) for u, v in zip(xs, vals)]
        b.append(f"\\draw[{c},line width=1.1pt]" + "--".join(f"({x:.2f},{y:.2f})" for x, y in pts) + ";")
        for x, y in pts: b.append(f"\\fill[white]({x:.2f},{y:.2f})circle(.085);\\fill[{c}]({x:.2f},{y:.2f})circle(.06);")
        b.append(f"\\node[lbl,anchor=west,align=left]at({pts[-1][0] + endgap:.2f},{pts[-1][1] + dy:.2f}){{{lab}}};")
    w(name, b)


SER = [("Pencarian vektor", "cBase", "white"), ("BM25", "cOpt", "ink"), ("Rerank", "cRef", "ink"), ("Embedding + lain-lain", "cLain", "ink")]
seg = lambda r: [st(r, "search_vector"), st(r, "search_bm25"), st(r, "rerank"), tot(r) - sum(st(r, k) for k in ("search_vector", "search_bm25", "rerank"))]
stacked("profil", [(r"KB resmi\\(\nUgm{} chunk)", seg(bu)), (r"Korpus sintetis\\($10^6$ chunk)", seg(bl))], SER, 10, .78, 9.4 / max(tot(bl), tot(bu)), "ms", lambda v: koma(v, 0), .42)
stacked("sesudah", [(r"Baseline", seg(bl)), (r"Optimized", seg(ol))], SER, 10, .58, 9.6 / tot(bl), "ms", lambda v: koma(v, 0), .42)
steps = ["baseline", "+ CUDA top-k", "+ BM25 OpenMP", "+ FP16", "+ batching"]
cols = ["cBase"] + ["cOpt"] * 4
vbars("abl_lat", steps, [a["single_ms"]["total"] for a in A], cols, 6.4, 2.75, lambda v: koma(v, 0), title="Latensi 1 permintaan (ms)")
vbars("abl_qps", steps, [a["throughput"]["qps"] for a in A], cols, 6.4, 2.75, lambda v: koma(v), title="Throughput jenuh, 32 klien (QPS)")
vbars("batch", ["NumPy\\\\1 thread", "CUDA\\\\m = 1", "CUDA\\\\m = 4", "CUDA\\\\m = 16"], [k1["numpy_1thread_ms"], k1["per_query_ms"], k4["per_query_ms"], k16["per_query_ms"]], ["cBase"] + ["cOpt"] * 3, 5.6, 2.9, lambda v: koma(v, 1 if v > 9 else 2), title="Waktu per kueri (ms), $10^6$ vektor")
vbars("rerank", ["KB resmi\\\\FP32", "KB resmi\\\\FP16", "$10^6$\\\\FP32", "$10^6$\\\\FP16"], [Au[2]["single_ms"]["rerank"], Au[3]["single_ms"]["rerank"], A[2]["single_ms"]["rerank"], A[3]["single_ms"]["rerank"]], ["cBase", "cOpt"] * 2, 5.2, 2.8, lambda v: koma(v, 0), title="Waktu rerank 20 kandidat (ms)")
q = lambda r: [r[u]["qps"] for u in U]; p95 = lambda r: [r[u]["e2e_p95_ms"] / 1000 for u in U]
lines("beban_qps", [("b", "cBase", q(bl), "Baseline", 0), ("o", "cOpt", q(ol), "Optimized", 0)], 4.6, 2.9, 30, (0, 10, 20, 30), lambda t: f"{t}", "Throughput (kueri per detik)")
lines("beban_p", [("b", "cBase", p95(bl), "Baseline", 0), ("o", "cOpt", p95(ol), "Optimized", 0)], 4.6, 2.9, 30, (.1, 1, 10), lambda t: koma(t, 1 if t < 1 else 0) + " s", "Latensi p95 (skala log)", logy=True, ymin=.05)
lines("token", [("r", "cRef", [tok[u][0] for u in U], "Ollama (20 Nov)", -.22), ("b", "cBase", [tok[u][1] for u in U], "llama-server,\\\\serial", .2), ("o", "cOpt", [tok[u][2] for u in U], "Optimized, 4 slot", 0)], 4.5, 2.9, 36, (0, 12, 24, 36), lambda t: f"{t}", "Token jawaban per detik (sistem)")
th = sorted(om)
bb = []; W, H = 5.3, 2.9; lx = lambda t: W * t / 16; ly = lambda v: H * v / 9
for t in (0, 2, 4, 6, 8): bb.append(f"\\draw[garis,line width=.3pt](0,{ly(t):.2f})--({W},{ly(t):.2f});\\node[ket,anchor=east]at(-.02,{ly(t):.2f}){{{t}×}};")
for t in (1, 2, 4, 8, 16): bb.append(f"\\node[ket,anchor=north]at({lx(t):.2f},-.04){{{t}}};")
bb.append(f"\\node[ket,anchor=north]at({W / 2},-.34){{Thread OpenMP}};\\node[font=\\scriptsize\\bfseries,text=ink,anchor=south west,inner sep=0]at(-.5,{H + .25:.2f}){{Speedup terhadap 1 thread}};")
bb.append(f"\\draw[muted,dashed]({lx(1):.2f},{ly(1):.2f})--({lx(8.6):.2f},{ly(8.6):.2f});\\node[ket,anchor=west]at({lx(8.7):.2f},{ly(8.4):.2f}){{ideal}};")
bb.append("\\draw[cOpt,line width=1.1pt]" + "--".join(f"({lx(t):.2f},{ly(om[t]['speedup_vs_1thread']):.2f})" for t in th) + ";")
for t in th: bb.append(f"\\fill[white]({lx(t):.2f},{ly(om[t]['speedup_vs_1thread']):.2f})circle(.085);\\fill[cOpt]({lx(t):.2f},{ly(om[t]['speedup_vs_1thread']):.2f})circle(.06);")
for t in (2, 4, 8, 16): bb.append(f"\\node[lbl,anchor=north west]at({lx(t) - .05:.2f},{ly(om[t]['speedup_vs_1thread']) - .05:.2f}){{{koma(om[t]['speedup_vs_1thread'])}×}};")
w("omp", bb)
bd = []
for r in tb:
    p = [float(x) for x in re.findall(r"[\d.]+", r[4])]; e = [float(x) for x in re.findall(r"[\d.]+", r[5])]; t = [R.num(r[1]), R.num(r[2])]
    nm = r[0].replace("dokumen resmi", "dok. resmi").replace("PDF sintetis", "PDF")
    for i, md in enumerate(("baseline", "optimized")): bd.append((f"{nm}, {md}", [p[i], e[i], max(0, t[i] - p[i] - e[i])]))
stacked("build", bd, [("Parsing + chunking", "cBase", "white"), ("Embedding", "cOpt", "ink"), ("BM25 + simpan", "cRef", "ink")], 8, .4, 3.0 / max(sum(v) for _, v in bd), "s", lambda v: koma(v), .55, lx=-2.6)

# ------------------------------------------------------------------ versi awam
def pair(name, before, after, W=4.0, fmt=lambda v: koma(v)):
    """Dua batang horizontal sebelum/sesudah, panjang sebanding dengan waktunya."""
    b = []
    for y, lab, v, c in ((.68, "Sebelum", before, "cBase"), (0, "Sesudah", after, "cOpt")):
        wd = max(.06, W * v / before)
        b.append(f"\\node[anchor=east,font=\\small,text=ink,inner sep=0]at(-.15,{y + .24}){{{lab}}};\\fill[{c}](0,{y})rectangle({wd:.3f},{y + .48});\\node[anchor=west,font=\\small\\bfseries,text=ink,inner sep=0]at({wd + .12:.3f},{y + .24}){{{fmt(v)} ms}};")
    w(name, b)


pair("awam_vektor", st(bl, "search_vector"), st(ol, "search_vector"))
pair("awam_bm", st(bl, "search_bm25"), st(ol, "search_bm25"))
pair("awam_rerank", Au[2]["single_ms"]["rerank"], Au[3]["single_ms"]["rerank"], W=3.2, fmt=lambda v: koma(v, 0))
AW = [("Cari makna", "cBase", "white"), ("Cari kata kunci", "cOpt", "ink"), ("Urutkan ulang", "cRef", "ink"), ("Lainnya", "cLain", "ink")]
stacked("awam_profil", [("Dokumen resmi\\\\(\\nUgm{} potongan)", seg(bu)), ("Data uji besar\\\\(1 juta potongan)", seg(bl))], AW, 10, .78, 9.4 / max(tot(bl), tot(bu)), "ms", lambda v: koma(v, 0), .42)
vbars("awam_abl", ["awal", "+ GPU\\\\(CUDA)", "+ banyak core\\\\(OpenMP)", "+ angka\\\\ringkas (FP16)"], [x["single_ms"]["total"] for x in A[:4]], ["cBase"] + ["cOpt"] * 3, 8.2, 2.7, lambda v: koma(v, 0) + " ms", title="Waktu mencari untuk satu pertanyaan, 1 juta potongan teks")
put("abTot", A[0]["single_ms"]["total"], 0); put("rrShare", 100 * base["rerank"] / T, 0)

(HERE / "data.tex").write_text("% DIBANGKITKAN oleh buat_data.py dari results/ -- jangan diedit tangan\n" + "\n".join(f"\\newcommand{{\\{k}}}{{{v}}}" for k, v in sorted(M.items())) + "\n")
# skala nyata untuk diagram garis waktu
bT, oT = [st(bl, k) for k in ("embed_query", "search_vector", "search_bm25", "fetch_chunks", "rerank")], [st(ol, k) for k in ("embed_query", "search_vector", "search_bm25", "fetch_chunks", "rerank")]
f = 11.6 / sum(bT); b = []; y = 1.62
b.append(f"\\node[lbl,anchor=east]at(-.1,{y + .28}){{\\bfseries Baseline}};"); x = 0
for (nm, c), v in zip((("embed", "gpu"), ("vektor (CPU)", "cpu"), ("BM25 (CPU)", "cpu"), ("", "kotak"), ("rerank (GPU, FP32)", "gpu")), bT):
    b.append(f"\\draw[fill={'cpuT' if c == 'cpu' else 'gpuT' if c == 'gpu' else 'mist'},draw={'cBase!60' if c == 'cpu' else 'cRef!70' if c == 'gpu' else 'garis'}]({x:.2f},{y})rectangle({x + v * f:.2f},{y + .56});")
    if v * f > 2.3: b.append(f"\\node[lbl]at({x + v * f / 2:.2f},{y + .28}){{{nm} {koma(v, 0)} ms}};")
    elif nm: b.append(f"\\node[ket,anchor=south,inner sep=0]at({x + v * f / 2:.2f},{y + .6}){{{nm} {koma(v, 0)}}};")
    x += v * f
b.append(f"\\node[lbl,anchor=east]at(-.1,.28){{\\bfseries Optimized}};"); x = 0
e, v, m, ft, r = oT
b.append(f"\\draw[fill=gpuT,draw=cRef!70](0,0)rectangle({e * f:.2f},.56);\\node[ket,anchor=south,inner sep=0]at({e * f / 2:.2f},.6){{embed {koma(e, 0)}}};"); x = e * f; q2 = max(v, m) * f
b.append(f"\\draw[fill=gpuT,draw=cRef!70]({x:.2f},.28)rectangle({x + v * f:.2f},.56);\\draw[fill=cpuT,draw=cBase!60]({x:.2f},0)rectangle({x + m * f:.2f},.28);\\node[ket,anchor=north west,inner sep=0]at({x - .05:.2f},-.06){{vektor (GPU) {koma(v)} $\\parallel$ BM25 (CPU) {koma(m)}}};"); x += q2 + ft * f
b.append(f"\\draw[fill=gpuT,draw=cRef!70]({x:.2f},0)rectangle({x + r * f:.2f},.56);\\node[lbl,anchor=west]at({x + r * f + .06:.2f},.28){{rerank (GPU, FP16) {koma(r, 0)} ms}};")
w("overlap", b)
print(len(M), "angka,", len(list(OUT.glob("*.tex"))), "grafik")
