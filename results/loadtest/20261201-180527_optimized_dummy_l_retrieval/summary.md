# Hasil uji beban — 2026-12-01 18:18

- Mode: `optimized` | Koleksi: `dummy_l` | Generasi LLM: tidak (retrieval saja)
- Durasi per run: 60s | Pengulangan: 3 | Jeda pengguna: 1.0–3.0s | Host: http://127.0.0.1:8000

| Pengguna | Selesai | Gagal | Ditinggal | Throughput (QPS) | E2E p50 (ms) | E2E p95 (ms) | TTFT p50 (ms) | TTFT p95 (ms) | CPU % | GPU % | VRAM maks (MB) | RAM maks (GB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 29 ± 2 | 0 | 0 | 0.487 ± 0.025 | 55 ± 1 | 62 ± 2 | 55 ± 1 | 62 ± 2 | 1.7 ± 0.5 | 1.7 ± 0.9 | 3850 | 7.9 |
| 10 | 295 ± 3 | 0 | 0 | 4.892 ± 0.053 | 57 ± 1 | 117 ± 15 | 57 ± 1 | 117 ± 15 | 5.0 ± 0.1 | 13.9 ± 1.1 | 3868 | 7.8 |
| 50 | 1317 ± 20 | 0 | 1 ± 1 | 21.797 ± 0.300 | 270 ± 17 | 547 ± 25 | 270 ± 17 | 547 ± 25 | 15.6 ± 0.5 | 73.6 ± 1.8 | 3900 | 7.9 |
| 100 | 1718 ± 10 | 0 | 1 ± 1 | 27.967 ± 0.217 | 1467 ± 58 | 1900 | 1467 ± 58 | 1900 | 17.1 ± 0.2 | 72.6 ± 0.1 | 3903 | 7.9 |

## Latensi rata-rata per tahap (ms, sisi server)

| Tahap | 1 pengguna | 10 pengguna | 50 pengguna | 100 pengguna |
|---|---:|---:|---:|---:|
| embed_query | 10.2 | 8.6 | 9.7 | 15.5 |
| fetch_chunks | 0.4 | 0.5 | 0.8 | 2.3 |
| fusion | 0.2 | 0.2 | 0.4 | 1.1 |
| queue_retrieval | 0.1 | 7.5 | 100.7 | 937.0 |
| rerank | 33.5 | 41.2 | 165.5 | 468.3 |
| search_bm25 | 4.2 | 4.9 | 16.6 | 63.6 |
| search_vector | 4.7 | 5.2 | 9.8 | 15.1 |
| server_e2e | 50.4 | 65.2 | 297.2 | 1497.0 |

Catatan: persentil dari Locust dibulatkan ke 2 digit signifikan. Throughput = permintaan selesai / waktu run sebenarnya (durasi + masa tunggu akhir). Latensi & latensi per tahap hanya dari request yang selesai. *Ditinggal* = request yang masih antre/berjalan saat run dihentikan (setelah stop-timeout 30s); server membatalkannya agar tidak membebani run berikutnya.
