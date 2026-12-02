# Hasil uji beban — 2026-12-01 17:48

- Mode: `baseline` | Koleksi: `dummy_l` | Generasi LLM: tidak (retrieval saja)
- Durasi per run: 60s | Pengulangan: 3 | Jeda pengguna: 1.0–3.0s | Host: http://127.0.0.1:8000

| Pengguna | Selesai | Gagal | Ditinggal | Throughput (QPS) | E2E p50 (ms) | E2E p95 (ms) | TTFT p50 (ms) | TTFT p95 (ms) | CPU % | GPU % | VRAM maks (MB) | RAM maks (GB) |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 26 ± 2 | 0 | 0 | 0.426 ± 0.025 | 193 ± 6 | 227 ± 15 | 193 ± 6 | 227 ± 15 | 2.7 ± 0.2 | 3.0 ± 1.5 | 2436 | 9.6 |
| 10 | 251 ± 2 | 0 | 0 ± 1 | 4.158 ± 0.022 | 330 ± 17 | 763 ± 50 | 330 ± 17 | 763 ± 50 | 7.2 ± 0.3 | 31.5 ± 2.4 | 2365 | 9.7 |
| 50 | 338 ± 15 | 0 | 1 ± 1 | 4.863 ± 0.373 | 7800 ± 361 | 9733 ± 1986 | 7800 ± 361 | 9733 ± 1986 | 11.5 ± 3.2 | 40.5 ± 1.4 | 2405 | 11.1 |
| 100 | 400 ± 4 | 0 | 0 | 5.191 ± 0.083 | 17000 | 17667 ± 577 | 17000 | 17667 ± 577 | 9.0 ± 1.0 | 39.8 ± 2.1 | 2424 | 9.5 |

## Latensi rata-rata per tahap (ms, sisi server)

| Tahap | 1 pengguna | 10 pengguna | 50 pengguna | 100 pengguna |
|---|---:|---:|---:|---:|
| embed_query | 8.6 | 6.0 | 5.6 | 5.5 |
| fetch_chunks | 3.9 | 1.5 | 1.0 | 0.4 |
| fusion | 0.1 | 0.1 | 0.1 | 0.1 |
| queue_retrieval | 0.1 | 187.5 | 7497.6 | 15030.3 |
| rerank | 70.9 | 75.6 | 78.6 | 76.7 |
| search_bm25 | 33.8 | 34.1 | 42.5 | 34.9 |
| search_vector | 73.9 | 72.2 | 75.5 | 72.4 |
| server_e2e | 192.3 | 378.2 | 7702.0 | 15221.4 |

Catatan: persentil dari Locust dibulatkan ke 2 digit signifikan. Throughput = permintaan selesai / waktu run sebenarnya (durasi + masa tunggu akhir). Latensi & latensi per tahap hanya dari request yang selesai. *Ditinggal* = request yang masih antre/berjalan saat run dihentikan (setelah stop-timeout 30s); server membatalkannya agar tidak membebani run berikutnya.
