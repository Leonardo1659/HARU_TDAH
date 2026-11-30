// Configuración centralizada de enlaces oficiales de HARU TDAH
const HARU_CONFIG = {
  githubRepo: "https://github.com/Leonardo1659/HARU_TDAH",
  githubReleases: "https://github.com/Leonardo1659/HARU_TDAH/releases",
  githubLatestApi: "https://api.github.com/repos/Leonardo1659/HARU_TDAH/releases/latest",
  windowsInstaller: "https://github.com/Leonardo1659/HARU_TDAH/releases/latest/download/Haru_Installer.exe",
  windowsPortableZip: "https://github.com/Leonardo1659/HARU_TDAH/releases/latest/download/HARU_TDAH_Compartir.zip",
  androidApk: "https://github.com/Leonardo1659/HARU_TDAH/releases/latest/download/Haru_Amigo_Escolar_Final.apk",
  pdfDocument: "docs/Informe_Final_Haru_TDAH.pdf"
};

document.addEventListener("DOMContentLoaded", () => {
  applyConfiguredLinks();
  initThemeToggle();
  initMobileMenu();
  initCopyCloneButton();
  initPdfPreview();
  fetchLatestReleaseTag();
});

function applyConfiguredLinks() {
  document.querySelectorAll("[data-config-href]").forEach((el) => {
    const key = el.getAttribute("data-config-href");
    if (key && HARU_CONFIG[key]) {
      el.setAttribute("href", HARU_CONFIG[key]);
    }
  });
}

function initThemeToggle() {
  const html = document.documentElement;
  const btn = document.getElementById("theme-toggle");
  const label = document.getElementById("theme-label");
  if (!btn || !label) return;

  const saved = localStorage.getItem("haru_web_theme");
  const initialTheme = saved === "noche" ? "noche" : "calma";
  setTheme(initialTheme);

  btn.addEventListener("click", () => {
    const current = html.getAttribute("data-theme") === "noche" ? "noche" : "calma";
    const next = current === "calma" ? "noche" : "calma";
    setTheme(next);
    localStorage.setItem("haru_web_theme", next);
  });

  function setTheme(theme) {
    html.setAttribute("data-theme", theme);
    label.textContent = theme === "noche" ? "Noche" : "Calma";
  }
}

function initMobileMenu() {
  const btn = document.getElementById("menu-toggle");
  const menu = document.getElementById("mobile-menu");
  if (!btn || !menu) return;

  btn.addEventListener("click", () => {
    const isHidden = menu.hasAttribute("hidden");
    if (isHidden) {
      menu.removeAttribute("hidden");
      btn.setAttribute("aria-expanded", "true");
    } else {
      menu.setAttribute("hidden", "");
      btn.setAttribute("aria-expanded", "false");
    }
  });

  menu.querySelectorAll("a").forEach((link) => {
    link.addEventListener("click", () => {
      menu.setAttribute("hidden", "");
      btn.setAttribute("aria-expanded", "false");
    });
  });
}

function initCopyCloneButton() {
  const btn = document.getElementById("copy-clone-btn");
  const label = document.getElementById("copy-clone-text");
  const codeEl = document.getElementById("git-clone-code");
  if (!btn || !label || !codeEl) return;

  btn.addEventListener("click", async () => {
    const text = codeEl.textContent.trim();
    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(text);
      } else {
        fallbackCopy(text);
      }
      label.textContent = "¡Copiado!";
      setTimeout(() => {
        label.textContent = "Copiar comando";
      }, 2000);
    } catch {
      fallbackCopy(text);
      label.textContent = "¡Copiado!";
      setTimeout(() => {
        label.textContent = "Copiar comando";
      }, 2000);
    }
  });
}

function fallbackCopy(text) {
  const textarea = document.createElement("textarea");
  textarea.value = text;
  textarea.setAttribute("readonly", "");
  textarea.style.position = "fixed";
  textarea.style.opacity = "0";
  document.body.appendChild(textarea);
  textarea.select();
  document.execCommand("copy");
  document.body.removeChild(textarea);
}

function initPdfPreview() {
  const toggleBtn = document.getElementById("toggle-pdf-preview");
  const closeBtn = document.getElementById("close-pdf-preview");
  const box = document.getElementById("pdf-preview-box");
  const iframe = document.getElementById("pdf-iframe");
  if (!toggleBtn || !box || !iframe) return;

  const openPreview = () => {
    if (!iframe.getAttribute("src")) {
      iframe.setAttribute("src", HARU_CONFIG.pdfDocument);
    }
    box.removeAttribute("hidden");
    toggleBtn.setAttribute("aria-expanded", "true");
    toggleBtn.textContent = "Ocultar vista previa";
  };

  const closePreview = () => {
    box.setAttribute("hidden", "");
    toggleBtn.setAttribute("aria-expanded", "false");
    toggleBtn.textContent = "Vista previa aquí";
  };

  toggleBtn.addEventListener("click", () => {
    if (box.hasAttribute("hidden")) {
      openPreview();
    } else {
      closePreview();
    }
  });

  if (closeBtn) {
    closeBtn.addEventListener("click", closePreview);
  }
}

async function fetchLatestReleaseTag() {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), 3500);
  try {
    const resp = await fetch(HARU_CONFIG.githubLatestApi, {
      signal: controller.signal,
      headers: { Accept: "application/vnd.github+json" }
    });
    if (!resp.ok) return;
    const data = await resp.json();
    if (!data || !data.tag_name) return;

    const badge = document.getElementById("release-version-badge");
    const badgeText = document.getElementById("release-version-text");
    if (badge && badgeText) {
      badgeText.textContent = data.tag_name;
      badge.removeAttribute("hidden");
    }
    document.querySelectorAll("[data-release-tag]").forEach((el) => {
      el.textContent = `${data.tag_name} · Recomendado para PC`;
    });
  } catch {
    // Silencioso si no hay red o aún no existe un Release publicado
  } finally {
    clearTimeout(timeout);
  }
}
