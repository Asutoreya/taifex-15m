package tw.asutoreya.swing;

import android.annotation.SuppressLint;
import android.app.Activity;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.res.Configuration;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.SystemClock;
import android.view.View;
import android.view.ViewGroup;
import android.view.Window;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.Collections;

/** 日線波段規則：把頁面包成 App。頁面先用內建的，背景檢查 GitHub 上的新版，下次打開就換上。資料由頁面自己抓（shim.js）。 */
public class MainActivity extends Activity {
    static final String HOST = "appassets.androidplatform.net", HOME = "https://" + HOST + "/index.html";
    static final String PAGE = "https://raw.githubusercontent.com/Asutoreya/taifex-15m/refs/heads/research/swing-compounding-2026-12/research/swing_2026_12/page/app.html";
    static final String END = "<!--app-page:1-->";   // 頁面和這個外殼相容的版本；外殼的介面有變才改數字
    static final int VERSION = 1;                     // 和 build_apk.sh 的 versionCode 一樣

    FrameLayout root;
    WebView web;
    float dp = 1;
    int top, bottom;
    long left;

    @Override protected void onCreate(Bundle b) {
        super.onCreate(b);
        dp = getResources().getDisplayMetrics().density;
        Window w = getWindow();
        w.addFlags(WindowManager.LayoutParams.FLAG_DRAWS_SYSTEM_BAR_BACKGROUNDS);
        if (Build.VERSION.SDK_INT >= 30) w.setDecorFitsSystemWindows(false);
        else w.getDecorView().setSystemUiVisibility(View.SYSTEM_UI_FLAG_LAYOUT_STABLE | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
        if (Build.VERSION.SDK_INT >= 29) { w.setNavigationBarContrastEnforced(false); w.setStatusBarContrastEnforced(false); }
        root = new FrameLayout(this);
        root.setOnApplyWindowInsetsListener((v, i) -> { insets(i); return i; });
        setContentView(root);
        SharedPreferences p = getSharedPreferences("app", MODE_PRIVATE);
        if (p.getInt("v", 0) != VERSION) {            // 裝了新版 App：內建的頁面比較新，丟掉之前下載的
            saved().delete();
            p.edit().putInt("v", VERSION).remove("etag").apply();
        }
        open();
        new Thread(this::update).start();
    }

    @SuppressLint({"SetJavaScriptEnabled", "AddJavascriptInterface"})
    void open() {
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setTextZoom(Math.min(130, s.getTextZoom()));    // 跟著系統字體大小，但不要大到版面跑掉
        web.setBackgroundColor(night() ? 0xFF08090F : 0xFFEEF3FD);
        web.addJavascriptInterface(new Bridge(), "AndroidApp");
        web.setWebViewClient(new Client());
        root.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        web.loadUrl(HOME);
    }

    boolean night() { return (getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK) == Configuration.UI_MODE_NIGHT_YES; }
    File saved() { return new File(getFilesDir(), "page.html"); }
    void js(String code) { if (web != null) web.evaluateJavascript("window.__app&&(" + code + ")", null); }

    @SuppressWarnings("deprecation")
    void insets(WindowInsets i) {
        int ime = 0, l, r;
        if (Build.VERSION.SDK_INT >= 30) {
            android.graphics.Insets a = i.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout());
            top = a.top; bottom = a.bottom; l = a.left; r = a.right;
            ime = i.getInsets(WindowInsets.Type.ime()).bottom;
        } else {
            top = i.getSystemWindowInsetTop(); l = i.getSystemWindowInsetLeft(); r = i.getSystemWindowInsetRight();
            bottom = i.getSystemWindowInsetBottom();
            if (bottom > 150 * dp) { ime = bottom; bottom = 0; }   // 舊系統把鍵盤也算在這裡
        }
        root.setPadding(l, 0, r, ime);                            // 鍵盤打開時縮上來，不要蓋住輸入框
        js("__app.insets(" + px(top) + "," + px(ime > 0 ? 0 : bottom) + ")");
    }
    int px(int v) { return Math.round(v / dp); }

    @Override public void onConfigurationChanged(Configuration c) {
        super.onConfigurationChanged(c);
        dp = getResources().getDisplayMetrics().density;
        js("__app.night(" + night() + ")");
    }
    @Override protected void onPause() { super.onPause(); left = SystemClock.elapsedRealtime(); if (web != null) web.onPause(); }
    @Override protected void onResume() {
        super.onResume();
        if (web == null) return;
        web.onResume();
        if (left > 0 && SystemClock.elapsedRealtime() - left > 6 * 3600_000L) {   // 放著超過 6 小時：重開一次，換上新頁面
            web.reload();
            new Thread(this::update).start();
        }
    }
    @Override protected void onDestroy() { if (web != null) { root.removeAllViews(); web.destroy(); web = null; } super.onDestroy(); }
    @SuppressWarnings("deprecation")
    @Override public void onBackPressed() { if (web != null && web.canGoBack()) web.goBack(); else super.onBackPressed(); }

    /** 頁面用得到的只有這幾個，都不碰手機裡的資料 */
    class Bridge {
        @JavascriptInterface public int top() { return px(top); }
        @JavascriptInterface public int bottom() { return px(bottom); }
        @JavascriptInterface public boolean night() { return MainActivity.this.night(); }
        @JavascriptInterface public void bars(boolean darkIcons) { runOnUiThread(() -> setBars(darkIcons)); }
    }

    @SuppressWarnings("deprecation")
    void setBars(boolean darkIcons) {
        View d = getWindow().getDecorView();
        if (Build.VERSION.SDK_INT >= 30) {
            int m = WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS | WindowInsetsController.APPEARANCE_LIGHT_NAVIGATION_BARS;
            WindowInsetsController c = d.getWindowInsetsController();
            if (c != null) c.setSystemBarsAppearance(darkIcons ? m : 0, m);
        } else {
            int m = View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR | View.SYSTEM_UI_FLAG_LIGHT_NAVIGATION_BAR, f = d.getSystemUiVisibility();
            d.setSystemUiVisibility(darkIcons ? f | m : f & ~m);
        }
    }

    class Client extends WebViewClient {
        @Override public WebResourceResponse shouldInterceptRequest(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            if (!HOST.equals(u.getHost())) return null;
            if ("/index.html".equals(u.getPath())) try {
                InputStream in = saved().exists() ? new FileInputStream(saved()) : getAssets().open("index.html");
                return new WebResourceResponse("text/html", "utf-8", 200, "OK", Collections.singletonMap("Cache-Control", "no-store"), in);
            } catch (IOException ignored) { }
            return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", null, new ByteArrayInputStream(new byte[0]));
        }
        @Override public boolean shouldOverrideUrlLoading(WebView v, WebResourceRequest r) {
            Uri u = r.getUrl();
            if (HOST.equals(u.getHost())) return false;
            if ("https".equals(u.getScheme())) try { startActivity(new Intent(Intent.ACTION_VIEW, u)); } catch (RuntimeException ignored) { }
            return true;                               // 外面的網頁一律用瀏覽器開，不在 App 裡開
        }
        @Override public void onPageFinished(WebView v, String url) { js("__app.insets(" + px(top) + "," + px(bottom) + ")"); }
        @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) {
            root.removeAllViews(); v.destroy(); web = null; if (!isFinishing()) open(); return true;
        }
    }

    /** 檢查 GitHub 上有沒有新頁面。下載完整、標記正確才換，失敗就繼續用現在的 */
    void update() {
        SharedPreferences p = getSharedPreferences("app", MODE_PRIVATE);
        HttpURLConnection c = null;
        try {
            c = (HttpURLConnection) new URL(PAGE).openConnection();
            c.setConnectTimeout(15000); c.setReadTimeout(30000);
            String tag = p.getString("etag", null);
            if (tag != null && saved().exists()) c.setRequestProperty("If-None-Match", tag);
            if (c.getResponseCode() != 200) return;
            ByteArrayOutputStream o = new ByteArrayOutputStream();
            byte[] buf = new byte[16384];
            try (InputStream in = c.getInputStream()) { for (int n; (n = in.read(buf)) > 0; ) { o.write(buf, 0, n); if (o.size() > 5_000_000) return; } }
            if (!valid(o.toByteArray())) return;
            File t = new File(getFilesDir(), "page.tmp");
            try (FileOutputStream f = new FileOutputStream(t)) { o.writeTo(f); f.getFD().sync(); }
            if (t.renameTo(saved())) p.edit().putString("etag", c.getHeaderField("ETag")).apply();
        } catch (IOException ignored) {
        } finally { if (c != null) c.disconnect(); }
    }
    static boolean valid(byte[] b) {
        String s = new String(b, StandardCharsets.UTF_8);
        return s.length() > 100_000 && s.startsWith("<!DOCTYPE html>") && s.trim().endsWith(END);
    }
}
