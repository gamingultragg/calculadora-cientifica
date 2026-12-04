/**
 * pwa.js — Registra el service worker (funciona sin conexión) y ofrece "Instalar app"
 * cuando el navegador lo permite (Chrome/Edge/Android). En iOS se instala desde Compartir.
 */
(function () {
  if ("serviceWorker" in navigator && (location.protocol === "https:" || location.hostname === "localhost" || location.hostname === "127.0.0.1")) {
    window.addEventListener("load", () => {
      navigator.serviceWorker.register("/sw.js", { scope: "/" }).catch(() => {});
    });
  }

  let deferred = null;
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferred = e;
    showInstall();
  });
  window.addEventListener("appinstalled", () => {
    deferred = null;
    const b = document.getElementById("cc-install");
    if (b) b.remove();
    document.documentElement.classList.remove("cc-can-install");
  });

  // El botón vive en el encabezado, junto a "Ingresar" y al tema (account.js arma ese contenedor, así que se espera un instante).
  function showInstall(tries = 0) {
    if (document.getElementById("cc-install") || !deferred) return;
    if (window.matchMedia("(display-mode: standalone)").matches) return;
    const toggle = document.querySelector("[data-theme-toggle]");
    if (!toggle) return;
    if (!document.getElementById("cc-account-slot") && tries < 25) {
      setTimeout(() => showInstall(tries + 1), 200);
      return;
    }
    const btn = document.createElement("button");
    document.documentElement.classList.add("cc-can-install");
    btn.id = "cc-install";
    btn.type = "button";
    btn.className = "cc-acc-btn cc-install-btn";
    btn.title = "Instalar Calculadora Científica en este dispositivo: se abre como una app y funciona sin conexión";
    btn.setAttribute("aria-label", "Instalar Calculadora Científica como aplicación");
    btn.innerHTML =
      '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 3v12"/><path d="m7 11 5 5 5-5"/><path d="M5 20h14"/></svg>' +
      '<span class="cc-install-label">Instalar app</span>';
    btn.addEventListener("click", async () => {
      if (!deferred) return;
      deferred.prompt();
      try {
        await deferred.userChoice;
      } catch {
        /* ignorado */
      }
      deferred = null;
      btn.remove();
      document.documentElement.classList.remove("cc-can-install");
    });
    const slot = document.getElementById("cc-account-slot");
    if (slot) {
      slot.insertBefore(btn, toggle);
    } else {
      // Sin cuenta disponible: se agrupa con el botón de tema para que el encabezado no se desparrame.
      const wrap = document.createElement("div");
      wrap.className = "flex items-center gap-2";
      toggle.parentElement.insertBefore(wrap, toggle);
      wrap.append(btn, toggle);
    }
  }
})();
