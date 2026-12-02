# Hasil uji beban — 2026-12-01 17:33

- Mode: `baseline` | Koleksi: `ugm` | Generasi LLM: tidak (retrieval saja)
- Durasi per run: 60s | Pengulangan: 3 | Jeda pengguna: 1.0–3.0s | Host: http://127.0.0.1:8000

| Pengguna | Selesai | Gagal | Ditinggal | Throughput (QPS) | E2E p50 (ms) | E2E p95 (ms) | TTFT p50 (ms) | TTFT p95 (ms) | CPU % | GPU % | VRAM maks (MB) | RAM maks (GB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 28 | 0 | 0 | 0.465 ± 0.000 | 140 | 153 ± 6 | 140 | 153 ± 6 | 1.7 ± 0.2 | 5.9 ± 1.8 | 2177 | 6.8 |
| 10 | 266 ± 8 | 0 | 0 | 4.416 ± 0.125 | 183 ± 15 | 493 ± 31 | 183 ± 15 | 493 ± 31 | 6.7 ± 0.6 | 57.8 ± 0.4 | 2111 | 6.8 |
| 50 | 426 ± 11 | 0 | 0 | 6.476 ± 0.148 | 5500 ± 100 | 6233 ± 493 | 5500 ± 100 | 6233 ± 493 | 9.4 ± 0.5 | 89.9 ± 1.0 | 2432 | 7.6 |
| 100 | 478 ± 3 | 0 | 0 | 6.539 ± 0.068 | 13000 | 13333 ± 577 | 13000 | 13333 ± 577 | 9.0 ± 0.1 | 88.8 ± 0.1 | 2430 | 7.5 |

## Latensi rata-rata per tahap (ms, sisi server)

| Tahap | 1 pengguna | 10 pengguna | 50 pengguna | 100 pengguna |
|---|---:|---:|---:|---:|
| embed_query | 8.1 | 6.2 | 5.1 | 5.2 |
| fetch_chunks | 0.2 | 0.2 | 0.2 | 0.2 |
| fusion | 0.1 | 0.1 | 0.1 | 0.1 |
| queue_retrieval | 0.1 | 91.5 | 5234.8 | 11784.5 |
| rerank | 122.4 | 133.5 | 146.4 | 144.5 |
| search_bm25 | 0.1 | 0.1 | 0.1 | 0.1 |
| search_vector | 0.4 | 0.3 | 0.3 | 0.3 |
| server_e2e | 132.4 | 233.0 | 5388.2 | 11936.1 |

Catatan: persentil dari Locust dibulatkan ke 2 digit signifikan. Throughput = permintaan selesai / waktu run sebenarnya (durasi + masa tunggu akhir). Latensi & latensi per tahap hanya dari request yang selesai. *Ditinggal* = request yang masih antre/berjalan saat run dihentikan (setelah stop-timeout 30s); server membatalkannya agar tidak membebani run berikutnya.
