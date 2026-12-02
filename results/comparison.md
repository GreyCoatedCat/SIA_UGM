# Perbandingan sebelum vs sesudah optimasi — 2026-12-01 19:30

Sumber: hasil terbaru di `results/` (rata-rata 3 pengulangan per titik). Baseline dan optimized diukur pada sesi yang sama dengan protokol yang sama (`loadtest/run_full.sh`).

## Retrieval saja — KB resmi UGM

`20261201-171940_baseline_ugm_retrieval` vs `20261201-175205_optimized_ugm_retrieval`

| Pengguna | QPS baseline | QPS optimized | Throughput | p50 baseline (ms) | p50 optimized (ms) | p95 baseline (ms) | p95 optimized (ms) | p95 lebih cepat |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.46 | 0.46 | 1.0× | 140 | 67 | 153 | 83 | 1.9× |
| 10 | 4.42 | 4.69 | 1.1× | 183 | 71 | 493 | 170 | 2.9× |
| 50 | 6.48 | 14.52 | 2.2× | 5,500 | 1,333 | 6,233 | 2,000 | 3.1× |
| 100 | 6.54 | 14.49 | 2.2× | 13,000 | 4,767 | 13,333 | 5,400 | 2.5× |

Rata-rata per tahap pada 1 pengguna (ms):

| Tahap | Baseline | Optimized | Percepatan |
|---|---:|---:|---:|
| embed_query | 8.1 | 9.5 | 0.9× |
| fetch_chunks | 0.2 | 0.2 | 1.0× |
| fusion | 0.1 | 0.1 | 0.8× |
| queue_retrieval | 0.1 | 0.1 | 0.9× |
| rerank | 122.4 | 51.9 | 2.4× |
| search_bm25 | 0.1 | 0.4 | 0.3× |
| search_vector | 0.4 | 0.2 | 1.8× |

## Retrieval saja — Korpus sintetis 10⁶ chunk

`20261201-173340_baseline_dummy_l_retrieval` vs `20261201-180527_optimized_dummy_l_retrieval`

| Pengguna | QPS baseline | QPS optimized | Throughput | p50 baseline (ms) | p50 optimized (ms) | p95 baseline (ms) | p95 optimized (ms) | p95 lebih cepat |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 0.43 | 0.49 | 1.1× | 193 | 55 | 227 | 62 | 3.7× |
| 10 | 4.16 | 4.89 | 1.2× | 330 | 57 | 763 | 117 | 6.5× |
| 50 | 4.86 | 21.80 | 4.5× | 7,800 | 270 | 9,733 | 547 | 17.8× |
| 100 | 5.19 | 27.97 | 5.4× | 17,000 | 1,467 | 17,667 | 1,900 | 9.3× |

Rata-rata per tahap pada 1 pengguna (ms):

| Tahap | Baseline | Optimized | Percepatan |
|---|---:|---:|---:|
| embed_query | 8.6 | 10.2 | 0.8× |
| fetch_chunks | 3.9 | 0.4 | 8.9× |
| fusion | 0.1 | 0.2 | 0.6× |
| queue_retrieval | 0.1 | 0.1 | 1.0× |
| rerank | 70.9 | 33.5 | 2.1× |
| search_bm25 | 33.8 | 4.2 | 8.0× |
| search_vector | 73.9 | 4.7 | 15.8× |

## End-to-end dengan LLM — KB resmi UGM

- *Baseline asli*: Ollama bawaan (25/34 layer di GPU, satu permintaan per waktu, parameter sampling bawaan model: `top_k 20`, `presence_penalty 1.5`).
- *Baseline (llama-server, serial)*: pipeline baseline di atas runtime LLM teroptimasi — ablation untuk memisahkan efek runtime dari efek batching. Parameter sampling bawaan llama.cpp menghasilkan jawaban lebih panjang, jadi bandingkan dengan baseline asli memakai **throughput token**.
- *Optimized*: pipeline teroptimasi (retrieval CUDA/OpenMP/FP16/batching + 4 permintaan LLM sekaligus) di runtime yang sama dengan baris tengah.

**Throughput token** (token jawaban yang dihasilkan sistem per detik — tidak bergantung panjang jawaban):

| Pengguna | Baseline asli (Ollama bawaan) | Baseline (llama-server, serial) | Optimized |
|---:|---:|---:|---:|
| 1 | 13.5 | 16.6 | 17.1 |
| 10 | 13.1 | 16.6 | 32.9 |
| 50 | 13.6 | 15.8 | 32.0 |
| 100 | 13.0 | 15.7 | 30.8 |

**Jawaban selesai per detik (QPS)** dan jumlah selesai / ditinggal per run:

| Pengguna | Baseline asli (Ollama bawaan) | Baseline (llama-server, serial) | Optimized |
|---:|---:|---:|---:|
| 1 | 0.045 (6 / 0) | 0.037 (5 / 0) | 0.030 (4 / 0) |
| 10 | 0.041 (7 / 8) | 0.044 (8 / 8) | 0.102 (18 / 3) |
| 50 | 0.037 (7 / 48) | 0.050 (9 / 46) | 0.089 (16 / 44) |
| 100 | 0.041 (7 / 97) | 0.041 (7 / 97) | 0.098 (18 / 93) |

**TTFT p50 / E2E p50 (detik)** — hanya dari permintaan yang selesai:

| Pengguna | Baseline asli (Ollama bawaan) | Baseline (llama-server, serial) | Optimized |
|---:|---:|---:|---:|
| 1 | 1.4 / 15.8 | 1.7 / 23.0 | 1.7 / 23.7 |
| 10 | 72.0 / 91.3 | 75.7 / 93.7 | 48.3 / 71.7 |
| 50 | 72.7 / 101.3 | 88.0 / 103.7 | 58.0 / 95.0 |
| 100 | 85.7 / 98.7 | 99.7 / 122.3 | 75.0 / 103.0 |

**Median token per jawaban:** Baseline asli (Ollama bawaan): 297 · Baseline (llama-server, serial): 360 · Optimized: 275

## Waktu build indeks dari nol

| Masukan | Baseline | Optimized | Percepatan | Ingest (parse+clean+chunk) | Embedding |
|---|---:|---:|---:|---:|---:|
| 14 dokumen resmi | 24.5 s | 8.9 s | 2.7× | 8.3 → 1.6 s | 16.0 → 7.2 s |
| 1.000 PDF sintetis | 50.5 s | 11.1 s | 4.6× | 16.4 → 2.7 s | 33.9 → 8.1 s |

## Server LLM (tools.llm_probe, prompt RAG ±2.000 token)

| Konfigurasi | Decode 1 permintaan (tok/s) | Agregat 4 permintaan (tok/s) | Waktu 4 jawaban (s) |
|---|---:|---:|---:|
| llamacpp-np4-fullgpu | 24.3 | 33.7 | 34.3 |
| llamacpp-np4-nocache-20261123 | 19.0 | 37.2 | 48.6 |
| ollama-default | 17.2 | 14.8 | 87.1 |
| ollama-par4-fa-q8 | 18.6 | 16.2 | 78.7 |

## Ablation per optimasi

Lihat `results/ablation/ablation-20261201-171938.md`.

