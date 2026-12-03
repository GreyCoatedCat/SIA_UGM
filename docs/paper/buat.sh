#!/usr/bin/env bash
# Bangun paper.pdf: angka, tabel, dan grafik dari results/, lalu pdflatex dua kali (rujukan silang).
set -euo pipefail
cd "$(dirname "$0")"
../../.venv/bin/python -W ignore buat_data.py
mkdir -p build
for i in 1 2; do pdflatex -interaction=nonstopmode -halt-on-error -output-directory=build paper.tex > build/keluaran.txt || { grep -A6 '^!' build/keluaran.txt; exit 1; }; done
cp build/paper.pdf paper.pdf
echo "Selesai: docs/paper/paper.pdf ($(pdfinfo paper.pdf | awk '/Pages/{print $2}') halaman)"
