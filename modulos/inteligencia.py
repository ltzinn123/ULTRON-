import json
from types import SimpleNamespace
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


def criar_cliente(chave):
    if not chave:
        raise SystemExit("ERRO: chave da API não encontrada.")

    return {
        "api_key": chave,
        "base_url": "https://openrouter.ai/api/v1"
    }


def gerar_resposta(cliente, modelo, temperatura, max_tokens, mensagens):
    dados = {
        "model": modelo,
        "temperature": temperatura,
        "max_tokens": max_tokens,
        "messages": mensagens
    }

    corpo = json.dumps(dados).encode("utf-8")

    requisicao = Request(
        f"{cliente['base_url']}/chat/completions",
        data=corpo,
        headers={
            "Authorization": f"Bearer {cliente['api_key']}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "ULTRON"
        },
        method="POST"
    )

    try:
        with urlopen(requisicao, timeout=90) as resposta_http:
            resultado = json.loads(
                resposta_http.read().decode("utf-8")
            )

    except HTTPError as erro:
        detalhe = erro.read().decode("utf-8", errors="replace")
        raise RuntimeError(
            f"Erro da OpenRouter (HTTP {erro.code}): {detalhe}"
        ) from erro

    except URLError as erro:
        raise RuntimeError(
            f"Falha de conexão com a OpenRouter: {erro}"
        ) from erro

    if "choices" not in resultado or not resultado["choices"]:
        raise ValueError(
            f"Resposta inválida da OpenRouter: {resultado}"
        )

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=opcao["message"].get("content")
                )
            )
            for opcao in resultado["choices"]
        ]
    )
