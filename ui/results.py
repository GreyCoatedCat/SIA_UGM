"""Data untuk halaman "Hasil Speedup": ringkasan pengukuran sebelum (baseline) vs sesudah optimasi.

Semua angka dibaca dari berkas hasil di results/ (dibuat oleh loadtest/run_compare.sh, tools.compare,
tools.ablation, tools.bench_kernels, tools.eval_recall, tools.plots), sehingga halaman ikut berubah bila
pengukuran diulang. Bagian yang berkasnya belum ada dilewati.
"""

from __future__ import annotations

import json
import re
from pathlib import Path

from rag.config import ROOT, load_config

RESULTS = ROOT / "results"
FIGURES = RESULTS / "figures"


def _read(path: Path | None) -> str:
    try:
        return path.read_text(encoding="utf-8") if path else ""
    except OSError:
        return ""


def _latest(pattern: str) -> Path | None:
    files = sorted(RESULTS.glob(pattern))
    return files[-1] if files else None


def sections(md: str) -> dict[str, str]:
    """Pecah markdown per judul '## ' -> {judul: isi}."""
    out: dict[str, str] = {}
    title, buf = None, []
    for line in md.splitlines():
        if line.startswith("## "):
            if title is not None:
                out[title] = "\n".join(buf).strip()
            title, buf = line[3:].strip(), []
        elif title is not None:
            buf.append(line)
    if title is not None:
        out[title] = "\n".join(buf).strip()
    return out


def find_section(secs: dict[str, str], *keywords: str) -> str:
    for title, body in secs.items():
        if all(k.lower() in title.lower() for k in keywords):
            return body
    return ""


def tables(body: str) -> list[list[list[str]]]:
    """Semua tabel markdown di sebuah bagian; tiap tabel = [header, baris...] (baris pemisah dibuang)."""
    out, cur = [], []
    for line in body.splitlines() + [""]:
        s = line.strip()
        if s.startswith("|") and s.endswith("|"):
            cells = [c.strip() for c in s.strip("|").split("|")]
            if not all(re.fullmatch(r":?-{3,}:?", c) for c in cells):
                cur.append(cells)
        elif cur:
            out.append(cur)
            cur = []
    return out


def num(cell: str) -> float | None:
    """'1,733' -> 1733.0, '6.8×' -> 6.8, '**129.3 ms**' -> 129.3."""
    m = re.search(r"-?\d[\d,]*(?:\.\d+)?", cell.replace("*", ""))
    return float(m.group(0).replace(",", "")) if m else None


def find_title(secs: dict[str, str], *keywords: str) -> str:
    """Judul bagian tanpa awalan ('Retrieval saja — X' -> 'X')."""
    for title in secs:
        if all(k.lower() in title.lower() for k in keywords):
            return title.split("—", 1)[-1].strip()
    return ""


def _id(v: float, digits: int = 1) -> str:
    """Format angka gaya Indonesia: 1.234,5."""
    s = f"{v:,.{digits}f}"
    return s.replace(",", "_").replace(".", ",").replace("_", ".")


def _secs(ms: float) -> str:
    return f"{_id(ms / 1000, 1 if ms >= 1000 else 2)} s"


def _col(header: list[str], *keywords: str) -> int | None:
    for i, h in enumerate(header):
        if all(k.lower() in h.lower() for k in keywords):
            return i
    return None


REF_USERS = 50  # tingkat pengguna yang dipakai kartu ringkasan (target skenario di proposal)


def _ratio(row: list[str], idx: int | None, fallback: float) -> float:
    """Pakai kolom percepatan yang sudah tertulis di tabel (dihitung dari angka tak dibulatkan) bila ada."""
    if idx is not None and idx < len(row) and "×" in row[idx]:
        v = num(row[idx])
        if v:
            return v
    return fallback


# ---------------------------------------------------------------------- ringkasan angka utama
def headline_cards(comparison_md: str, kernels: dict | None = None) -> list[dict]:
    """Kartu angka besar: percepatan, nilai sebelum -> sesudah, dan pembandingnya."""
    secs = sections(comparison_md)
    cards: list[dict] = []

    big = find_section(secs, "10⁶") or find_section(secs, "sintetis")
    big_name = (find_title(secs, "10⁶") or find_title(secs, "sintetis")).removeprefix("Korpus ")
    omp = ((kernels or {}).get("bm25_omp") or {}).get("rows") or []
    bm25_note = "C++ OpenMP vs SciPy"
    if omp:
        used = ((load_config().get("modes") or {}).get("optimized") or {}).get("bm25_threads")
        one = min(omp, key=lambda x: x["threads"])
        top = next((x for x in omp if x["threads"] == used), max(omp, key=lambda x: x["threads"]))
        bm25_note += (f" (C++ 1 thread saja {_id(one['speedup_vs_scipy'])}×; scaling {top['threads']} thread "
                      f"{_id(top['speedup_vs_1thread'])}×)")
    tb = tables(big)
    if tb:
        h, rows = tb[0][0], tb[0][1:]
        u, qb, qo = _col(h, "Pengguna"), _col(h, "QPS baseline"), _col(h, "QPS optimized")
        pb, po = _col(h, "p95 baseline"), _col(h, "p95 optimized")
        tx, px = _col(h, "Throughput"), _col(h, "p95 lebih cepat")
        if None not in (u, qb, qo) and rows:
            r = max(rows, key=lambda r: num(r[u]) or 0)
            b, o = num(r[qb]), num(r[qo])
            if b and o:
                cards.append({"value": _ratio(r, tx, o / b), "label": "Throughput retrieval",
                              "detail": f"{_id(b, 1)} → {_id(o, 1)} kueri/detik · {r[u]} pengguna · {big_name}"})
        if None not in (u, pb, po) and rows:
            ratios = [(_ratio(r, px, (num(r[pb]) or 0) / (num(r[po]) or 1)), r) for r in rows]
            v, r = next((x for x in ratios if num(x[1][u]) == REF_USERS), ratios[-1])
            lo, hi = min(x[0] for x in ratios), max(x[0] for x in ratios)
            b, o = num(r[pb]), num(r[po])
            if b and o:
                cards.append({"value": v, "label": "Latensi p95 lebih cepat",
                              "detail": f"{_secs(b)} → {_secs(o)} · {r[u]} pengguna · {big_name} "
                                        f"(rentang {_id(lo)}–{_id(hi)}× antar-tingkat)"})
    if len(tb) > 1:
        stage = {r[0]: r for r in tb[1][1:]}
        for key, label, what in (("search_vector", "Pencarian vektor", "GPU (CUDA FP16) vs NumPy 1 thread"),
                                 ("search_bm25", "Pencarian BM25", bm25_note)):
            r = stage.get(key)
            if r and num(r[1]) and num(r[2]):
                cards.append({"value": _ratio(r, 3, num(r[1]) / num(r[2])), "label": label,
                              "detail": f"{_id(num(r[1]))} → {_id(num(r[2]))} ms · {what}"})

    e2e = find_section(secs, "End-to-end")
    te = tables(e2e)
    if te:
        h, rows = te[0][0], te[0][1:]
        if len(h) >= 4 and rows:
            r = next((r for r in rows if num(r[0]) == REF_USERS), rows[-1])  # beban tetap: bukan baris terbaik
            b, o = num(r[1]), num(r[3])
            if b and o:
                cards.append({"value": o / b, "label": "Token jawaban per detik",
                              "detail": f"{_id(b)} → {_id(o)} token/s · {r[0]} pengguna · dibanding Ollama"
                                        + (f" (runtime sama: {_id(o / num(r[2]))}×)" if num(r[2]) else "")})

    build = find_section(secs, "build")
    tbl = tables(build)
    if tbl:
        h, rows = tbl[0][0], tbl[0][1:]
        bi, oi, si = _col(h, "Baseline"), _col(h, "Optimized"), _col(h, "Percepatan")
        if None not in (bi, oi) and rows:
            r = max(rows, key=lambda r: _ratio(r, si, (num(r[bi]) or 0) / (num(r[oi]) or 1)))
            b, o = num(r[bi]), num(r[oi])
            if b and o:
                cards.append({"value": _ratio(r, si, b / o), "label": "Build indeks",
                              "detail": f"{_id(b)} → {_id(o)} s · {r[0]}"})
    return cards


def cards_html(cards: list[dict]) -> str:
    if not cards:
        return ""
    items = "".join(
        f'<div class="stat"><div class="stat-v">{_id(c["value"])}×</div><div class="stat-l">{c["label"]}</div>'
        f'<div class="stat-d">{c["detail"]}</div></div>'
        for c in cards
    )
    return f'<div class="stat-grid">{items}</div>'


# ---------------------------------------------------------------------- kualitas (Recall@k)
def _recall_pair() -> tuple[dict, dict] | None:
    """Pasangan run terbaru yang sebanding: koleksi, jumlah pertanyaan, dan jumlah chunk sama."""
    runs: dict[tuple, dict[str, tuple[str, dict]]] = {}
    for p in RESULTS.glob("recall/recall-*.json"):
        try:
            d = json.loads(p.read_text(encoding="utf-8"))
            key, stamp = (d["collection"], d["n_questions"], d["n_chunks"]), p.stem[-15:]
        except (OSError, json.JSONDecodeError, KeyError):
            continue
        slot = runs.setdefault(key, {})
        if d.get("mode") not in slot or stamp > slot[d["mode"]][0]:
            slot[d["mode"]] = (stamp, d)
    pairs = [(min(s["baseline"][0], s["optimized"][0]), s) for s in runs.values() if {"baseline", "optimized"} <= s.keys()]
    if not pairs:
        return None
    s = max(pairs, key=lambda x: x[0])[1]
    return s["baseline"][1], s["optimized"][1]


def quality() -> tuple[str, str]:
    """(tabel markdown, kalimat ringkas) Recall@k & MRR baseline vs optimized dari tools.eval_recall."""
    pair = _recall_pair()
    if pair is None:
        return "", ""
    b, o = pair
    rows = ["| Tahap retrieval | Recall@1 baseline | Recall@1 optimized | Recall@5 baseline | Recall@5 optimized | "
            "MRR baseline | MRR optimized |", "|---|---:|---:|---:|---:|---:|---:|"]
    names = {"vector": "Vektor", "bm25": "BM25", "hybrid_rrf": "Hybrid (RRF)", "reranked": "Setelah rerank"}
    for key, name in names.items():
        rb, ro = (b.get("results") or {}).get(key), (o.get("results") or {}).get(key)
        if not rb or not ro:
            continue
        rows.append(f"| {name} | {rb['recall']['1']:.3f} | {ro['recall']['1']:.3f} | {rb['recall']['5']:.3f} | "
                    f"{ro['recall']['5']:.3f} | {rb['mrr']:.3f} | {ro['mrr']:.3f} |")
    if len(rows) == 2:
        return "", ""
    same = all((b.get("results") or {}).get(k) == (o.get("results") or {}).get(k) for k in names)
    scope = f"{b['n_questions']} pertanyaan, koleksi `{b['collection']}` ({_id(b['n_chunks'], 0)} chunk)"
    verdict = "**Recall@k dan MRR identik**" if same else "**Recall@k/MRR berbeda di sebagian metrik**"
    short = f"Recall@k {'identik' if same else 'berbeda'} ({b['n_questions']} pertanyaan, {b['collection']})"
    return f"{verdict} di kedua mode: {scope}.\n\n" + "\n".join(rows), short


# ---------------------------------------------------------------------- isi halaman
def _strip_title(md: str) -> str:
    return "\n".join(l for l in md.splitlines() if not l.startswith("# ")).strip()


def _subsections(md: str) -> str:
    """Turunkan '## ' menjadi '#### ' agar pas di dalam kartu halaman."""
    return re.sub(r"^## ", "#### ", md, flags=re.M)


def _hardware(kernels: dict) -> str:
    """Nama GPU & CPU dari berkas micro-benchmark (mesin tempat pengukuran dijalankan)."""
    gpu, cpu = kernels.get("gpu") or {}, kernels.get("cpu") or {}
    parts = []
    if gpu.get("name"):
        mem = f" {gpu['total_mem_mb'] / 1024:.0f} GB" if gpu.get("total_mem_mb") else ""
        parts.append(gpu["name"].replace("NVIDIA GeForce ", "").replace(" GPU", "") + mem)
    if cpu.get("model"):
        parts.append(re.sub(r"^.*?Core\(TM\)", "Core", cpu["model"]))
    return " · ".join(parts)


def load() -> dict:
    kernels_json = _read(_latest("kernels/kernels-*.json"))
    kernels = json.loads(kernels_json) if kernels_json else {}
    quality_table, quality_short = quality()
    comparison = _read(RESULTS / "comparison.md")
    secs = sections(comparison)
    m = re.search(r"results/ablation/(ablation-[\w-]+\.md)", comparison)
    ablation_path = (RESULTS / "ablation" / m.group(1)) if m else _latest("ablation/ablation-*.md")
    head = comparison.splitlines()[0][2:].strip() if comparison.startswith("# ") else ""
    return {
        "title": head,
        "hardware": _hardware(kernels),
        "cards": cards_html(headline_cards(comparison, kernels)),
        "big_title": find_title(secs, "10⁶"),
        "ugm_title": find_title(secs, "Retrieval saja", "UGM"),
        "big": find_section(secs, "10⁶"),
        "ugm": find_section(secs, "Retrieval saja", "UGM"),
        "e2e": find_section(secs, "End-to-end"),
        "build": find_section(secs, "build"),
        "llm_probe": find_section(secs, "Server LLM"),
        "ablation": _subsections(_strip_title(_read(ablation_path))),
        "ablation_name": ablation_path.name if ablation_path else "",
        "kernels": _subsections(_strip_title(_read(_latest("kernels/kernels-*.md")))),
        "quality": quality_table,
        "quality_short": quality_short,
        "figures": {p.stem: str(p) for p in sorted(FIGURES.glob("fig*.png"))},
    }
