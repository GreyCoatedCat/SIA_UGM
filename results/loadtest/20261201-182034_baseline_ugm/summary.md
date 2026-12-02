# Hasil uji beban — 2026-12-01 18:55

- Mode: `baseline` | Koleksi: `ugm` | Generasi LLM: ya
- Durasi per run: 120s | Pengulangan: 3 | Jeda pengguna: 1.0–3.0s | Host: http://127.0.0.1:8000

| Pengguna | Selesai | Gagal | Ditinggal | Throughput (QPS) | E2E p50 (ms) | E2E p95 (ms) | TTFT p50 (ms) | TTFT p95 (ms) | CPU % | GPU % | VRAM maks (MB) | RAM maks (GB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5 ± 1 | 0 | 0 | 0.037 ± 0.009 | 23000 ± 12000 | 37000 ± 6083 | 1733 ± 153 | 2033 ± 416 | 21.2 ± 0.4 | 91.3 ± 1.6 | 7528 | 6.1 |
| 10 | 8 ± 1 | 0 | 8 ± 1 | 0.044 ± 0.006 | 93667 ± 22053 | 168667 ± 13796 | 75667 ± 3215 | 151667 ± 12662 | 22.9 ± 0.1 | 98.0 ± 0.2 | 7527 | 6.2 |
| 50 | 9 ± 1 | 0 | 46 ± 2 | 0.050 ± 0.006 | 103667 ± 19348 | 165000 ± 5292 | 88000 ± 7810 | 150333 ± 3786 | 23.2 ± 0.3 | 98.3 ± 0.2 | 7475 | 6.3 |
| 100 | 7 ± 2 | 0 | 97 ± 1 | 0.041 ± 0.008 | 122333 ± 12858 | 168333 ± 14224 | 99667 ± 20526 | 144667 ± 13577 | 23.9 ± 0.3 | 98.3 ± 0.2 | 7544 | 6.3 |

## Latensi rata-rata per tahap (ms, sisi server)

| Tahap | 1 pengguna | 10 pengguna | 50 pengguna | 100 pengguna |
|---|---:|---:|---:|---:|
| embed_query | 9.2 | 8.2 | 9.9 | 14.6 |
| fetch_chunks | 0.2 | 0.2 | 0.2 | 0.2 |
| fusion | 0.1 | 0.1 | 0.1 | 0.1 |
| llm_decode | 18500.7 | 19805.9 | 16567.5 | 21804.2 |
| llm_prefill | 1581.8 | 1650.8 | 1901.7 | 1576.4 |
| queue_llm | 0.0 | 68110.9 | 76002.6 | 84937.6 |
| queue_retrieval | 0.1 | 882.9 | 1075.8 | 854.6 |
| rerank | 123.8 | 279.5 | 288.6 | 278.5 |
| search_bm25 | 0.1 | 0.1 | 0.1 | 0.1 |
| search_vector | 0.4 | 0.4 | 0.4 | 0.3 |
| server_e2e | 20217.8 | 90740.7 | 95848.5 | 109468.2 |

Catatan: persentil dari Locust dibulatkan ke 2 digit signifikan. Throughput = permintaan selesai / waktu run sebenarnya (durasi + masa tunggu akhir). Latensi & latensi per tahap hanya dari request yang selesai. *Ditinggal* = request yang masih antre/berjalan saat run dihentikan (setelah stop-timeout 60s); server membatalkannya agar tidak membebani run berikutnya.
