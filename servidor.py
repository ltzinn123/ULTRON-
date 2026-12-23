from flask import Flask, request, jsonify, send_from_directory
from modulos.inteligencia import criar_cliente
from modulos.configuracao import carregar_configuracao, carregar_chave_api, carregar_chave_gemini
from modulos.processamento import processar_mensagem
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
from tempfile import NamedTemporaryFile
from modulos.visao import preparar_imagem, analisar_imagem, garantir_pasta_imagens, reconhecer_texto
from modulos.memoria_visual import registrar_analise
CONFIG = carregar_configuracao()
CHAVE = carregar_chave_api()
CHAVE_GEMINI = carregar_chave_gemini()

cliente = criar_cliente(CHAVE, CHAVE_GEMINI)

def falar(texto):
    import subprocess

    try:
        subprocess.Popen(
            ["termux-tts-speak", texto],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )
    except Exception as erro:
        print("ERRO NA SÍNTESE DE VOZ:", erro)


app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024

@app.route("/")
def inicio():
    return send_from_directory(app.root_path, "index.html")
@app.route("/conversar", methods=["POST"])
def conversar():
    dados = request.get_json(silent=True)

    if not isinstance(dados, dict):
        return jsonify({
            "erro": "Envie uma requisição JSON válida."
        }), 400

    mensagem = dados.get("mensagem")

    if not isinstance(mensagem, str) or not mensagem.strip():
        return jsonify({
            "erro": "A mensagem deve ser um texto não vazio."
        }), 400

    mensagem = mensagem.strip()

    try:
        texto = processar_mensagem(cliente, CONFIG, mensagem)
        return jsonify({"resposta": texto})

    except Exception as erro:
        print("ERRO:", erro)
        import traceback
        traceback.print_exc()
        return jsonify({
            "erro": "Não foi possível obter uma resposta da inteligência artificial."
        }), 500


@app.route("/analisar-imagem", methods=["POST"])
def rota_analisar_imagem():
    arquivo_temporario = None
    imagem_processada = None

    try:
        arquivo_upload = request.files.get("imagem")
        pergunta = request.form.get(
            "pergunta",
            "Descreva o que você consegue observar nesta imagem."
        ).strip()

        if arquivo_upload is None:
            return jsonify({"erro": "Nenhuma imagem foi enviada."}), 400

        if not arquivo_upload.filename:
            return jsonify({"erro": "Arquivo sem nome."}), 400

        nome = secure_filename(arquivo_upload.filename)

        if not nome:
            return jsonify({"erro": "Nome de arquivo inválido."}), 400

        with NamedTemporaryFile(
            suffix=".upload",
            dir=garantir_pasta_imagens(),
            delete=False
        ) as temporario:
            arquivo_temporario = temporario.name
            arquivo_upload.save(temporario)

        resultado = preparar_imagem(arquivo_temporario)

        imagem_processada = resultado["caminho"]

        resposta = analisar_imagem(
            cliente,
            CONFIG,
            imagem_processada,
            pergunta
        )

        try:
            registrar_analise(pergunta, resposta)
            print("ANÁLISE DE IMAGEM SALVA NA MEMÓRIA VISUAL.")
        except Exception as erro_memoria:
            print("ERRO AO SALVAR MEMÓRIA VISUAL:", erro_memoria)

        return jsonify({"resposta": resposta})

    except RequestEntityTooLarge:
        return jsonify({
            "erro": "A imagem ultrapassa o limite de 8 MB."
        }), 413

    except Exception as erro:
        print("ERRO NA ANÁLISE DE IMAGEM:", erro)
        import traceback
        traceback.print_exc()

        return jsonify({
            "erro": "Não foi possível analisar a imagem."
        }), 500

    finally:
        from pathlib import Path

        for caminho in (arquivo_temporario, imagem_processada):
            if caminho:
                try:
                    Path(caminho).unlink(missing_ok=True)
                except OSError as erro:
                    print("ERRO AO LIMPAR ARQUIVO:", erro)


@app.route("/reconhecer-texto", methods=["POST"])
def rota_reconhecer_texto():
    arquivo_temporario = None
    imagem_processada = None

    try:
        arquivo_upload = request.files.get("imagem")
        idioma = request.form.get("idioma", "por").strip()

        if arquivo_upload is None:
            return jsonify({"erro": "Nenhuma imagem foi enviada."}), 400

        if not arquivo_upload.filename:
            return jsonify({"erro": "Arquivo sem nome."}), 400

        nome = secure_filename(arquivo_upload.filename)

        if not nome:
            return jsonify({"erro": "Nome de arquivo inválido."}), 400

        with NamedTemporaryFile(
            suffix=".upload",
            dir=garantir_pasta_imagens(),
            delete=False
        ) as temporario:
            arquivo_temporario = temporario.name
            arquivo_upload.save(temporario)

        # OCR utiliza a imagem original, sem reduzir sua resolução.
        resposta = reconhecer_texto(
            arquivo_temporario,
            idioma
        )

        try:
            registrar_analise(
                "Reconhecimento OCR em " + idioma,
                resposta
            )
            print("RESULTADO OCR SALVO NA MEMÓRIA VISUAL.")
        except Exception as erro_memoria:
            print("ERRO AO SALVAR MEMÓRIA VISUAL:", erro_memoria)

        return jsonify({"resposta": resposta})

    except RequestEntityTooLarge:
        return jsonify({
            "erro": "A imagem ultrapassa o limite de 8 MB."
        }), 413

    except Exception as erro:
        print("ERRO NO RECONHECIMENTO OCR:", erro)
        import traceback
        traceback.print_exc()

        return jsonify({
            "erro": "Não foi possível reconhecer o texto da imagem."
        }), 500

    finally:
        from pathlib import Path

        for caminho in (arquivo_temporario, imagem_processada):
            if caminho:
                try:
                    Path(caminho).unlink(missing_ok=True)
                except OSError as erro:
                    print("ERRO AO LIMPAR ARQUIVO:", erro)


if __name__ == "__main__":
    print("ULTRON ONLINE - SERVIDOR INICIADO")
    app.run(host="127.0.0.1", port=5000)
