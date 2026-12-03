# Konteks proyek

Ringkasan untuk orang atau asisten AI yang melanjutkan proyek ini: apa yang dibangun, kenapa
dibuat begitu, apa yang sudah terbukti, dan apa yang belum. Petunjuk pemakaian lengkap ada di
[README.md](README.md); dokumen ini tidak mengulangnya.

Repositori pengerjaan: https://github.com/GreyCoatedCat/SIA_UGM (remote git lokal masih `GreyCoatedCat/tugas_HPC`).

Kondisi per **1 Desember 2026**: commit `6bed835` ditambah perbaikan hari itu yang belum di-commit
(lihat bagian 10).

## 1. Proyek ini apa

Tugas akhir mata kuliah HPC: *Akselerasi Pipeline Retrieval-Augmented Generation pada Asisten
Informasi Akademik UGM menggunakan OpenMP dan CUDA*.

Aplikasinya chatbot lokal yang hanya menjawab dari dokumen akademik di knowledge base (KB).
Pipeline yang sama bisa dijalankan dalam dua mode dan dialihkan langsung dari UI:

- **baseline**: sekuensial, FP32, tanpa batching. Titik acuan.
- **optimized**: kernel CUDA, BM25 OpenMP, FP16, dynamic batching, LLM paralel.

Kriteria dosen dan di mana dijawab:

| Kriteria | Dijawab oleh |
|---|---|
| Skenario terapan yang jelas | Asisten informasi akademik, halaman 01 Chat |
| Optimasi dari analisis bottleneck, hasil terukur sebelum/sesudah | Halaman 04 Hasil Speedup, README bagian *Optimasi*, `results/comparison.md` |
| Demo aplikasi berjalan, bukan hanya tabel/grafik | `bash demo.sh`, tombol *Bandingkan mode*, halaman 03 Monitor & Uji Beban |

## 2. Alur pipeline

```
offline : dokumen -> parse + clean -> chunk -> embedding + BM25 -> indeks
online  : pertanyaan -> embed -> vektor top-50 + BM25 top-50 -> RRF (k=60) -> 20 kandidat
          -> rerank -> ambang 0,10 -> 5 konteks -> LLM -> jawaban + sitasi [n]
```

- Jika tidak ada kandidat di atas ambang (`retrieval.min_rerank_score`), **LLM tidak dipanggil**
  dan pesan penolakan baku dikirim.
- Tiap pertanyaan independen: riwayat chat tidak dikirim ke LLM.
- Setiap tahap diukur (`queue_retrieval`, `embed_query`, `search_vector`, `search_bm25`, `fusion`,
  `fetch_chunks`, `rerank`, `queue_llm`, `llm_prefill`, `llm_decode`).

| Komponen | Pilihan |
|---|---|
| Embedding | `intfloat/multilingual-e5-small` (d = 384) |
| Reranker | `cross-encoder/mmarco-mMiniLMv2-L12-H384-v1` |
| LLM | `qwen3.5:9b` Q4_K_M, dilayani `llama-server` dari instalasi Ollama |
| Bahasa | Python 3.12; C++17/OpenMP/CUDA lewat pybind11 (modul `rag_hpc`) |
| Build C++ | nvcc 12.0 + g++-12, PTX `compute_90` yang di-JIT untuk sm_120 |
| Pustaka utama | torch 2.15, transformers 5.23, FastAPI 0.163, Gradio 6.32, Locust 2.47 |

## 3. Peta kode

| Lokasi | Isi |
|---|---|
| `rag/service.py` | Orkestrasi: `RAGService`, antrean FIFO, `retrieve_batch`, unload |
| `rag/batching.py` | `BatchRetriever`: dynamic batching + overlap BM25 (CPU) dan vektor (GPU) |
| `rag/index/` | Pencarian vektor NumPy, BM25 SciPy, fusi RRF |
| `rag/hpc.py`, `rag/backends.py` | Backend `cuda_topk` dan `openmp` dari `rag_hpc` |
| `rag/models/` | Embedder, reranker, LLM, dan `InferenceWorker` (satu thread per model GPU) |
| `rag/ingest.py`, `loaders.py`, `cleaning.py`, `text.py` | Parsing, cleaning, chunking |
| `rag/store.py`, `rag/indexer.py` | Penyimpanan KB dan pembangunan/pemuatan indeks |
| `cpp/src/topk_cuda.cu` | Kernel similarity + radix-select top-k (CUDA) |
| `cpp/src/bm25_omp.cpp` | BM25 paralel per segmen dokumen (OpenMP) |
| `server/app.py` | API FastAPI; dipakai UI, uji beban, dan tools |
| `ui/app.py`, `ui/results.py` | UI Gradio; `results.py` membaca `results/` untuk halaman 04 |
| `tools/` | `kb`, `gen_dummy`, `eval_recall`, `llm_server`, `llm_probe`, `ablation`, `bench_kernels`, `profile_gpu`, `compare`, `plots` |
| `loadtest/` | Locust, `run_full.sh` (satu mode), `run_compare.sh` (sebelum/sesudah) |
| `scraper/` | Scraping dokumen resmi; sumber di `seeds.yaml` |
| `tests/` | pytest; penanda `gpu` dan `slow` |
| `docs/isian_proposal.md` | Usulan isian bagian merah proposal |
| `docs/presentasi/` | Presentasi Beamer 9 halaman untuk audiens umum (`presentasi.tex`, tema UGM); rincian mekanisme ada di `presentasi_lengkap.tex` (32 halaman). `buat.sh` membangkitkan angka dan grafik dari `results/` lalu PDF |
| `docs/paper/` | Paper IEEE Conference (`paper.tex`, Bahasa Indonesia, 7 halaman). `buat.sh` membangkitkan angka/tabel/grafik dari `results/` lalu PDF; `IEEEtran.cls` disertakan |

Semua parameter ada di `config.yaml`. Override lokal: `config.local.yaml` (tidak di-commit).

## 4. Menjalankan

```bash
bash demo.sh
```

Urutannya llama-server (8081), API (8000), lalu UI (7860). Ctrl+C mematikan layanan yang
dinyalakan skrip itu. Log: `results/logs/{llm_server,server,ui}.log`.

```bash
bash cpp/build.sh
```

```bash
.venv/bin/python -m pytest -m "not slow"
```

Setelah membangun ulang `rag_hpc` atau mengubah `rag/`, API harus di-restart. Setelah mengubah
`ui/`, proses UI harus di-restart (memuat ulang tab browser tidak cukup).

## 5. Knowledge base

Lokasi: `data/kb/<koleksi>/` berisi `kb.sqlite`, `files/`, dan `index/`. Seluruh `data/` (±3 GB)
tidak masuk git, jadi hasil clone harus membangun KB sendiri (README, *Menjalankan* dan *Data dummy*).

| Koleksi | Chunk | Embedding | Keterangan |
|---|---:|---|---|
| `ugm` | 1.923 | asli | 15 dokumen, koleksi default chatbot |
| `dummy_s` | 10.002 | asli | sintetis, dipakai Recall@k |
| `dummy_m` | 100.007 | **vektor acak** | sintetis, hanya untuk latensi |
| `dummy_l` | 1.000.006 | **vektor acak** | sintetis, hanya untuk latensi |

- Dokumen ke-15 ("Ketentuan KKN", 3 chunk) ditambahkan 27 November 2026; benchmark 1 Desember sudah memakai 1.923 chunk
  (run sebelumnya 1.920).
- Koleksi sintetis wajib berawalan `dummy`/`synthetic`/`bench` dan ditandai di UI.

## 6. UI

Empat halaman: **01 Chat**, **02 Knowledge Base**, **03 Monitor & Uji Beban**, **04 Hasil Speedup**.
Tab bar bawaan disembunyikan; navigasi lewat sidebar (`NAV_TABS`, `nav_state`, `go` di `ui/app.py`).
Menambah halaman berarti memperbarui `NAV_TABS` dan daftar `navs` sekaligus, karena jumlah output
event harus sama.

Tempat membandingkan dengan dan tanpa speedup:

1. Tombol **Bandingkan mode** (01): satu pertanyaan, median 5 kali per mode, retrieval saja. Jangan
   bersamaan dengan jawaban LLM yang masih berjalan, karena angkanya ikut terganggu.
2. Pilihan mode di kotak tanya (01): latensi per tahap untuk setiap jawaban.
3. Tabel per mode dan uji beban langsung (03).
4. Hasil benchmark tersimpan (04).

Keputusan tampilan:

- Mengikuti presentasi "KKI Week 12" (template UGM terang): putih, navy `#074364`, abu-abu
  `#F4F5FB`, kartu logo dengan garis navy, kaki slide, watermark emblem, catatan tempel.
- Foto gunung menjadi latar halaman Chat, diredupkan saat percakapan berjalan (`:has(#chat)`).
- Tanpa emoji dekoratif. Hanya tema terang; varian `_dark` diisi palet yang sama.
- Ada catatan "bukan layanan resmi UGM" di sidebar karena logo UGM dipakai. Pertahankan.
- Font: Gama Sans, lalu Proxima Nova, lalu Lato. Dua yang pertama tidak disertakan; taruh berkasnya di
  `ui/assets/fonts/` (nama mengandung `gama`/`proxima`, di-ignore git) atau pasang di sistem, lalu mulai
  ulang proses UI. Di mesin ini keduanya belum ada, jadi yang tampil Lato.

Detail Gradio yang mudah terlewat:

- Komponen `visible=False` **tidak ada di DOM**.
- Kolom Gradio memakai `flex-wrap: wrap`. Bila diberi `max-height`, isinya terlempar ke kolom
  kedua; karena itu `#side-panel` memakai `nowrap`.
- Tinggi textarea diukur terlalu dini, jadi `JS` memicu ulang event `input`.

## 7. Hasil resmi

Sumber: `results/comparison.md` (1 Desember 2026, rata-rata 3 ulangan per titik, 72 run tanpa kegagalan, modul C++ sesudah
perbaikan OOM).

| Ukuran | Baseline | Optimized | Rasio |
|---|---:|---:|---:|
| Throughput retrieval 10⁶ chunk, 100 pengguna | 5,19 QPS | 27,97 QPS | 5,4× |
| p95 retrieval 10⁶ chunk, 50 pengguna | 9,7 s | 0,55 s | 17,8× (median run 16,2×) |
| Pencarian vektor 10⁶ chunk, 1 pengguna | 73,9 ms | 4,7 ms | 15,8× |
| BM25 10⁶ chunk, 1 pengguna | 33,8 ms | 4,2 ms | 8,0× |
| Throughput retrieval KB resmi, 50 pengguna | 6,48 QPS | 14,52 QPS | 2,2× |
| Token/s end-to-end, 50 pengguna | 13,6 (Ollama) | 32,0 | 2,4× |
| Build indeks, 14 dokumen resmi | 24,5 s | 8,9 s | 2,7× |
| Build indeks, 1.000 PDF sintetis | 50,5 s | 11,1 s | 4,6× |

Cara membaca angka ini dengan benar (penting saat ditanya dosen):

- **8,0× BM25 bukan murni OpenMP.** Kernel C++ satu thread sudah 3,6× lebih cepat dari SciPy.
  Strong scaling OpenMP-nya sendiri 4,5× pada 8 thread (yang dipakai mode optimized) dan 5,2× pada
  16 thread, efisiensi 32%
  (`results/kernels/kernels-20261124-200155.md`).
- **15,8× vektor** membandingkan GPU dengan NumPy **satu thread**.
- **2,4× token/s** membandingkan runtime berbeda (50 pengguna, Ollama dari 20 November; 2,5× di 10 pengguna). Dengan runtime yang sama
  (llama-server serial, 15,8 token/s) rasionya sekitar **2,0×**; puncak token/s optimized 32,9 (10 pengguna).
- **p95 17,8×** adalah rasio terbesar dari 4 tingkat pengguna (rentang 3,7–17,8×) dan rata-rata 3 run. Satu run baseline
  di 50 pengguna lambat (12,0 s; dua lainnya 8,9 dan 8,3 s; simpangan QPS 7,7%). Run median 16,2×, dan terhadap baseline
  20 November (7,8–7,9 s) 14,3×. Sebut angka ini dengan rentang, jangan satu bilangan.
- **Run 23 November tidak dipakai**: tahap CPU baseline abnormal lambat (vektor 109 ms, BM25 52 ms) sehingga rasionya
  terlalu tinggi. 20 November (69 / 36 ms) dan 1 Desember (74 / 34 ms) konsisten, sedangkan ablation 23 November sendiri
  (70,5 / 33,9 ms, 15 menit sebelum uji beban) normal, jadi gangguannya hanya saat uji beban. Angka lama yang beredar di laporan lain
  (6,8×, 20,5×, 8,9×, 5,5×) sebaiknya diganti.
- **TTFT 1 pengguna tidak membaik**: 1,4 s menjadi 1,7 s. Pada 10 pengguna ke atas, E2E p50
  optimized tetap sekitar 72–103 s karena GPU 8 GB hanya memuat 4 slot LLM.
- **KB kecil**: vektor dan BM25 di `ugm` nyaris tidak terbantu (bahkan bisa lebih lambat).
  Percepatannya dari reranking FP16 dan batching.
- **Korpus 10⁶ sintetis**: vektor acak dan kosakata BM25 hanya 466 kata, sehingga posting list
  sangat panjang. Sah untuk latensi, bukan untuk menilai relevansi.
- **Bottleneck tersisa**: reranker (±75% waktu GPU per batch), lalu decode LLM untuk end-to-end.

Ablation yang dipakai: 1 Desember (184 menjadi 51 ms; baseline, +CUDA, +BM25, +FP16, +batching = 5,3 / 7,9 / 9,7 / 19,3 / 30,7 QPS).
Ada juga ablation 23 dan 24 November; jangan mencampurnya dalam satu tabel.

## 8. Batas mesin

RTX 5050 Laptop 8 GB, Core i5-13450HX (6 P-core + 4 E-core, 16 thread), RAM 16 GB.

- VRAM saat demo lengkap: llama-server ±5,4 GB, API ±1,2–1,5 GB, desktop ±0,6–0,7 GB.
- Driver mencadangkan **±446 MiB** yang tidak dihitung `nvidia-smi` sebagai terpakai. "8151 − terpakai"
  menyesatkan; lihat kolom `memory.free`. Saat demo lengkap sisanya bisa tinggal puluhan MiB, sehingga
  indeks sekecil `dummy_s` pun gagal dialokasikan.
- Pada demo lengkap, mode optimized di `dummy_l` gagal dengan CUDA out of memory (indeks FP16-nya
  ±768 MB). Untuk membandingkan `dummy_m`/`dummy_l`, jalankan `python -m server` dan `python -m ui` saja.
  Hasil uji 1 Desember, satu pertanyaan: `dummy_l` 161,6 → 49,0 ms (3,3×; vektor 11,8×). RAM tersedia
  turun ke ±4,5 GB, jadi lepaskan sesudahnya lewat `POST /api/kb/dummy_l/unload`.
- Tanpa server LLM, chat biasa gagal dengan pesan "Connection refused".
- RAM pernah habis (18 November, server 8,2 GB) dan mematikan seluruh sesi. Tutup aplikasi berat
  sebelum benchmark, jangan memuat banyak koleksi besar sekaligus.
- Nsight tidak terpakai: versi 2022 tanpa importer, dan `ncu` butuh root. Profil memakai
  `torch.profiler` (CUPTI).

## 9. Keputusan yang punya alasan

Baca dulu sebelum mengubah:

| Keputusan | Alasan |
|---|---|
| `llama-server`, bukan API Ollama | Ollama menolak permintaan paralel untuk arsitektur `qwen35` dan menyisihkan ±1,3 GB untuk vision projector |
| Kedua mode berbagi satu server LLM | VRAM hanya cukup untuk satu salinan model; bedanya 1 vs 4 permintaan sekaligus |
| `--cache-ram 0` | Cache prompt default 8 GB menghabiskan RAM dan membiaskan benchmark |
| `--fit on --fit-target 256` | `-ngl 99` gagal start bila aplikasi desktop memakai VRAM |
| Satu thread tetap per model GPU | cuBLAS handle per thread menghabiskan VRAM pada 50+ pengguna |
| `RetrievalPool` + batas arena malloc | RSS naik mengikuti jumlah pengguna |
| `FifoSemaphore` | Antrean polling tidak FIFO sehingga ekor p95 membengkak |
| QPS = selesai / waktu sebenarnya | Menghitung masa drain sebagai durasi uji membuat QPS terlalu tinggi |
| Metrik token/s untuk LLM | Panjang jawaban berbeda antar-runtime karena sampling bawaan berbeda |
| FP16 lewat autocast | Menghindari salinan bobot kedua di VRAM |

## 10. Status verifikasi

**Diperbaiki dan diuji 1 Desember 2026**

| Masalah | Perbaikan | Bukti |
|---|---|---|
| Setelah satu OOM, pencarian lain di thread yang sama ikut gagal | `CUDA_CHECK` membersihkan status error | `tests/test_cuda_oom.py`: gagal di modul lama, lulus di modul sekarang |
| Konstruktor gagal membocorkan VRAM | `release()` saat `init()` gagal | Modul lama bocor ±75 MiB per kegagalan |
| Realokasi batch gagal, lalu *illegal memory access* | Kapasitas dinolkan sebelum realokasi | Skenario sama: modul lama rusak, modul sekarang pulih |
| Patch memperlambat kernel? | - | 10⁶ × 384 FP16, lama vs sekarang: 6,8 vs 5,8–6,8 ms (m=1), 18,5–18,7 vs 18,6–19,4 ms (m=16) |
| Penyebab OOM di `dummy_s` | Cadangan driver 446 MiB (bagian 8) | `nvidia-smi --query-gpu=memory.reserved` |
| "Konteks identik" di `dummy_m`/`dummy_l` ternyata dua daftar kosong | *Bandingkan mode* menulis "tidak dapat dinilai" | Kedua mode mengembalikan 0 sumber (di bawah ambang) |
| Halaman 04 berisi teks tetap | Perangkat keras, judul, dan status Recall@k dibaca dari `results/`; kartu menyebut pembandingnya | Diuji dengan data berbeda dan data kosong |
| Grafik tidak ikut diperbarui, ablation tercampur | `run_compare.sh` memanggil `tools.plots`; ablation diambil dari sesi yang sama | Regenerasi 23 November cocok dengan `comparison.md` |
| `run_compare.sh` mematikan LLM milik demo | Berhenti bila UI menyala (`FORCE=1` untuk memaksa), `pkill` hanya port di config | Diuji pada salinan skrip |
| `tools.compare`/`tools.plots` tanpa `--since` menimpa hasil dengan laporan kosong | Menolak bila tidak ada data | Berkas lama terbukti utuh |
| Dukungan Gama Sans hilang | Dipulihkan | CSS diuji dengan berkas tiruan, belum dengan font aslinya |

Seluruh tes lulus (16, termasuk `slow`) dengan modul sesudah patch dan KB 15 dokumen.

**Belum diverifikasi**

1. **Kualitas jawaban LLM** tidak pernah dievaluasi. Yang terbukti sama adalah *retrieval*: Recall@k/MRR
   pada 500 pertanyaan di `dummy_s` (diulang 1 Desember, sesudah patch) dan top-5 di KB resmi (`test_retrieval_equivalence.py`).
   Hindari kalimat "kualitas jawaban identik".
2. **Recall@k di 10⁶ chunk** tidak bisa diukur: embedding koleksi itu vektor acak.

**Catatan**

- Benchmark penuh 1 Desember dilakukan sesudah patch (72 run, 0 gagal, 2 jam 17 menit; RAM tersedia minimum 2,7 GB).
  Throughput retrieval optimized berubah −5% s.d. +7% dari 23 November (patch tidak memperlambat); e2e berfluktuasi karena
  hanya 4–18 jawaban selesai per run.
- Penyebab baseline 23 November lambat tidak diketahui pasti (kondisi CPU/daya dugaannya). Hasil run 23 November tetap di
  git (`git show 6bed835:results/comparison.md`) dan di `results/_arsip/20261123_final/` (tidak ikut git).
- Run 24 November terputus: `results/loadtest/20261124-204701_*` tidak punya `summary.json` dan diabaikan.
## 11. Langkah berikutnya yang masuk akal

1. Pakai angka 1 Desember di laporan dan proposal (README dan `docs/isian_proposal.md` sudah diperbarui).
2. Taruh berkas Gama Sans di `ui/assets/fonts/` bila sudah didapat.
3. Evaluasi kualitas jawaban LLM bila laporan ingin membuat klaim tentangnya.
4. Isi bagian merah proposal dari `docs/isian_proposal.md`.

## 12. Aturan kerja

- Bahasa Indonesia untuk jawaban, dokumen, dan teks UI. Tanpa emoji yang tidak perlu.
- Jangan commit atau push tanpa diminta.
- Angka di laporan harus berasal dari berkas di `results/`. Sebutkan tanggal dan syarat ukurnya.
- Baseline dan optimized harus diukur dalam kondisi yang sama. Hasil yang bias dipindah ke
  `results/_arsip/`, bukan dipakai.
- Cek dulu apakah demo sedang menyala sebelum memakai GPU, menghentikan proses, atau membangun ulang
  modul C++.
