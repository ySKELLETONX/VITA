(() => {
  "use strict";

  const root = document.documentElement;
  const texts = {
    pt: { light: "Tema claro", dark: "Tema escuro", useLight: "Ativar tema claro", useDark: "Ativar tema escuro",
      open: "Abrir navegação", close: "Fechar navegação", none: "Nenhuma seção encontrada.", copied: "Copiado", select: "Selecione o código" },
    en: { light: "Light theme", dark: "Dark theme", useLight: "Use light theme", useDark: "Use dark theme",
      open: "Open navigation", close: "Close navigation", none: "No sections found.", copied: "Copied", select: "Select the code" },
    ru: { light: "Светлая тема", dark: "Тёмная тема", useLight: "Включить светлую тему", useDark: "Включить тёмную тему",
      open: "Открыть навигацию", close: "Закрыть навигацию", none: "Разделы не найдены.", copied: "Скопировано", select: "Выделите код" }
  };
  const text = texts[root.lang.slice(0, 2)] || texts.pt;
  const themeButton = document.getElementById("theme-toggle");
  const menuButton = document.getElementById("menu-toggle");
  const sidebar = document.getElementById("sidebar");
  const backdrop = document.getElementById("mobile-backdrop");
  const search = document.getElementById("doc-search");
  const results = document.getElementById("search-results");
  const sections = Array.from(document.querySelectorAll(".doc-section"));
  const navLinks = Array.from(document.querySelectorAll(".nav-link, .toc nav a"));

  function preferredTheme() {
    try {
      return localStorage.getItem("vita-docs-theme") ||
        (window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
    } catch {
      return "light";
    }
  }

  function applyTheme(theme) {
    root.dataset.theme = theme;
    themeButton.setAttribute("aria-label", theme === "dark" ? text.useLight : text.useDark);
    themeButton.setAttribute("title", theme === "dark" ? text.light : text.dark);
  }

  applyTheme(preferredTheme());
  themeButton.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(next);
    try { localStorage.setItem("vita-docs-theme", next); } catch { /* navegação local privada */ }
  });

  // Os ids das seções são iguais em todos os idiomas.
  document.querySelectorAll(".lang-switch a").forEach(link => {
    link.addEventListener("click", () => { link.hash = location.hash; });
  });

  function setMenu(open) {
    sidebar.classList.toggle("open", open);
    backdrop.hidden = !open;
    menuButton.setAttribute("aria-expanded", String(open));
    menuButton.setAttribute("aria-label", open ? text.close : text.open);
    document.body.style.overflow = open ? "hidden" : "";
  }

  menuButton.addEventListener("click", () => setMenu(!sidebar.classList.contains("open")));
  backdrop.addEventListener("click", () => setMenu(false));
  sidebar.querySelectorAll("a[href^='#']").forEach(link => {
    link.addEventListener("click", () => setMenu(false));
  });
  window.addEventListener("resize", () => {
    if (window.innerWidth > 860 && sidebar.classList.contains("open")) setMenu(false);
  });

  function normalize(value) {
    return value.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase(root.lang);
  }

  const searchIndex = sections.map(section => ({
    id: section.id,
    title: section.dataset.title || section.querySelector("h2, h1").textContent.trim(),
    content: normalize(section.textContent),
    preview: (section.querySelector("p")?.textContent || "").trim()
  }));

  function hideResults() {
    results.hidden = true;
    results.replaceChildren();
  }

  function updateResults() {
    const query = normalize(search.value.trim());
    results.replaceChildren();
    if (!query) { hideResults(); return; }

    const matches = searchIndex.filter(item =>
      normalize(item.title).includes(query) || item.content.includes(query)).slice(0, 7);
    if (!matches.length) {
      const empty = document.createElement("p");
      empty.textContent = text.none;
      results.append(empty);
    } else {
      for (const item of matches) {
        const link = document.createElement("a");
        link.href = "#" + item.id;
        const title = document.createElement("strong");
        title.textContent = item.title;
        const preview = document.createElement("span");
        preview.textContent = item.preview;
        link.append(title, preview);
        link.addEventListener("click", () => {
          search.value = "";
          hideResults();
          setMenu(false);
        });
        results.append(link);
      }
    }
    results.hidden = false;
  }

  search.addEventListener("input", updateResults);
  search.addEventListener("keydown", event => {
    if (event.key === "Escape") {
      search.value = "";
      hideResults();
      search.blur();
    } else if (event.key === "Enter") {
      const first = results.querySelector("a");
      if (first) first.click();
    }
  });
  document.addEventListener("click", event => {
    if (!event.target.closest(".sidebar-search")) hideResults();
  });
  document.addEventListener("keydown", event => {
    if (event.key === "Escape" && sidebar.classList.contains("open")) setMenu(false);
    if (event.key === "/" && !event.ctrlKey && !event.metaKey &&
        !["INPUT", "TEXTAREA"].includes(document.activeElement.tagName)) {
      event.preventDefault();
      if (window.innerWidth <= 860) setMenu(true);
      search.focus();
    }
  });

  function setActive(id) {
    navLinks.forEach(link => {
      const active = link.getAttribute("href") === "#" + id;
      link.classList.toggle("active", active);
      if (active) link.setAttribute("aria-current", "location");
      else link.removeAttribute("aria-current");
    });
  }

  if ("IntersectionObserver" in window) {
    const visible = new Map();
    const observer = new IntersectionObserver(entries => {
      entries.forEach(entry => {
        if (entry.isIntersecting) visible.set(entry.target.id, entry.boundingClientRect.top);
        else visible.delete(entry.target.id);
      });
      if (visible.size) {
        const closest = Array.from(visible).sort((a, b) => Math.abs(a[1] - 100) - Math.abs(b[1] - 100))[0];
        setActive(closest[0]);
      }
    }, { rootMargin: "-90px 0px -65% 0px", threshold: 0 });
    sections.forEach(section => observer.observe(section));
  }
  window.addEventListener("hashchange", () => {
    const id = decodeURIComponent(location.hash.slice(1));
    if (id) setActive(id);
  });

  async function copyText(value) {
    if (navigator.clipboard && window.isSecureContext) {
      await navigator.clipboard.writeText(value);
      return;
    }
    const temporary = document.createElement("textarea");
    temporary.value = value;
    temporary.style.position = "fixed";
    temporary.style.left = "-9999px";
    document.body.append(temporary);
    temporary.select();
    const copied = document.execCommand("copy");
    temporary.remove();
    if (!copied) throw new Error("clipboard unavailable");
  }

  document.querySelectorAll(".copy-button").forEach(button => {
    button.addEventListener("click", async () => {
      const code = button.closest(".code-block").querySelector("code");
      const original = button.textContent;
      try {
        await copyText(code.textContent.trim());
        button.textContent = text.copied;
        button.classList.add("copied");
      } catch {
        button.textContent = text.select;
      }
      window.setTimeout(() => {
        button.textContent = original;
        button.classList.remove("copied");
      }, 1800);
    });
  });
})();
