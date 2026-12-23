
window.pedidoNotificacoes = "";

window.receberNotificacoes = function(json) {
  const resposta = document.getElementById("resposta");
  const status = document.getElementById("status");

  try {
    const notificacoes = JSON.parse(json);
    const pedido = window.pedidoNotificacoes || "";
    window.pedidoNotificacoes = "";

    const normalizar = texto => String(texto || "")
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toLowerCase();

    const consulta = normalizar(pedido);

    let filtradas = notificacoes.slice().sort(
      (a, b) => Number(b.horario) - Number(a.horario)
    );

    if (consulta.includes("whatsapp")) {
      filtradas = filtradas.filter(item =>
        normalizar(item.aplicativo).includes("whatsapp") ||
        normalizar(item.titulo).includes("whatsapp")
      );
    }

    if (/\bhoje\b/.test(consulta)) {
      const agora = new Date();

      filtradas = filtradas.filter(item => {
        const data = new Date(Number(item.horario));

        return data.getDate() === agora.getDate() &&
          data.getMonth() === agora.getMonth() &&
          data.getFullYear() === agora.getFullYear();
      });
    }

    const ehContagem =
      /(quantos|quantas|numero|total)/.test(consulta);

    const ehUltima =
      /(ultima|mais recente)/.test(consulta);

    const ehLeitura =
      /(ler|leia|leitura)/.test(consulta);

    if (ehContagem) {
      const mensagem = "Encontrei " + filtradas.length +
        " notificações" +
        (consulta.includes("hoje") ? " hoje." : ".");

      resposta.textContent = mensagem;
      status.textContent = "CONTAGEM DE NOTIFICAÇÕES";
      falar(mensagem);
      return;
    }

    if (filtradas.length === 0) {
      const mensagem = "Não encontrei notificações correspondentes à sua consulta.";
      resposta.textContent = mensagem;
      status.textContent = "NENHUMA NOTIFICAÇÃO";
      falar(mensagem);
      return;
    }

    let selecionadas = ehUltima
      ? filtradas.slice(0, 1)
      : ehLeitura
        ? filtradas.slice(0, 5)
        : filtradas;

    resposta.textContent = selecionadas.map((item, indice) => {
      const horario = new Date(Number(item.horario))
        .toLocaleString("pt-BR");

      return (indice + 1) + ". Aplicativo: " + item.aplicativo +
        "\nTítulo: " + (item.titulo || "Sem título") +
        "\nMensagem: " + (item.texto || "Sem conteúdo") +
        "\nHorário: " + horario;
    }).join("\n\n");

    status.textContent = "NOTIFICAÇÕES CONSULTADAS";

    if (ehUltima) {
      const item = selecionadas[0];
      falar("A última notificação veio de " +
        item.aplicativo + ". " +
        (item.titulo || "") + ". " +
        (item.texto || "Sem conteúdo."));
    } else if (ehLeitura) {
      falar(selecionadas.map(item =>
        (item.titulo || "") + ". " +
        (item.texto || "Sem conteúdo")
      ).join(". Próxima notificação. "));
    } else {
      falar("Encontrei " + filtradas.length +
        " notificações. Os detalhes estão na tela.");
    }

  } catch (erro) {
    resposta.textContent = "Não foi possível exibir as notificações.";
    status.textContent = "ERRO";
  }
};

async function enviar() {
  const campo = document.getElementById("mensagem");
  const resposta = document.getElementById("resposta");
  const status = document.getElementById("status");
  const mensagem = campo.value.trim();

  if (!mensagem) return;

  if (/(notificaç|notificac|mensagens?.*whatsapp|whatsapp.*mensagens?)/i.test(mensagem)) {
    campo.value = "";

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.consultarNotificacoes === "function") {
      window.pedidoNotificacoes = mensagem;
      resposta.textContent = "Analisando suas notificações...";
      status.textContent = "CONSULTANDO NOTIFICAÇÕES";
      window.AndroidULTRON.consultarNotificacoes();
    } else {
      resposta.textContent = "Consulta de notificações indisponível.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }
    return;
  }

  if (/(quantos|quantas|numero|número|total).*(aplicativos|aplicativo|apps|app)|(aplicativos|aplicativo|apps|app).*(quantos|quantas|numero|número|total)/i.test(mensagem)) {
    campo.value = "";
    window.modoConsultaAplicativos = "quantidade";

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.listarAplicativosInstalados === "function") {
      resposta.textContent = "Contando aplicativos instalados...";
      status.textContent = "CONTANDO APLICATIVOS";
      window.AndroidULTRON.listarAplicativosInstalados();
    } else {
      window.modoConsultaAplicativos = null;
      resposta.textContent = "Consulta de aplicativos indisponível.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }
    return;
  }

  if (/(listar|liste|quais|mostrar|mostre|consultar).*(aplicativos|aplicativo|apps|app)|(aplicativos|aplicativo|apps|app).*(instalados|instalado|lista|listar|quais)/i.test(mensagem)) {
    campo.value = "";

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.listarAplicativosInstalados === "function") {
      resposta.textContent = "Consultando aplicativos instalados...";
      status.textContent = "CONSULTANDO APLICATIVOS";
      window.AndroidULTRON.listarAplicativosInstalados();
    } else {
      resposta.textContent = "A consulta de aplicativos não está disponível.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }
    return;
  }


  if (/(modelo|fabricante|versao do android|versão do android|nivel da bateria|nível da bateria|porcentagem da bateria|quanto.*bateria|informacoes.*celular|informações.*celular)/i.test(mensagem)) {
    campo.value = "";

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.consultarInformacoesDispositivo === "function") {
      resposta.textContent = "Consultando informações do dispositivo...";
      status.textContent = "CONSULTANDO DISPOSITIVO";
      window.AndroidULTRON.consultarInformacoesDispositivo();
    } else {
      resposta.textContent = "Consulta de informações indisponível.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }
    return;
  }


  if (/(wi-?fi|internet|conexao|conexão|conectado|conectada|rede)/i.test(mensagem)) {
    campo.value = "";

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.consultarConexaoRede === "function") {
      resposta.textContent = "Consultando conexão de rede...";
      status.textContent = "CONSULTANDO REDE";
      window.AndroidULTRON.consultarConexaoRede();
    } else {
      resposta.textContent = "Consulta de rede indisponível.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }
    return;
  }

  if (/(aumentar|aumente|subir|suba|diminuir|diminua|baixar|baixe|maximo|maxim[oô]|mínimo|minimo).*(brilho)|(brilho).*(aumentar|aumente|subir|suba|diminuir|diminua|baixar|baixe|maximo|maxim[oô]|mínimo|minimo)|^(ultron[\s,]*)?(brilho no máximo|brilho no minimo)$/i.test(mensagem)) {
    campo.value = "";

    let acao = "aumentar";

    if (/(máximo|maximo)/i.test(mensagem)) {
      acao = "maximo";
    } else if (/(mínimo|minimo)/i.test(mensagem)) {
      acao = "minimo";
    } else if (/(diminuir|diminua|baixar|baixe)/i.test(mensagem)) {
      acao = "diminuir";
    }

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.controlarBrilho === "function") {
      resposta.textContent = "Ajustando o brilho...";
      status.textContent = "CONTROLANDO BRILHO";
      window.AndroidULTRON.controlarBrilho(acao);
    } else {
      resposta.textContent = "Controle de brilho indisponível.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }
    return;
  }

  if (/(aumentar|aumente|subir|suba|diminuir|diminua|baixar|baixe|maximo|maximo|maxim[oô]|mínimo|minimo).*(volume)|(volume).*(aumentar|aumente|subir|suba|diminuir|diminua|baixar|baixe|maximo|maxim[oô]|mínimo|minimo)|^(ultron[\s,]*)?(volume no máximo|volume no minimo)$/i.test(mensagem)) {
    campo.value = "";

    let acao = "aumentar";

    if (/(máximo|maximo)/i.test(mensagem)) {
      acao = "maximo";
    } else if (/(mínimo|minimo)/i.test(mensagem)) {
      acao = "minimo";
    } else if (/(diminuir|diminua|baixar|baixe)/i.test(mensagem)) {
      acao = "diminuir";
    }

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.controlarVolume === "function") {
      resposta.textContent = "Ajustando o volume...";
      status.textContent = "CONTROLANDO VOLUME";
      window.AndroidULTRON.controlarVolume(acao);
    } else {
      resposta.textContent = "Controle de volume indisponível.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }
    return;
  }

  if (/^(ultron[\s,]*)?(abrir|abra|abre|iniciar|inicie|executar|execute)\s+/i.test(mensagem)
      && !/bluetooth/i.test(mensagem)) {
    campo.value = "";

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.abrirAplicativo === "function") {
      resposta.textContent = "Preparando abertura do aplicativo...";
      status.textContent = "ABRINDO APLICATIVO";
      window.AndroidULTRON.abrirAplicativo(mensagem);
    } else {
      resposta.textContent = "A função de abertura de aplicativos não está disponível.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }
    return;
  }




  if (/(listar|quais|mostrar|consultar).*(dispositivo|bluetooth)|(dispositivo|bluetooth).*(paread|listar|quais|mostrar|consultar)/i.test(mensagem)) {
    campo.value = "";

    if (window.AndroidULTRON &&
        typeof window.AndroidULTRON.listarDispositivosPareados === "function") {
      resposta.textContent = "Consultando dispositivos pareados...";
      status.textContent = "CONSULTANDO BLUETOOTH";
      window.AndroidULTRON.listarDispositivosPareados();
    } else {
      resposta.textContent = "Função de consulta de dispositivos indisponível.";
      status.textContent = "FALHA NA INTEGRAÇÃO";
    }
    return;
  }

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


window.receberDispositivosBluetooth = function(dados) {
  const resposta = document.getElementById("resposta");
  const status = document.getElementById("status");

  try {
    const dispositivos = JSON.parse(dados);
    const nomes = dispositivos.map(item => item.nome);

    if (nomes.length === 0) {
      resposta.textContent = "Nenhum dispositivo pareado foi encontrado.";
      status.textContent = "CONSULTA CONCLUÍDA";
      falar("Não encontrei dispositivos Bluetooth pareados.");
      return;
    }

    const mensagem = "Dispositivos pareados: " + nomes.join(", ");
    resposta.textContent = mensagem;
    status.textContent = nomes.length + " DISPOSITIVO(S) ENCONTRADO(S)";
    falar(mensagem);

  } catch (erro) {
    resposta.textContent = "Não foi possível interpretar a lista de dispositivos.";
    status.textContent = "ERRO NA CONSULTA";
    falar("Ocorreu um erro ao consultar os dispositivos pareados.");
  }
};



window.receberAplicativosInstalados = function(nomes) {
  console.log("DIAGNOSTICO CONTAGEM:", window.modoConsultaAplicativos, Array.isArray(nomes), nomes.length);
  if (window.modoConsultaAplicativos === "quantidade") {
    window.modoConsultaAplicativos = null;
    const total = Array.isArray(nomes) ? nomes.length : 0;
    const mensagem = "Você tem " + total + " aplicativos instalados.";
    document.getElementById("resposta").textContent = mensagem;
    document.getElementById("status").textContent = "CONTAGEM CONCLUÍDA";
    falar(mensagem);
    return;
  }


  const resposta = document.getElementById("resposta");
  const status = document.getElementById("status");

  if (!Array.isArray(nomes) || nomes.length === 0) {
    resposta.textContent = "Nenhum aplicativo com inicialização disponível foi encontrado.";
    status.textContent = "CONSULTA CONCLUÍDA";
    falar("Não encontrei aplicativos disponíveis.");
    return;
  }

  const mensagem = "Encontrei " + nomes.length +
    " aplicativos instalados: " + nomes.join(", ");

  resposta.textContent = mensagem;
  status.textContent = nomes.length + " APLICATIVOS ENCONTRADOS";
  falar(mensagem);
};

window.receberAcaoAndroid = function(mensagem) {
  document.getElementById("resposta").textContent = mensagem;
  document.getElementById("status").textContent = "ULTRON ONLINE";
};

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
