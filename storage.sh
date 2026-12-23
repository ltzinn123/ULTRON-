#!/data/data/com.termux/files/usr/bin/bash

PASTA="$HOME/ULTRON/capturas"

while true; do
    clear
    echo "========================"
    echo "    ULTRON STORAGE"
    echo "========================"
    echo "1 - Listar fotografias"
    echo "2 - Quantidade de fotos"
    echo "3 - Espaço ocupado"
    echo "4 - Abrir última foto"
    echo "0 - Sair"

    read -r -p "Escolha: " op

    case "$op" in
      1) ls -lht "$PASTA"/*.jpg 2>/dev/null ;;
      2) find "$PASTA" -maxdepth 1 -name '*.jpg' | wc -l ;;
      3) du -sh "$PASTA" ;;
      4)
        foto=$(find "$PASTA" -maxdepth 1 -name '*.jpg' -printf '%T@ %p\n' 2>/dev/null | sort -nr | head -n 1 | cut -d' ' -f2-)
        if [ -n "$foto" ]; then
            termux-open "$foto"
        else
            echo "Nenhuma fotografia encontrada."
        fi
        ;;
      0) exit 0 ;;
      *) echo "Opção inválida" ;;
    esac

    read -r -p "Pressione Enter para continuar..."
done
