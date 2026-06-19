#!/usr/bin/env bash
set -e
cd "$(dirname "$0")"

echo "============================================"
echo " CI/CD Pipeline Studio baslatiliyor..."
echo "============================================"
echo

PYTHON_BIN=""
if command -v python3 &>/dev/null; then
    PYTHON_BIN="python3"
elif command -v python &>/dev/null; then
    PYTHON_BIN="python"
else
    echo "HATA: Python bulunamadi."
    echo "Mac icin: 'brew install python3' veya https://www.python.org/downloads/"
    echo "Linux icin: 'sudo apt install python3 python3-pip'"
    read -p "Devam etmek icin Enter'a basin..."
    exit 1
fi

echo "[1/2] Gerekli kutuphaneler kuruluyor (PyQt5, psutil)..."
"$PYTHON_BIN" -m pip install -r requirements.txt || {
    echo
    echo "Normal kurulum basarisiz oldu, '--break-system-packages' ile tekrar deneniyor..."
    "$PYTHON_BIN" -m pip install -r requirements.txt --break-system-packages
}

echo
echo "[2/2] Uygulama aciliyor..."
echo
"$PYTHON_BIN" main.py

echo
read -p "Cikmak icin Enter'a basin..."
