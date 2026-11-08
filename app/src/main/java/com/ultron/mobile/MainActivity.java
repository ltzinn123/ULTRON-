package com.ultron.mobile;

import android.app.Activity;
import android.os.Bundle;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.webkit.WebSettings;
import android.widget.Toast;

public class MainActivity extends Activity {

    private WebView navegador;

    @Override
    protected void onCreate(Bundle estado) {
        super.onCreate(estado);

        navegador = new WebView(this);

        WebSettings configuracoes = navegador.getSettings();
        configuracoes.setJavaScriptEnabled(true);
        configuracoes.setDomStorageEnabled(true);
        configuracoes.setAllowFileAccess(true);

        navegador.setWebViewClient(new WebViewClient());

        setContentView(navegador);

        navegador.loadUrl("http://127.0.0.1:5000");
    }

    @Override
    public void onBackPressed() {
        if (navegador.canGoBack()) {
            navegador.goBack();
        } else {
            super.onBackPressed();
        }
    }
}
