package com.ultron.mobile;

import android.service.notification.NotificationListenerService;
import android.service.notification.StatusBarNotification;
import android.app.Notification;
import android.os.Bundle;
import android.util.Log;

import org.json.JSONArray;
import org.json.JSONObject;

import java.util.ArrayList;
import java.util.List;

public class ServicoNotificacoes extends NotificationListenerService {

    private static final String TAG = "ULTRON";
    private static volatile boolean conectado = false;

    public static boolean estaConectado() {
        return conectado;
    }
    private static final List<JSONObject> notificacoes = new ArrayList<>();
    private static final int LIMITE = 30;

    @Override
    public void onListenerConnected() {
        super.onListenerConnected();
        conectado = true;
        Log.i(TAG, "SERVIÇO DE NOTIFICAÇÕES CONECTADO");

        try {
            StatusBarNotification[] ativas = getActiveNotifications();

            if (ativas != null) {
                for (StatusBarNotification sbn : ativas) {
                    registrarNotificacao(sbn);
                }
            }

            Log.i(TAG, "Notificações ativas recuperadas: " +
                (ativas == null ? 0 : ativas.length));

        } catch (Exception erro) {
            Log.e(TAG, "Erro ao recuperar notificações ativas", erro);
        }
    }

    @Override
    public void onListenerDisconnected() {
        super.onListenerDisconnected();
        conectado = false;
        Log.w(TAG, "SERVIÇO DE NOTIFICAÇÕES DESCONECTADO");
        requestRebind(new android.content.ComponentName(
            this, ServicoNotificacoes.class
        ));
    }

    @Override
    public void onNotificationPosted(StatusBarNotification sbn) {
        registrarNotificacao(sbn);
    }

    private void registrarNotificacao(StatusBarNotification sbn) {
        try {
            Notification notificacao = sbn.getNotification();
            Bundle extras = notificacao.extras;

            String titulo = extras.getCharSequence(
                Notification.EXTRA_TITLE, ""
            ).toString();

            CharSequence textoOriginal = extras.getCharSequence(
                Notification.EXTRA_BIG_TEXT
            );

            if (textoOriginal == null) {
                textoOriginal = extras.getCharSequence(
                    Notification.EXTRA_TEXT
                );
            }

            String texto = textoOriginal == null
                ? "" : textoOriginal.toString();

            JSONObject item = new JSONObject();
            item.put("id", sbn.getKey());
            item.put("aplicativo", sbn.getPackageName());
            item.put("titulo", titulo);
            item.put("texto", texto);
            item.put("horario", sbn.getPostTime());

            synchronized (notificacoes) {
                for (int i = notificacoes.size() - 1; i >= 0; i--) {
                    if (sbn.getKey().equals(
                        notificacoes.get(i).optString("id")
                    )) {
                        notificacoes.remove(i);
                    }
                }

                notificacoes.add(0, item);

                while (notificacoes.size() > LIMITE) {
                    notificacoes.remove(notificacoes.size() - 1);
                }
            }

            Log.i(TAG, "Notificação recebida: " + sbn.getPackageName());

        } catch (Exception erro) {
            Log.e(TAG, "Erro ao registrar notificação", erro);
        }
    }

    public static JSONArray obterNotificacoes() {
        synchronized (notificacoes) {
            JSONArray resultado = new JSONArray();

            for (JSONObject item : notificacoes) {
                resultado.put(item);
            }

            return resultado;
        }
    }

    public static void limparNotificacoes() {
        synchronized (notificacoes) {
            notificacoes.clear();
        }
    }
}
