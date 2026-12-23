#!/data/data/com.termux/files/usr/bin/bash

PASTA="$HOME/ULTRON"
cd "$PASTA" || exit 1

while true; do
    echo ""
    echo "================================"
    echo "       ULTRON CONTROL CENTER"
    echo "================================"
    echo "1 - Iniciar assistente ULTRON"
    echo "2 - Capturar fotografia"
    echo "3 - Iniciar monitoramento"
    echo "4 - Abrir armazenamento"
    echo "5 - Iniciar servidor web"
    echo "0 - Encerrar"
    echo "================================"

    read -r -p "Escolha uma opção: " opcao

    case "$opcao" in
        1) python main.py ;;
        2) bash capturar.sh ;;
        3) bash monitor.sh ;;
        4) bash storage.sh ;;
        5) python servidor.py ;;
        0)
            echo "ULTRON CONTROL CENTER encerrado."
            exit 0
            ;;
        *)
            echo "Opção inválida."
            ;;
    esac

    echo ""
    read -r -p "Pressione Enter para voltar ao menu..."
done
