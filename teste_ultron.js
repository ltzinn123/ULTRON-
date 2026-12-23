async function enviar() {
  const campo = document.getElementById("mensagem");
  const resposta = document.getElementById("resposta");
  const status = document.getElementById("status");
  const mensagem = campo.value.trim();

  if (!mensagem) return;

  if (/bluetooth/i.test(mensagem) &&
      /abrir|configura|ativar|ligar/i.test(mensagem)) {

    campo.value = "";

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.abrirConfiguracoesBluetooth === "function") {

      resposta.textContent = "Abrindo configurações do Bluetooth...";
      status.textContent = "ABRINDO CONFIGURAÇÕES";
      window.AndroidULTRON.abrirConfiguracoesBluetooth();

    } else {
      resposta.textContent = "ERRO: função Bluetooth não disponível no Android.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }

    return;
  }

  if (/bluetooth/i.test(mensagem) &&
      /ligad|desligad|estado|status|ativad|desativad/i.test(mensagem)) {
    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.consultarBluetooth === "function") {
      resposta.textContent = "Consultando o Bluetooth...";
      status.textContent = "VERIFICANDO BLUETOOTH";
      campo.value = "";
      window.AndroidULTRON.consultarBluetooth();
      return;
    }
  }

  resposta.textContent = "ULTRON está pensando...";
  status.textContent = "PROCESSANDO";
  campo.value = "";

  try {
    const conexao = await fetch("/conversar", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({mensagem})
    });

    const dados = await conexao.json();

    if (!conexao.ok) {
      throw new Error(dados.erro || "Erro na conexão");
    }

    resposta.textContent = dados.resposta;
    status.textContent = "ULTRON ONLINE";
    falar(dados.resposta);

  } catch (erro) {
    resposta.textContent = "Erro: " + erro.message;
    status.textContent = "ERRO NA CONEXÃO";
  }
}

function abrirCamera() {
  const campo = document.getElementById("arquivoImagem");
  campo.setAttribute("capture", "environment");
  campo.click();
}

function escolherImagem() {
  const campo = document.getElementById("arquivoImagem");
  campo.removeAttribute("capture");
  campo.click();
}

function mostrarImagem() {
  const arquivo = document.getElementById("arquivoImagem").files[0];
  const previa = document.getElementById("previa");
  const resposta = document.getElementById("respostaVisao");

  if (!arquivo) return;

  if (!arquivo.type.startsWith("image/")) {
    resposta.textContent = "Selecione um arquivo de imagem válido.";
    return;
  }

  previa.src = URL.createObjectURL(arquivo);
  previa.style.display = "block";
  resposta.textContent = "Imagem carregada. Pronta para análise.";
}

async function analisarImagem() {
  const arquivo = document.getElementById("arquivoImagem").files[0];
  const pergunta = document.getElementById("perguntaVisao").value.trim();
  const resposta = document.getElementById("respostaVisao");
  const status = document.getElementById("status");
  const botao = document.getElementById("analisarBtn");

  if (!arquivo) {
    resposta.textContent = "Primeiro capture ou escolha uma imagem.";
    return;
  }

  const dados = new FormData();
  dados.append("imagem", arquivo);
  dados.append("pergunta", pergunta);

  botao.disabled = true;
  resposta.textContent = "ULTRON está analisando a imagem...";
  status.textContent = "ANALISANDO IMAGEM";

  try {
    const conexao = await fetch("/analisar-imagem", {
      method: "POST",
      body: dados
    });

    const resultado = await conexao.json();

    if (!conexao.ok) {
      throw new Error(resultado.erro || "Falha na análise");
    }

    resposta.textContent = resultado.resposta;
    status.textContent = "ULTRON ONLINE";
    falar(resultado.resposta);

  } catch (erro) {
    resposta.textContent = "Erro: " + erro.message;
    status.textContent = "ERRO NA ANÁLISE";
  } finally {
    botao.disabled = false;
  }
}

function ouvir() {
  if (window.AndroidULTRON &&
      typeof window.AndroidULTRON.ouvir === "function") {
    document.getElementById("status").textContent =
      "INICIANDO MICROFONE...";
    window.AndroidULTRON.ouvir();
    return;
  }

  const Reconhecimento =
    window.SpeechRecognition ||
    window.webkitSpeechRecognition;

  if (!Reconhecimento) {
    document.getElementById("status").textContent =
      "Reconhecimento de voz indisponível.";
    return;
  }

  const voz = new Reconhecimento();
  voz.lang = "pt-BR";
  voz.continuous = false;
  voz.interimResults = false;

  document.getElementById("status").textContent =
    "ESTOU OUVINDO...";

  voz.onresult = function(e) {
    const mensagem = e.results[0][0].transcript.trim();
    document.getElementById("mensagem").value = mensagem;
    if (mensagem) enviar();
  };

  voz.onend = function() {
    if (document.getElementById("status").textContent ===
        "ESTOU OUVINDO...") {
      document.getElementById("status").textContent =
        "SISTEMA AGUARDANDO";
    }
  };

  voz.onerror = function(e) {
    document.getElementById("status").textContent =
      "ERRO DE VOZ: " + e.error;
  };

  voz.start();
}

window.receberBluetooth = function(mensagem) {
  const resposta = document.getElementById("resposta");
  const status = document.getElementById("status");

  resposta.textContent = mensagem;
  status.textContent = "ULTRON ONLINE";
  falar(mensagem);
};

window.receberTranscricao = function(mensagem) {
  document.getElementById("mensagem").value = mensagem;
  if (mensagem.trim()) enviar();
};

window.atualizarStatus = function(texto) {
  document.getElementById("status").textContent = texto;
};

window.erroReconhecimento = function(texto) {
  document.getElementById("status").textContent = texto;
};

function falar(texto) {
  if (window.AndroidULTRON &&
      typeof window.AndroidULTRON.falar === "function") {
    document.getElementById("status").textContent =
      "ULTRON FALANDO";
    window.AndroidULTRON.falar(texto);
    return;
  }

  if (!("speechSynthesis" in window)) {
    document.getElementById("status").textContent =
      "ÁUDIO NÃO SUPORTADO";
    return;
  }

  window.speechSynthesis.cancel();

  const voz = new SpeechSynthesisUtterance(texto);
  voz.lang = "pt-BR";
  voz.rate = 1;
  voz.pitch = 1;

  voz.onstart = function() {
    document.getElementById("status").textContent =
      "ULTRON FALANDO";
  };

  voz.onend = function() {
    document.getElementById("status").textContent =
      "ULTRON ONLINE";
  };

  voz.onerror = function(e) {
    document.getElementById("status").textContent =
      "ERRO NO ÁUDIO: " + e.error;
  };

  window.speechSynthesis.speak(voz);
}
