#!/data/data/com.termux/files/usr/bin/bash

PASTA="$HOME/ULTRON/capturas"
LOG="$PASTA/monitor.log"

mkdir -p "$PASTA"

echo "=========================="
echo "     ULTRON MONITOR"
echo "=========================="
echo "1 - Câmera traseira"
echo "2 - Câmera frontal"

read -r -p "Escolha a câmera: " opcao

case "$opcao" in
  1) CAMERA=0 ;;
  2) CAMERA=1 ;;
  *) echo "Câmera inválida"; exit 1 ;;
esac

read -r -p "Intervalo entre fotos (segundos): " intervalo

if ! [[ "$intervalo" =~ ^[0-9]+$ ]] || (( intervalo < 5 )); then
    echo "Use um intervalo mínimo de 5 segundos."
    exit 1
fi

echo
echo "ULTRON MONITOR INICIADO"
echo "Pressione CTRL+C para parar."
echo

trap 'echo "Monitor encerrado."; exit 0' INT TERM

while true; do
    DATA=$(date +"%Y%m%d_%H%M%S")
    ARQUIVO="$PASTA/MONITOR_$DATA.jpg"

    echo "Capturando: $DATA"

    if termux-camera-photo -c "$CAMERA" "$ARQUIVO"; then
        if python - "$ARQUIVO" <<'PY'
import sys
from PIL import Image

try:
    img = Image.open(sys.argv[1])
    img.verify()
    print("Imagem validada!")
except Exception:
    print("Imagem inválida!")
    sys.exit(1)
PY
        then
            echo "$DATA OK $ARQUIVO" >> "$LOG"
        else
            rm -f "$ARQUIVO"
            echo "$DATA ERRO" >> "$LOG"
        fi
    else
        echo "$DATA FALHA NA CAPTURA" >> "$LOG"
    fi

    sleep "$intervalo"
done
