def limpar_historico(historico):
    if not isinstance(historico, list):
        return []

    historico_limpo = []

    for mensagem in historico:
        if not isinstance(mensagem, dict):
            continue

        role = mensagem.get("role")
        conteudo = mensagem.get("content")

        if role not in ("user", "assistant"):
            continue

        if not isinstance(conteudo, str) or not conteudo.strip():
            continue

        historico_limpo.append({
            "role": role,
            "content": conteudo
        })

    return historico_limpo


def adicionar_mensagem(historico, role, conteudo):
    if not isinstance(historico, list):
        raise TypeError("O histórico deve ser uma lista.")

    if role not in ("user", "assistant"):
        raise ValueError("Papel de mensagem inválido.")

    if not isinstance(conteudo, str) or not conteudo.strip():
        raise ValueError("O conteúdo da mensagem deve ser um texto não vazio.")

    historico.append({
        "role": role,
        "content": conteudo
    })

    return historico


def obter_mensagens_recentes(historico, limite=20):
    historico = limpar_historico(historico)

    if not isinstance(limite, int) or isinstance(limite, bool) or limite < 0:
        raise ValueError("O limite deve ser um número inteiro maior ou igual a zero.")

    if limite == 0:
        return []

    return historico[-limite:]


def obter_historico_antigo(historico, limite=20):
    historico = limpar_historico(historico)

    if not isinstance(limite, int) or isinstance(limite, bool) or limite < 0:
        raise ValueError("O limite deve ser um número inteiro maior ou igual a zero.")

    if limite == 0:
        return historico

    return historico[:-limite]


def reduzir_historico(historico, limite=20):
    return obter_mensagens_recentes(historico, limite)
