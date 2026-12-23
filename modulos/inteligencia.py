import json
from types import SimpleNamespace
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError


def criar_cliente(chave_openrouter, chave_gemini=None):
    if not chave_openrouter and not chave_gemini:
        raise SystemExit("ERRO: nenhuma chave de API foi encontrada.")

    return {
        "provedores": [
            {
                "nome": "OpenRouter",
                "api_key": chave_openrouter,
                "base_url": "https://openrouter.ai/api/v1",
                "modelo": None
            },
            {
                "nome": "Gemini",
                "api_key": chave_gemini,
                "base_url": "https://generativelanguage.googleapis.com/v1beta",
                "modelo": "gemini-3.1-flash-lite"
            }
        ]
    }


def _consultar_gemini(provedor, temperatura, max_tokens, mensagens):
    conteudos = []
    instrucoes_sistema = []

    for mensagem in mensagens:
        papel = mensagem.get("role", "user")
        conteudo = mensagem.get("content", "")

        if isinstance(conteudo, list):
            partes = []

            for item in conteudo:
                if isinstance(item, dict) and item.get("type") == "image_url":
                    imagem_url = item.get("image_url", {})
                    if isinstance(imagem_url, dict):
                        imagem_url = imagem_url.get("url", "")

                    if not isinstance(imagem_url, str) or not imagem_url.startswith("data:"):
                        raise ValueError(
                            "Imagem do Gemini precisa estar em formato Base64."
                        )

                    cabecalho, separador, dados_base64 = imagem_url.partition(",")

                    if not separador or not dados_base64:
                        raise ValueError("Dados da imagem inválidos.")

                    cabecalho = cabecalho[5:]
                    componentes = cabecalho.split(";")
                    mime_type = componentes[0]

                    if (
                        not mime_type.startswith("image/")
                        or "base64" not in componentes[1:]
                    ):
                        raise ValueError("Formato Base64 de imagem inválido.")

                    partes.append({
                        "inline_data": {
                            "mime_type": mime_type,
                            "data": dados_base64
                        }
                    })

                elif isinstance(item, dict) and "text" in item:
                    partes.append({"text": str(item["text"])})

                else:
                    partes.append({"text": str(item)})

        else:
            partes = [{"text": str(conteudo)}]

        if papel == "system":
            texto_sistema = "\n".join(
                parte["text"]
                for parte in partes
                if "text" in parte
            )
            if texto_sistema:
                instrucoes_sistema.append(texto_sistema)
        else:
            conteudos.append({
                "role": "model" if papel == "assistant" else "user",
                "parts": partes
            })

    dados = {
        "contents": conteudos,
        "generationConfig": {
            "temperature": temperatura,
            "maxOutputTokens": max(max_tokens, 512)
        }
    }

    if instrucoes_sistema:
        dados["systemInstruction"] = {
            "parts": [{"text": "\n".join(instrucoes_sistema)}]
        }

    modelo = provedor["modelo"]
    requisicao = Request(
        f"{provedor['base_url']}/models/{modelo}:generateContent",
        data=json.dumps(dados).encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "x-goog-api-key": provedor["api_key"]
        },
        method="POST"
    )

    with urlopen(requisicao, timeout=15) as resposta_http:
        resultado = json.loads(resposta_http.read().decode("utf-8"))

    candidatos = resultado.get("candidates", [])
    if not candidatos:
        detalhe = resultado.get("promptFeedback", {})
        raise ValueError(f"Gemini sem candidatos: {detalhe}")

    candidato = candidatos[0]
    partes = candidato.get("content", {}).get("parts", [])
    texto = "".join(
        parte.get("text", "")
        for parte in partes
        if isinstance(parte, dict)
    ).strip()

    if not texto:
        motivo = candidato.get("finishReason", "DESCONHECIDO")
        raise ValueError(f"Gemini não gerou texto. Motivo: {motivo}")

    motivo = candidato.get("finishReason", "DESCONHECIDO")

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(content=texto),
                finish_reason=motivo
            )
        ]
    )

def _consultar_provedor(provedor, modelo, temperatura, max_tokens, mensagens):
    if provedor["nome"] == "Gemini":
        return _consultar_gemini(
            provedor, temperatura, max_tokens, mensagens
        )

    dados = {
        "model": provedor["modelo"] or modelo,
        "temperature": temperatura,
        "max_tokens": max_tokens,
        "messages": mensagens
    }

    requisicao = Request(
        f"{provedor['base_url']}/chat/completions",
        data=json.dumps(dados).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {provedor['api_key']}",
            "Content-Type": "application/json",
            "HTTP-Referer": "http://localhost",
            "X-Title": "ULTRON"
        },
        method="POST"
    )

    with urlopen(requisicao, timeout=30) as resposta_http:
        resultado = json.loads(resposta_http.read().decode("utf-8"))

    if "choices" not in resultado or not resultado["choices"]:
        raise ValueError("Resposta inválida do provedor.")

    return SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content=opcao["message"].get("content")
                ),
                finish_reason=opcao.get("finish_reason", "DESCONHECIDO")
            )
            for opcao in resultado["choices"]
        ]
    )


def gerar_resposta(cliente, modelo, temperatura, max_tokens, mensagens):
    provedores = cliente["provedores"]
    erros = []

    for provedor in provedores:
        if not provedor["api_key"]:
            continue

        try:
            resposta = _consultar_provedor(
                provedor,
                modelo,
                temperatura,
                max_tokens,
                mensagens
            )

            print(f"ULTRON: resposta recebida de {provedor['nome']}.")
            return resposta

        except HTTPError as erro:
            detalhe = erro.read().decode("utf-8", errors="replace")

            if erro.code not in (408, 429, 500, 502, 503, 504):
                erros.append(
                    f"{provedor['nome']}: HTTP {erro.code}: {detalhe[:300]}"
                )
                if provedor["nome"] == "Gemini":
                    break
                continue

            erros.append(f"{provedor['nome']}: HTTP {erro.code}")

        except (URLError, TimeoutError, OSError) as erro:
            erros.append(
                f"{provedor['nome']}: falha de conexão ({erro})"
            )

        except Exception as erro:
            erros.append(
                f"{provedor['nome']}: {type(erro).__name__}: {erro}"
            )

    raise RuntimeError(
        "Todos os provedores de IA falharam. " + " | ".join(erros)
    )
