import os
import yaml
from dotenv import load_dotenv


PASTA_PROJETO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ARQUIVO_CONFIG = os.path.join(
    PASTA_PROJETO,
    "configuracoes",
    "config.yaml"
)


def carregar_configuracao():
    with open(ARQUIVO_CONFIG, "r", encoding="utf-8") as arquivo:
        return yaml.safe_load(arquivo)


def carregar_chave_api():
    load_dotenv(os.path.join(PASTA_PROJETO, ".env"))
    return os.getenv("OPENAI_API_KEY")
