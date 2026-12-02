#!/usr/bin/env bash
# Bangun presentasi.pdf (atau: bash buat.sh presentasi_lengkap): angka & grafik dari results/ lalu lualatex 2x (posisi overlay butuh dua kali).
set -euo pipefail
cd "$(dirname "$0")"
../../.venv/bin/python -W ignore buat_data.py
mkdir -p build
NAMA=${1:-presentasi}
for i in 1 2; do lualatex -interaction=nonstopmode -halt-on-error -output-directory=build "$NAMA.tex" > build/keluaran.txt || { grep -A4 '^!' build/keluaran.txt; exit 1; }; done
cp "build/$NAMA.pdf" "$NAMA.pdf"
echo "Selesai: docs/presentasi/$NAMA.pdf"
