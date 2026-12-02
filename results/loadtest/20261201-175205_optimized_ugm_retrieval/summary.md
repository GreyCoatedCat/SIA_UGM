# Hasil uji beban — 2026-12-01 18:05

- Mode: `optimized` | Koleksi: `ugm` | Generasi LLM: tidak (retrieval saja)
- Durasi per run: 60s | Pengulangan: 3 | Jeda pengguna: 1.0–3.0s | Host: http://127.0.0.1:8000

| Pengguna | Selesai | Gagal | Ditinggal | Throughput (QPS) | E2E p50 (ms) | E2E p95 (ms) | TTFT p50 (ms) | TTFT p95 (ms) | CPU % | GPU % | VRAM maks (MB) | RAM maks (GB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 28 ± 1 | 0 | 0 | 0.465 ± 0.017 | 67 ± 2 | 83 ± 11 | 67 ± 2 | 83 ± 11 | 1.7 ± 0.4 | 1.4 ± 0.6 | 2119 | 5.9 |
| 10 | 282 ± 1 | 0 | 0 | 4.686 ± 0.009 | 71 ± 2 | 170 ± 20 | 71 ± 2 | 170 ± 20 | 5.0 ± 0.1 | 17.6 ± 2.3 | 2660 | 5.9 |
| 50 | 889 ± 12 | 0 | 0 ± 1 | 14.520 ± 0.213 | 1333 ± 58 | 2000 | 1333 ± 58 | 2000 | 11.0 ± 0.1 | 87.1 ± 0.8 | 3111 | 5.9 |
| 100 | 932 ± 12 | 0 | 0 ± 1 | 14.486 ± 0.174 | 4767 ± 58 | 5400 | 4767 ± 58 | 5400 | 10.9 | 85.6 ± 1.6 | 3110 | 5.9 |

## Latensi rata-rata per tahap (ms, sisi server)

| Tahap | 1 pengguna | 10 pengguna | 50 pengguna | 100 pengguna |
|---|---:|---:|---:|---:|
| embed_query | 9.5 | 8.9 | 14.0 | 15.8 |
| fetch_chunks | 0.2 | 0.2 | 0.8 | 0.8 |
| fusion | 0.1 | 0.1 | 0.8 | 0.9 |
| queue_retrieval | 0.1 | 11.8 | 484.6 | 3571.6 |
| rerank | 51.9 | 65.7 | 866.6 | 1053.9 |
| search_bm25 | 0.4 | 0.4 | 0.9 | 0.9 |
| search_vector | 0.2 | 0.2 | 0.4 | 0.3 |
| server_e2e | 63.7 | 88.6 | 1374.6 | 4652.8 |

Catatan: persentil dari Locust dibulatkan ke 2 digit signifikan. Throughput = permintaan selesai / waktu run sebenarnya (durasi + masa tunggu akhir). Latensi & latensi per tahap hanya dari request yang selesai. *Ditinggal* = request yang masih antre/berjalan saat run dihentikan (setelah stop-timeout 30s); server membatalkannya agar tidak membebani run berikutnya.
