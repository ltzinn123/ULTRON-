#!/data/data/com.termux/files/usr/bin/bash

PASTA="$HOME/ULTRON/capturas"
mkdir -p "$PASTA"

echo "===== ULTRON CAMERA ====="
echo "1 - Câmera traseira"
echo "2 - Câmera frontal"
read -p "Escolha: " opcao

case "$opcao" in
  1) CAMERA=0 ;;
  2) CAMERA=1 ;;
  *) echo "Opção inválida"; exit 1 ;;
esac

DATA=$(date +"%Y%m%d_%H%M%S")
ARQUIVO="$PASTA/ULTRON_$DATA.jpg"

echo "Iniciando captura..."

if termux-camera-photo -c "$CAMERA" "$ARQUIVO"; then
    python - "$ARQUIVO" <<'PY'
import sys
from PIL import Image

arquivo = sys.argv[1]

try:
    img = Image.open(arquivo)
    img.verify()
    print("CAPTURA VALIDADA!")
    print("Arquivo:", arquivo)
except Exception as erro:
    print("ERRO:", erro)
    sys.exit(1)
PY
else
    echo "Falha na captura."
    exit 1
fi
