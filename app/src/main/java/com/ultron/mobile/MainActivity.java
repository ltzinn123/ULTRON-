package com.ultron.mobile;

import android.Manifest;
import android.app.Activity;
import android.net.Uri;
import android.net.wifi.WifiManager;
import android.net.NetworkCapabilities;
import android.net.Network;
import android.net.ConnectivityManager;
import android.content.Intent;
import android.content.Context;
import android.content.ComponentName;
import android.bluetooth.BluetoothDevice;
import android.bluetooth.BluetoothAdapter;
import android.bluetooth.BluetoothManager;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.provider.MediaStore;
import android.provider.Settings;
import android.os.Bundle;
import android.os.BatteryManager;
import android.os.Build;
import android.os.Handler;
import android.os.Looper;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.speech.tts.TextToSpeech;
import android.webkit.JavascriptInterface;
import android.media.AudioManager;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebChromeClient;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.Collections;
import java.text.Normalizer;
import java.util.List;
import java.util.Locale;
import java.util.Set;

public class MainActivity extends Activity {

    private static final int PEDIDO_MICROFONE = 1001;
    private static final int PEDIDO_BLUETOOTH = 1002;
    private static final int PEDIDO_DISPOSITIVOS = 1003;

    private WebView navegador;
    private TextToSpeech sintetizador;
    private SpeechRecognizer reconhecedor;

    private boolean vozPronta = false;
    private String textoPendente = "";

    @Override
    protected void onCreate(Bundle estado) {
        super.onCreate(estado);

        sintetizador = new TextToSpeech(this, status -> {
            if (status == TextToSpeech.SUCCESS) {
                int resultado = sintetizador.setLanguage(
                    Locale.forLanguageTag("pt-BR")
                );

                sintetizador.setSpeechRate(0.85f);
                sintetizador.setPitch(1.0f);

                sintetizador.setOnUtteranceProgressListener(
                    new android.speech.tts.UtteranceProgressListener() {
                        @Override
                        public void onStart(String utteranceId) {
                        }

                        @Override
                        public void onDone(String utteranceId) {
                            if ("ultron-voz".equals(utteranceId)) {
                                runOnUiThread(() -> {
                                    if (navegador != null) {
                                        navegador.evaluateJavascript(
                                            "window.atualizarStatus('ULTRON ONLINE')",
                                            null
                                        );
                                    }
                                });
                            }
                        }

                        @Override
                        public void onError(String utteranceId) {
                            runOnUiThread(() -> {
                                if (navegador != null) {
                                    navegador.evaluateJavascript(
                                        "window.erroReconhecimento('ERRO NO ÁUDIO')",
                                        null
                                    );
                                }
                            });
                        }
                    }
                );

                vozPronta =
                    resultado != TextToSpeech.LANG_MISSING_DATA &&
                    resultado != TextToSpeech.LANG_NOT_SUPPORTED;

                if (vozPronta && !textoPendente.isEmpty()) {
                    falar(textoPendente);
                    textoPendente = "";
                }
            }
        });

        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.KITKAT) {
            WebView.setWebContentsDebuggingEnabled(true);
        }

        navegador = new WebView(this);

        WebSettings configuracoes = navegador.getSettings();
        configuracoes.setJavaScriptEnabled(true);
        configuracoes.setDomStorageEnabled(true);
        configuracoes.setCacheMode(WebSettings.LOAD_NO_CACHE);
        navegador.clearCache(true);
        configuracoes.setAllowFileAccess(true);
        configuracoes.setMediaPlaybackRequiresUserGesture(false);

        navegador.addJavascriptInterface(this, "AndroidULTRON");
        navegador.setWebViewClient(new WebViewClient());

        navegador.setWebChromeClient(new WebChromeClient() {
            @Override
            public boolean onConsoleMessage(android.webkit.ConsoleMessage mensagem) {
                android.util.Log.e(
                    "ULTRON_JS",
                    mensagem.message()
                        + " -- linha " + mensagem.lineNumber()
                        + " (" + mensagem.sourceId() + ")"
                );
                return true;
            }
        });

        setContentView(navegador);
        diagnosticarServicoReconhecimento();
        iniciarServidorTermux();
        new Handler(Looper.getMainLooper()).postDelayed(
            () -> navegador.loadUrl("http://127.0.0.1:5000"),
            2500
        );
    }


    private void diagnosticarServicoReconhecimento() {
        Intent consulta = new Intent("android.speech.RecognitionService");
        PackageManager gerenciador = getPackageManager();

        List<android.content.pm.ResolveInfo> servicos;

        if (Build.VERSION.SDK_INT >= 33) {
            servicos = gerenciador.queryIntentServices(
                consulta,
                PackageManager.ResolveInfoFlags.of(0L)
            );
        } else {
            servicos = gerenciador.queryIntentServices(consulta, 0);
        }

        android.util.Log.i(
            "ULTRON_VOZ",
            "SERVIÇOS ENCONTRADOS: " + servicos.size()
        );

        for (android.content.pm.ResolveInfo servico : servicos) {
            android.content.pm.ServiceInfo info = servico.serviceInfo;

            android.util.Log.i(
                "ULTRON_VOZ",
                "PACOTE: " + info.packageName
                    + " | CLASSE: " + info.name
                    + " | EXPORTADO: " + info.exported
            );
        }
    }

    private void iniciarServidorTermux() {
        Intent comando = new Intent("com.termux.RUN_COMMAND");
        comando.setClassName(
            "com.termux",
            "com.termux.app.RunCommandService"
        );
        comando.putExtra(
            "com.termux.RUN_COMMAND_PATH",
            "/data/data/com.termux/files/usr/bin/bash"
        );
        comando.putExtra(
            "com.termux.RUN_COMMAND_ARGUMENTS",
            new String[]{
                "-lc",
                "cd /data/data/com.termux/files/home/ULTRON && ./iniciar_ultron.sh"
            }
        );
        comando.putExtra(
            "com.termux.RUN_COMMAND_WORKDIR",
            "/data/data/com.termux/files/home/ULTRON"
        );
        comando.putExtra("com.termux.RUN_COMMAND_BACKGROUND", true);

        try {
            startService(comando);
        } catch (Exception erro) {
            android.util.Log.e("ULTRON", "Falha ao iniciar servidor", erro);
        }
    }

    @JavascriptInterface
    public void consultarBluetooth() {
        runOnUiThread(() -> {
            if (checkSelfPermission("android.permission.BLUETOOTH_CONNECT")
                    != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(
                    new String[]{"android.permission.BLUETOOTH_CONNECT"},
                    PEDIDO_BLUETOOTH
                );
                return;
            }

            verificarBluetooth();
        });
    }

    @JavascriptInterface
    public void abrirConfiguracoesBluetooth() {
        try {
            Intent intent = new Intent(
                android.provider.Settings.ACTION_BLUETOOTH_SETTINGS
            );
            startActivity(intent);
        } catch (Exception erro) {
            enviarEstadoBluetooth("Não foi possível abrir as configurações Bluetooth.");
        }
    }


    @JavascriptInterface
    public void listarDispositivosPareados() {
        runOnUiThread(() -> {
            if (checkSelfPermission("android.permission.BLUETOOTH_CONNECT")
                    != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(
                    new String[]{"android.permission.BLUETOOTH_CONNECT"},
                    PEDIDO_DISPOSITIVOS
                );
                return;
            }
            enviarDispositivosPareados();
        });
    }

    private void enviarDispositivosPareados() {
        try {
            BluetoothManager gerente = (BluetoothManager)
                getSystemService(Context.BLUETOOTH_SERVICE);

            BluetoothAdapter adaptador = gerente.getAdapter();

            if (adaptador == null || !adaptador.isEnabled()) {
                enviarEstadoBluetooth("Bluetooth está desligado ou indisponível.");
                return;
            }

            Set<BluetoothDevice> dispositivos =
                adaptador.getBondedDevices();

            JSONArray lista = new JSONArray();

            for (BluetoothDevice dispositivo : dispositivos) {
                JSONObject item = new JSONObject();
                String nome = dispositivo.getName();

                item.put("nome",
                    nome == null || nome.trim().isEmpty()
                    ? "Dispositivo sem nome" : nome);

                lista.put(item);
            }

            String dados = JSONObject.quote(lista.toString());

            runOnUiThread(() -> navegador.evaluateJavascript(
                "if (window.receberDispositivosBluetooth) " +
                "window.receberDispositivosBluetooth(" + dados + ");",
                null
            ));

        } catch (Exception erro) {
            enviarEstadoBluetooth(
                "Não foi possível consultar os dispositivos pareados."
            );
        }
    }


    private String normalizarNomeAplicativo(String texto) {
        return Normalizer.normalize(
            texto.toLowerCase(Locale.ROOT),
            Normalizer.Form.NFD
        ).replaceAll("\\p{M}", "").trim();
    }

    private String prepararPedidoAplicativo(String texto) {
        String pedido = normalizarNomeAplicativo(texto);

        pedido = pedido.replaceFirst(
            "^(ultron[\\s,]*)?(abrir|abra|abre|iniciar|inicie|executar|execute)\\s+",
            ""
        );

        pedido = pedido.replaceAll(
            "\\b(meu|minha|meus|minhas|o|a|os|as|aplicativo|aplicativos|app|apps|por favor|do|da|de|dos|das)\\b",
            " "
        );

        return pedido.replaceAll("\\s+", " ").trim();
    }

    @JavascriptInterface
    public void abrirAplicativo(String nome) {
        runOnUiThread(() -> {
            try {
                String pedido = prepararPedidoAplicativo(nome);

                pedido = pedido.replaceFirst(
                    "^(abrir|abra|abre|iniciar|inicie|executar|execute)\\s+",
                    ""
                ).trim();

                Intent intent = null;
                String pacote = null;

                if (pedido.contains("camera")) {
                    intent = new Intent(MediaStore.ACTION_IMAGE_CAPTURE);
                } else if (pedido.contains("configur")) {
                    intent = new Intent(Settings.ACTION_SETTINGS);
                } else if (pedido.contains("bluetooth")) {
                    intent = new Intent(Settings.ACTION_BLUETOOTH_SETTINGS);
                } else if (pedido.contains("telefone") || pedido.contains("ligacao")) {
                    intent = new Intent(Intent.ACTION_DIAL);
                } else if (pedido.contains("whatsapp")) {
                    pacote = "com.whatsapp";
                } else if (pedido.contains("youtube")) {
                    pacote = "com.google.android.youtube";
                } else if (pedido.contains("spotify")) {
                    pacote = "com.spotify.music";
                } else if (pedido.contains("chrome")) {
                    pacote = "com.android.chrome";
                } else if (pedido.contains("instagram")) {
                    pacote = "com.instagram.android";
                } else if (pedido.contains("facebook")) {
                    pacote = "com.facebook.katana";
                } else if (pedido.contains("telegram")) {
                    pacote = "org.telegram.messenger";
                } else if (pedido.contains("tiktok")) {
                    pacote = "com.zhiliaoapp.musically";
                } else if (pedido.contains("maps") || pedido.contains("mapas")) {
                    pacote = "com.google.android.apps.maps";
                } else if (pedido.contains("gmail")) {
                    pacote = "com.google.android.gm";
                }

                PackageManager pm = getPackageManager();

                if (pacote != null) {
                    intent = pm.getLaunchIntentForPackage(pacote);
                }

                if (intent == null && pacote == null) {
                    List<ApplicationInfo> aplicativos =
                        pm.getInstalledApplications(PackageManager.GET_META_DATA);

                    for (ApplicationInfo app : aplicativos) {
                        String nomeInstalado = normalizarNomeAplicativo(
                            pm.getApplicationLabel(app).toString()
                        );

                        if (nomeInstalado.equals(pedido)) {
                            intent = pm.getLaunchIntentForPackage(app.packageName);
                            if (intent != null) break;
                        }
                    }
                }

                if (intent == null) {
                    String aviso = "Não encontrei o aplicativo " + nome + " instalado.";
                    enviarAcaoAndroid(aviso);
                    falar(aviso);
                    return;
                }

                String aviso = "Abrindo " + pedido + ".";
                enviarAcaoAndroid(aviso);
                falar(aviso);
                startActivity(intent);

            } catch (Exception erro) {
                String aviso = "Não foi possível abrir o aplicativo solicitado.";
                enviarAcaoAndroid(aviso);
                falar(aviso);
            }
        });
    }

    private void enviarAcaoAndroid(String mensagem) {
        String valor = JSONObject.quote(mensagem);
        runOnUiThread(() -> navegador.evaluateJavascript(
            "if (window.receberAcaoAndroid) window.receberAcaoAndroid(" + valor + ");",
            null
        ));
    }


    @JavascriptInterface
    public void listarAplicativosInstalados() {
        runOnUiThread(() -> {
            try {
                PackageManager pm = getPackageManager();
                List<ApplicationInfo> instalados =
                    pm.getInstalledApplications(PackageManager.GET_META_DATA);

                List<String> nomes = new ArrayList<>();

                for (ApplicationInfo app : instalados) {
                    if (pm.getLaunchIntentForPackage(app.packageName) != null) {
                        String nome = pm.getApplicationLabel(app).toString().trim();

                        boolean existe = false;
                        for (String item : nomes) {
                            if (item.equalsIgnoreCase(nome)) {
                                existe = true;
                                break;
                            }
                        }

                        if (!existe && !nome.isEmpty()) {
                            nomes.add(nome);
                        }
                    }
                }

                Collections.sort(nomes, String.CASE_INSENSITIVE_ORDER);

                JSONArray dados = new JSONArray();
                for (String nome : nomes) {
                    dados.put(nome);
                }

                navegador.evaluateJavascript(
                    "if (window.receberAplicativosInstalados) " +
                    "window.receberAplicativosInstalados(" + dados.toString() + ");",
                    null
                );

            } catch (Exception erro) {
                String aviso = "Não foi possível consultar os aplicativos instalados.";
                enviarAcaoAndroid(aviso);
                falar(aviso);
            }
        });
    }


    @JavascriptInterface
    public void consultarInformacoesDispositivo() {
        try {
            BatteryManager bateria = (BatteryManager)
                getSystemService(Context.BATTERY_SERVICE);

            int nivel = bateria.getIntProperty(
                BatteryManager.BATTERY_PROPERTY_CAPACITY
            );

            String fabricante = Build.MANUFACTURER;
            String modelo = Build.MODEL;
            String android = Build.VERSION.RELEASE;

            String texto = "Seu celular é um " + fabricante +
                " " + modelo +
                ". A versão do Android é " + android + ".";

            if (nivel >= 0) {
                texto += " A bateria está em " + nivel + " por cento.";
            } else {
                texto += " Não foi possível consultar a bateria.";
            }

            falar(texto);

            JSONObject dados = new JSONObject();
            dados.put("fabricante", fabricante);
            dados.put("modelo", modelo);
            dados.put("android", android);
            dados.put("bateria", nivel);

            String json = dados.toString();

            runOnUiThread(() -> navegador.evaluateJavascript(
                "if (window.receberInformacoesDispositivo) " +
                "window.receberInformacoesDispositivo(" + json + ");",
                null
            ));

        } catch (Exception erro) {
            falar("Não foi possível consultar as informações do dispositivo.");
        }
    }


    @JavascriptInterface
    public void consultarConexaoRede() {
        try {
            WifiManager wifi = (WifiManager)
                getApplicationContext().getSystemService(Context.WIFI_SERVICE);

            boolean wifiLigado = wifi != null && wifi.isWifiEnabled();

            ConnectivityManager gerente = (ConnectivityManager)
                getSystemService(Context.CONNECTIVITY_SERVICE);

            Network rede = gerente.getActiveNetwork();
            NetworkCapabilities capacidades =
                gerente.getNetworkCapabilities(rede);

            boolean conectado = capacidades != null &&
                capacidades.hasCapability(
                    NetworkCapabilities.NET_CAPABILITY_INTERNET
                );

            boolean internet = capacidades != null &&
                capacidades.hasCapability(
                    NetworkCapabilities.NET_CAPABILITY_VALIDATED
                );

            String tipo = "Nenhuma conexão ativa.";

            if (capacidades != null) {
                if (capacidades.hasTransport(NetworkCapabilities.TRANSPORT_WIFI)) {
                    tipo = "Conectado por Wi-Fi.";
                } else if (capacidades.hasTransport(NetworkCapabilities.TRANSPORT_CELLULAR)) {
                    tipo = "Conectado por dados móveis.";
                } else if (conectado) {
                    tipo = "Conectado por outra rede.";
                }
            }

            String texto = "O Wi-Fi está " +
                (wifiLigado ? "ligado. " : "desligado. ") +
                tipo +
                (internet ? " A internet está funcionando." :
                conectado ? " A rede está conectada, mas sem acesso validado à internet." :
                " Não há conexão ativa com a internet.");

            falar(texto);

            JSONObject dados = new JSONObject();
            dados.put("wifiLigado", wifiLigado);
            dados.put("conectado", conectado);
            dados.put("internet", internet);
            dados.put("tipo", tipo);

            String json = dados.toString();

            runOnUiThread(() -> navegador.evaluateJavascript(
                "if (window.receberConexaoRede) window.receberConexaoRede(" +
                json + ");",
                null
            ));

        } catch (Exception erro) {
            falar("Não foi possível consultar o estado da conexão.");
        }
    }

    private void verificarBluetooth() {
        try {
            BluetoothManager gerente = (BluetoothManager)
                getSystemService(Context.BLUETOOTH_SERVICE);

            BluetoothAdapter adaptador = gerente.getAdapter();

            if (adaptador == null) {
                enviarEstadoBluetooth("Bluetooth não disponível neste aparelho.");
            } else if (adaptador.isEnabled()) {
                enviarEstadoBluetooth("Bluetooth está ligado.");
            } else {
                enviarEstadoBluetooth("Bluetooth está desligado.");
            }
        } catch (SecurityException erro) {
            enviarEstadoBluetooth("Permissão de Bluetooth não concedida.");
        }
    }

    private void enviarEstadoBluetooth(String mensagem) {
        String valor = JSONObject.quote(mensagem);
        runOnUiThread(() -> navegador.evaluateJavascript(
            "if (window.receberBluetooth) window.receberBluetooth(" + valor + ");",
            null
        ));
    }

    @JavascriptInterface
    public void controlarBrilho(String acao) {
        runOnUiThread(() -> {
            try {
                if (!Settings.System.canWrite(this)) {
                    falar("Preciso de autorização para modificar o brilho. Abra a tela de autorização.");
                    Intent intent = new Intent(
                        Settings.ACTION_MANAGE_WRITE_SETTINGS,
                        Uri.parse("package:" + getPackageName())
                    );
                    startActivity(intent);
                    return;
                }

                int atual = Settings.System.getInt(
                    getContentResolver(),
                    Settings.System.SCREEN_BRIGHTNESS,
                    128
                );

                int novo = atual;
                String comando = acao.toLowerCase(Locale.ROOT);

                switch (comando) {
                    case "aumentar":
                        novo = Math.min(255, atual + 25);
                        break;
                    case "diminuir":
                        novo = Math.max(10, atual - 25);
                        break;
                    case "maximo":
                        novo = 255;
                        break;
                    case "minimo":
                        novo = 10;
                        break;
                    default:
                        falar("Comando de brilho não reconhecido.");
                        return;
                }

                Settings.System.putInt(
                    getContentResolver(),
                    Settings.System.SCREEN_BRIGHTNESS_MODE,
                    Settings.System.SCREEN_BRIGHTNESS_MODE_MANUAL
                );

                Settings.System.putInt(
                    getContentResolver(),
                    Settings.System.SCREEN_BRIGHTNESS,
                    novo
                );

                falar("Brilho ajustado para " +
                    Math.round(novo * 100f / 255) + " por cento.");

            } catch (Exception erro) {
                falar("Não foi possível ajustar o brilho.");
            }
        });
    }

    @JavascriptInterface
    public void controlarVolume(String acao) {
        try {
            AudioManager audio = (AudioManager)
                getSystemService(Context.AUDIO_SERVICE);

            int atual = audio.getStreamVolume(AudioManager.STREAM_MUSIC);
            int maximo = audio.getStreamMaxVolume(AudioManager.STREAM_MUSIC);

            switch (acao.toLowerCase()) {
                case "aumentar":
                    audio.adjustStreamVolume(
                        AudioManager.STREAM_MUSIC,
                        AudioManager.ADJUST_RAISE,
                        AudioManager.FLAG_SHOW_UI
                    );
                    break;

                case "diminuir":
                    audio.adjustStreamVolume(
                        AudioManager.STREAM_MUSIC,
                        AudioManager.ADJUST_LOWER,
                        AudioManager.FLAG_SHOW_UI
                    );
                    break;

                case "maximo":
                    audio.setStreamVolume(
                        AudioManager.STREAM_MUSIC,
                        maximo,
                        AudioManager.FLAG_SHOW_UI
                    );
                    break;

                case "minimo":
                    audio.setStreamVolume(
                        AudioManager.STREAM_MUSIC,
                        0,
                        AudioManager.FLAG_SHOW_UI
                    );
                    break;

                default:
                    falar("Comando de volume não reconhecido.");
                    return;
            }

            int novo = audio.getStreamVolume(AudioManager.STREAM_MUSIC);
            falar("Volume ajustado. Nível atual: " + novo +
                " de " + maximo + ".");

        } catch (Exception erro) {
            falar("Não foi possível ajustar o volume.");
        }
    }

    @JavascriptInterface
    public void falar(String texto) {
        runOnUiThread(() -> {
            if (!vozPronta) {
                textoPendente = texto;
                return;
            }

            sintetizador.speak(
                texto,
                TextToSpeech.QUEUE_FLUSH,
                null,
                "ultron-voz"
            );
        });
    }

    @JavascriptInterface
    public void pararFala() {
        runOnUiThread(() -> {
            if (sintetizador != null) {
                sintetizador.stop();
                textoPendente = "";
            }
        });
    }


    @JavascriptInterface
    public void ouvir() {
        runOnUiThread(() -> {
            if (checkSelfPermission(Manifest.permission.RECORD_AUDIO)
                    != PackageManager.PERMISSION_GRANTED) {
                requestPermissions(
                    new String[]{Manifest.permission.RECORD_AUDIO},
                    PEDIDO_MICROFONE
                );
                return;
            }

            iniciarReconhecimento();
        });
    }

    @JavascriptInterface
    public void pararOuvir() {
        runOnUiThread(() -> {
            if (reconhecedor != null) {
                reconhecedor.cancel();
                reconhecedor.destroy();
                reconhecedor = null;
            }

            enviarStatus("MICROFONE DESATIVADO");
        });
    }

    private void iniciarReconhecimento() {
        if (!SpeechRecognizer.isRecognitionAvailable(this)) {
            enviarErro("Reconhecimento de voz indisponível neste aparelho.");
            return;
        }

        if (reconhecedor != null) {
            reconhecedor.destroy();
        }

        reconhecedor = SpeechRecognizer.createSpeechRecognizer(this);

        reconhecedor.setRecognitionListener(new RecognitionListener() {
            @Override
            public void onReadyForSpeech(Bundle parametros) {
                enviarStatus("ESTOU OUVINDO...");
            }

            @Override
            public void onBeginningOfSpeech() {
                enviarStatus("OUVINDO SUA VOZ");
            }

            @Override
            public void onRmsChanged(float nivel) {}

            @Override
            public void onBufferReceived(byte[] buffer) {}

            @Override
            public void onEndOfSpeech() {
                enviarStatus("PROCESSANDO VOZ");
            }

            @Override
            public void onError(int erro) {
                enviarErro("Não foi possível reconhecer a voz. Código: " + erro);
            }

            @Override
            public void onResults(Bundle resultados) {
                ArrayList<String> falas = resultados.getStringArrayList(
                    SpeechRecognizer.RESULTS_RECOGNITION
                );

                if (falas != null && !falas.isEmpty()) {
                    enviarTranscricao(falas.get(0));
                } else {
                    enviarErro("Nenhuma fala foi reconhecida.");
                }
            }

            @Override
            public void onPartialResults(Bundle resultados) {}

            @Override
            public void onEvent(int tipo, Bundle parametros) {}
        });

        Intent intencao = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intencao.putExtra(
            RecognizerIntent.EXTRA_LANGUAGE_MODEL,
            RecognizerIntent.LANGUAGE_MODEL_FREE_FORM
        );
        intencao.putExtra(RecognizerIntent.EXTRA_LANGUAGE, "pt-BR");
        intencao.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, "pt-BR");
        intencao.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, false);

        reconhecedor.startListening(intencao);
    }

    private void enviarTranscricao(String texto) {
        String valor = JSONObject.quote(texto);

        runOnUiThread(() -> navegador.evaluateJavascript(
            "window.receberTranscricao(" + valor + ");",
            null
        ));
    }

    private void enviarErro(String mensagem) {
        String valor = JSONObject.quote(mensagem);

        runOnUiThread(() -> navegador.evaluateJavascript(
            "window.erroReconhecimento(" + valor + ");",
            null
        ));
    }

    private void enviarStatus(String mensagem) {
        String valor = JSONObject.quote(mensagem);

        runOnUiThread(() -> navegador.evaluateJavascript(
            "window.atualizarStatus(" + valor + ");",
            null
        ));
    }

    @JavascriptInterface
    public void consultarNotificacoes() {
        try {
            String servicosAtivos = Settings.Secure.getString(
                getContentResolver(),
                "enabled_notification_listeners"
            );

            ComponentName componente = new ComponentName(
                this,
                ServicoNotificacoes.class
            );

            String identificador = componente.flattenToString();

            if (servicosAtivos == null ||
                !servicosAtivos.contains(identificador)) {

                runOnUiThread(() -> {
                    falar("Autorize o acesso às notificações do ULTRON nas configurações que serão abertas.");
                    startActivity(new Intent(
                        Settings.ACTION_NOTIFICATION_LISTENER_SETTINGS
                    ));
                });
                return;
            }

            JSONArray dados = ServicoNotificacoes.obterNotificacoes();
            String json = JSONObject.quote(dados.toString());

            runOnUiThread(() -> {
                navegador.evaluateJavascript(
                    "window.receberNotificacoes(" + json + ");",
                    null
                );

                if (dados.length() == 0) {
                    falar("Não encontrei notificações recentes.");
                } else {
                    falar("Encontrei " + dados.length() +
                        " notificações. Veja os detalhes na tela.");
                }
            });

        } catch (Exception erro) {
            android.util.Log.e(
                "ULTRON",
                "Erro ao consultar notificações",
                erro
            );
            runOnUiThread(() ->
                falar("Não foi possível consultar as notificações.")
            );
        }
    }

    @Override
    public void onRequestPermissionsResult(
            int pedido, String[] permissoes, int[] resultados) {
        super.onRequestPermissionsResult(pedido, permissoes, resultados);

        if (pedido == PEDIDO_BLUETOOTH) {
            if (resultados.length > 0 &&
                    resultados[0] == PackageManager.PERMISSION_GRANTED) {
                verificarBluetooth();
            } else {
                enviarEstadoBluetooth("Permissão de Bluetooth negada.");
            }
        } else if (pedido == PEDIDO_DISPOSITIVOS) {
            if (resultados.length > 0 &&
                    resultados[0] == PackageManager.PERMISSION_GRANTED) {
                enviarDispositivosPareados();
            } else {
                enviarEstadoBluetooth("Permissão para consultar dispositivos negada.");
            }
        } else if (pedido == PEDIDO_MICROFONE) {
            if (resultados.length > 0 &&
                    resultados[0] == PackageManager.PERMISSION_GRANTED) {
                iniciarReconhecimento();
            } else {
                enviarErro("Permissão de microfone negada.");
            }
        }
    }

    @Override
    protected void onDestroy() {
        if (reconhecedor != null) {
            reconhecedor.destroy();
        }

        if (sintetizador != null) {
            sintetizador.shutdown();
        }

        if (navegador != null) {
            navegador.destroy();
        }

        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        if (navegador != null && navegador.canGoBack()) {
            navegador.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
