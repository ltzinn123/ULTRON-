def limpar_historico(historico):
    return [
        mensagem for mensagem in historico
        if mensagem.get("role") in ("user", "assistant")
    ]


def adicionar_mensagem(historico, role, conteudo):
    historico.append({
        "role": role,
        "content": conteudo
    })
    return historico


def obter_mensagens_recentes(historico, limite=20):
    return historico[-limite:]


def obter_historico_antigo(historico, limite=20):
    return historico[:-limite]


def reduzir_historico(historico, limite=20):
    return historico[-limite:]
