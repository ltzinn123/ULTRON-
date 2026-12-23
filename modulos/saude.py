from modulos.diagnostico import executar_diagnostico


ORDEM_GRAVIDADE = {
    "CRÍTICA": 4,
    "ALTA": 3,
    "MÉDIA": 2,
    "BAIXA": 1,
}


def classificar_problema(nome, status):
    if status in (
        "JSON CORROMPIDO",
        "ESTRUTURA INVÁLIDA",
        "YAML INVÁLIDO",
        "CONFIGURAÇÃO INVÁLIDA",
        "ERRO DE LEITURA",
    ):
        return "CRÍTICA"

    if status in (
        "AUSENTE",
        "ARQUIVO AUSENTE",
        "INDISPONÍVEL",
        "MODELO DE IA NÃO CONFIGURADO",
    ):
        if nome.startswith("modulos."):
            return "ALTA"

        if nome in (
            "Perfil",
            "Histórico",
            "Resumo da memória",
            "Planos",
            "Conhecimento",
            "YAML",
        ):
            return "ALTA"

        return "MÉDIA"

    return None


def analisar_saude():
    relatorio = executar_diagnostico()
    problemas = []

    for linha in relatorio.splitlines():
        if ": " not in linha:
            continue

        nome, status = linha.split(": ", 1)
        status = status.strip()

        # Dependência legada, não usada pelo servidor modular.
        if nome == "openai":
            continue

        gravidade = classificar_problema(nome, status)

        if gravidade:
            problemas.append({
                "componente": nome,
                "status": status,
                "gravidade": gravidade,
            })

    # Verifica os erros e avisos da base de conhecimento.
    for linha in relatorio.splitlines():
        if linha.startswith("Erros: "):
            quantidade = int(linha.split(": ", 1)[1])

            if quantidade > 0:
                problemas.append({
                    "componente": "Base de conhecimento",
                    "status": f"{quantidade} erro(s)",
                    "gravidade": "ALTA",
                })

        elif linha.startswith("Avisos: "):
            quantidade = int(linha.split(": ", 1)[1])

            if quantidade > 0:
                problemas.append({
                    "componente": "Base de conhecimento",
                    "status": f"{quantidade} aviso(s)",
                    "gravidade": "MÉDIA",
                })

    return problemas


def gerar_relatorio_saude():
    problemas = analisar_saude()

    problemas.sort(
        key=lambda item: ORDEM_GRAVIDADE[item["gravidade"]],
        reverse=True,
    )

    linhas = [
        "ANÁLISE INTELIGENTE DE SAÚDE DO ULTRON",
        "=" * 42,
    ]

    if not problemas:
        linhas.extend([
            "Estado geral: SAUDÁVEL",
            "Problemas encontrados: 0",
            "",
            "Todos os componentes verificados estão funcionando.",
        ])

        return "\n".join(linhas)

    gravidade_geral = problemas[0]["gravidade"]

    linhas.append(f"Estado geral: {gravidade_geral}")
    linhas.append(f"Problemas encontrados: {len(problemas)}")
    linhas.append("")

    for problema in problemas:
        linhas.append(
            f"[{problema['gravidade']}] "
            f"{problema['componente']}"
        )
        linhas.append(f"Status: {problema['status']}")

        linhas.append(
            "Recomendação: verificar o componente e corrigir "
            "a causa antes de continuar."
        )
        linhas.append("")

    linhas.append("Análise concluída.")
    linhas.append("Nenhum arquivo foi alterado.")

    return "\n".join(linhas)
