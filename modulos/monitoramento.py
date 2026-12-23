import json
import os
import threading
from collections import deque
from datetime import datetime

from modulos.saude import analisar_saude, ORDEM_GRAVIDADE


ARQUIVO_LOG = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "logs",
    "monitoramento_saude.jsonl"
)

INTERVALO_PADRAO = 300

_lock = threading.Lock()
_evento_parada = None
_thread_monitor = None
_ultima_verificacao = None
_ultimo_estado = None
_intervalo_atual = INTERVALO_PADRAO


def registrar_verificacao(problemas):
    global _ultima_verificacao, _ultimo_estado

    agora = datetime.now().astimezone().isoformat(timespec="seconds")

    if problemas:
        problemas.sort(
            key=lambda item: ORDEM_GRAVIDADE[item["gravidade"]],
            reverse=True
        )
        estado = problemas[0]["gravidade"]
    else:
        estado = "SAUDÁVEL"

    registro = {
        "data": agora,
        "estado": estado,
        "quantidade_problemas": len(problemas),
        "problemas": problemas
    }

    os.makedirs(os.path.dirname(ARQUIVO_LOG), exist_ok=True)

    with open(ARQUIVO_LOG, "a", encoding="utf-8") as arquivo:
        arquivo.write(json.dumps(registro, ensure_ascii=False) + "\n")

    with _lock:
        _ultima_verificacao = agora
        _ultimo_estado = estado

    print(f"[ULTRON MONITOR] {agora} - {estado}")


def executar_verificacao():
    try:
        problemas = analisar_saude()
        registrar_verificacao(problemas)
    except Exception as erro:
        print("[ULTRON MONITOR] ERRO:", erro)

        try:
            registrar_verificacao([{
                "componente": "Monitoramento",
                "status": str(erro),
                "gravidade": "CRÍTICA"
            }])
        except Exception as erro_log:
            print("[ULTRON MONITOR] FALHA AO REGISTRAR:", erro_log)


def _ciclo_monitoramento(evento, intervalo):
    while not evento.is_set():
        executar_verificacao()

        if evento.wait(intervalo):
            break


def iniciar_monitoramento(intervalo=INTERVALO_PADRAO):
    global _evento_parada, _thread_monitor, _intervalo_atual

    if not isinstance(intervalo, int) or not 30 <= intervalo <= 86400:
        return "Intervalo inválido. Utilize entre 30 e 86400 segundos."

    with _lock:
        if _thread_monitor is not None and _thread_monitor.is_alive():
            return "O monitoramento já está em execução."

        _evento_parada = threading.Event()
        _intervalo_atual = intervalo

        _thread_monitor = threading.Thread(
            target=_ciclo_monitoramento,
            args=(_evento_parada, intervalo),
            name="ULTRON-Monitor-Saude",
            daemon=True
        )

        _thread_monitor.start()

    return (
        "MONITORAMENTO DO ULTRON INICIADO.\n"
        "Primeira verificação em andamento.\n"
        f"Próximas verificações a cada {intervalo} segundos.\n"
        "O monitor funciona em segundo plano."
    )


def parar_monitoramento():
    global _evento_parada

    with _lock:
        if _thread_monitor is None or not _thread_monitor.is_alive():
            return "O monitoramento já está parado."

        _evento_parada.set()
        thread = _thread_monitor

    thread.join(timeout=3)

    if thread.is_alive():
        return "Solicitação de parada enviada. A verificação atual ainda está terminando."

    return "MONITORAMENTO DO ULTRON PARADO."


def obter_status_monitoramento():
    with _lock:
        ativo = (
            _thread_monitor is not None
            and _thread_monitor.is_alive()
        )
        ultima = _ultima_verificacao
        estado = _ultimo_estado
        intervalo = _intervalo_atual

    linhas = [
        "STATUS DO MONITORAMENTO DO ULTRON",
        f"Monitoramento: {'ATIVO' if ativo else 'PARADO'}",
        f"Intervalo: {intervalo} segundos",
        f"Última verificação: {ultima or 'Nenhuma'}",
        f"Último estado: {estado or 'Ainda não verificado'}"
    ]

    return "\n".join(linhas)


def consultar_historico_monitoramento(limite=10):
    if not isinstance(limite, int) or not 1 <= limite <= 100:
        return "Limite inválido. Utilize entre 1 e 100 registros."

    if not os.path.isfile(ARQUIVO_LOG):
        return "Ainda não existe histórico de monitoramento."

    try:
        with open(ARQUIVO_LOG, "r", encoding="utf-8") as arquivo:
            registros = deque(arquivo, maxlen=limite)

        if not registros:
            return "Ainda não existe histórico de monitoramento."

        linhas = ["HISTÓRICO DE SAÚDE DO ULTRON"]

        for linha in registros:
            registro = json.loads(linha)
            linhas.append(
                f"{registro['data']} | "
                f"{registro['estado']} | "
                f"Problemas: {registro['quantidade_problemas']}"
            )

        return "\n".join(linhas)

    except (OSError, ValueError, KeyError) as erro:
        return f"Não foi possível consultar o histórico: {erro}"
