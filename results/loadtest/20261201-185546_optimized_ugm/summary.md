# Hasil uji beban — 2026-12-01 19:30

- Mode: `optimized` | Koleksi: `ugm` | Generasi LLM: ya
- Durasi per run: 120s | Pengulangan: 3 | Jeda pengguna: 1.0–3.0s | Host: http://127.0.0.1:8000

| Pengguna | Selesai | Gagal | Ditinggal | Throughput (QPS) | E2E p50 (ms) | E2E p95 (ms) | TTFT p50 (ms) | TTFT p95 (ms) | CPU % | GPU % | VRAM maks (MB) | RAM maks (GB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 4 ± 2 | 0 | 0 | 0.030 ± 0.008 | 23667 ± 6807 | 37667 ± 3055 | 1667 ± 289 | 2067 ± 569 | 22.7 ± 2.8 | 92.2 ± 2.1 | 7673 | 7.8 |
| 10 | 18 ± 4 | 0 | 3 | 0.102 ± 0.021 | 71667 ± 14154 | 122667 ± 22053 | 48333 ± 11060 | 66000 ± 17436 | 23.4 ± 0.6 | 96.6 ± 0.6 | 8084 | 8.8 |
| 50 | 16 ± 1 | 0 | 44 ± 1 | 0.089 ± 0.006 | 95000 ± 4583 | 170000 ± 8000 | 58000 ± 12166 | 139667 ± 18175 | 22.7 ± 0.2 | 96.2 | 7967 | 8.5 |
| 100 | 18 ± 1 | 0 | 93 ± 1 | 0.098 ± 0.003 | 103000 ± 8000 | 170000 ± 6557 | 75000 ± 3606 | 158000 ± 9000 | 23.9 ± 0.7 | 97.1 ± 0.3 | 7992 | 8.6 |

## Latensi rata-rata per tahap (ms, sisi server)

| Tahap | 1 pengguna | 10 pengguna | 50 pengguna | 100 pengguna |
|---|---:|---:|---:|---:|
| embed_query | 10.0 | 11.1 | 15.3 | 17.5 |
| fetch_chunks | 0.2 | 0.4 | 1.0 | 0.9 |
| fusion | 0.1 | 0.4 | 1.5 | 1.9 |
| llm_decode | 23557.6 | 31816.2 | 33917.5 | 31155.4 |
| llm_prefill | 1386.7 | 3198.2 | 3201.3 | 3631.8 |
| queue_llm | 0.0 | 36561.7 | 55679.2 | 64365.4 |
| queue_retrieval | 0.1 | 54.7 | 227.7 | 382.9 |
| rerank | 54.1 | 436.7 | 1635.9 | 1672.6 |
| search_bm25 | 0.4 | 0.6 | 0.9 | 1.2 |
| search_vector | 0.1 | 1.1 | 1.8 | 2.2 |
| server_e2e | 25010.9 | 72084.6 | 94689.2 | 101238.3 |

Catatan: persentil dari Locust dibulatkan ke 2 digit signifikan. Throughput = permintaan selesai / waktu run sebenarnya (durasi + masa tunggu akhir). Latensi & latensi per tahap hanya dari request yang selesai. *Ditinggal* = request yang masih antre/berjalan saat run dihentikan (setelah stop-timeout 60s); server membatalkannya agar tidak membebani run berikutnya.
