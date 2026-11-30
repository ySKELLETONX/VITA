(() => {
  "use strict";
  const root = document.documentElement;
  const L = { pt: 0, en: 1, ru: 2 }[root.lang.slice(0, 2)] || 0;
  const tx = {
    api: ["API do VITA", "VITA API", "API VITA"],
    natives: ["Natives da build", "Build natives", "Нативы сборки"],
    other: ["Outros", "Other", "Прочие"],
    hint: ["provável", "likely", "вероятно"],
    group: ["Grupo", "Group", "Группа"],
    results: ["Resultados", "Results", "Результаты"],
    none: ["Nada encontrado.", "Nothing found.", "Ничего не найдено."],
    more: ["Mostrar mais", "Show more", "Показать ещё"],
    back: ["← Voltar à lista", "← Back to list", "← К списку"],
    params: ["Parâmetros", "Parameters", "Параметры"],
    noParams: ["Nenhum argumento lido pelo handler.", "No argument read by the handler.", "Обработчик не читает аргументов."],
    returns: ["Retorno", "Returns", "Возвращает"],
    example: ["Exemplo C#", "C# example", "Пример C#"],
    evidence: ["Evidência", "Evidence", "Подтверждение"],
    operation: ["Operação", "Operation", "Операция"],
    useApi: ["Prefira o método da API:", "Prefer the API method:", "Лучше использовать метод API:"],
    source: ["Fonte (em português)", "Source (in Portuguese)", "Источник (на португальском)"],
    equivalent: ["Nome equivalente provável em GTA V/RDR2; o nome real nesta build é desconhecido.", "Likely GTA V/RDR2 equivalent name; the real name in this build is unknown.", "Вероятный аналог из GTA V/RDR2; настоящее имя в этой сборке неизвестно."],
    third: ["Nome do ScriptHook VI (CC BY 4.0), não confirmado pelo VITA. Confiança declarada lá:", "Name from ScriptHook VI (CC BY 4.0), not confirmed by VITA. Confidence stated there:", "Имя из ScriptHook VI (CC BY 4.0), не подтверждено VITA. Заявленная там достоверность:"],
    unnamed: ["Native sem nome", "Unnamed native", "Натив без имени"],
    unknown: ["O que esta native faz não foi identificado. Tipos vêm da leitura do código do handler.", "What this native does has not been identified. Types come from reading the handler code.", "Назначение этого натива не установлено. Типы получены из кода обработчика."],
    lower: ["Os argumentos são um limite inferior: o que o handler não lê não aparece, e um inteiro pode ser hash, booleano ou enumeração.", "Arguments are a lower bound: what the handler does not read is not shown, and an integer may be a hash, boolean or enum.", "Аргументы — нижняя граница: то, что обработчик не читает, не показано; целое может быть хешем, флагом или перечислением."],
    danger: ["Chamar uma native com assinatura errada pode derrubar o jogo. A chamada genérica nunca foi executada no jogo e exige --allow-natives no cliente.", "Calling a native with the wrong signature can crash the game. The generic call has never run in the game and requires --allow-natives on the client.", "Вызов натива с неверной сигнатурой может обрушить игру. Универсальный вызов ни разу не выполнялся в игре и требует --allow-natives на клиенте."],
    notEncodable: ["CallNativeAsync não consegue enviar estes argumentos:", "CallNativeAsync cannot send these arguments:", "CallNativeAsync не может передать эти аргументы:"],
    why: { s: ["estrutura ou parâmetro de saída", "structure or output parameter", "структура или выходной параметр"], q: ["valor de 64 bits ou ponteiro", "64-bit value or pointer", "64-битное значение или указатель"], ref: ["referência de entidade fora da primeira posição", "entity reference outside the first position", "ссылка на объект не на первом месте"], kind: ["referência de um tipo que a API não cria", "reference to a kind the API does not create", "ссылка на тип, который API не создаёт"], many: ["argumentos demais", "too many arguments", "слишком много аргументов"] },
    refOrVec: ["referência ou Vector3", "reference or Vector3", "ссылка или Vector3"],
    ret16: ["16 bytes: NativeResult só guarda os primeiros 8.", "16 bytes: NativeResult only keeps the first 8.", "16 байт: NativeResult хранит только первые 8."],
    copy: ["Copiar", "Copy", "Копировать"], copied: ["Copiado", "Copied", "Скопировано"], select: ["Selecione o código", "Select the code", "Выделите код"],
    light: ["Ativar tema claro", "Use light theme", "Включить светлую тему"], dark: ["Ativar tema escuro", "Use dark theme", "Включить тёмную тему"],
    open: ["Abrir navegação", "Open navigation", "Открыть навигацию"], close: ["Fechar navegação", "Close navigation", "Закрыть навигацию"],
    slot: ["Slot", "Slot", "Слот"], type: ["Tipo inferido", "Inferred type", "Выведенный тип"], name: ["Nome", "Name", "Имя"],
    title: ["Referência de natives · VITA Docs", "Native reference · VITA Docs", "Справочник нативов · VITA Docs"],
    missing: ["Esta entrada não existe nesta build.", "This entry does not exist in this build.", "Этой записи нет в данной сборке."]
  };
  const T = k => tx[k][L];
  const types = {
    i: ["int32", "int32", "int32"], b: ["bool", "bool", "bool"], f: ["float", "float", "float"], q: ["64 bits", "64-bit", "64 бита"], v: ["Vector3", "Vector3", "Vector3"],
    x: ["16 bytes: referência ou Vector3", "16 bytes: reference or Vector3", "16 байт: ссылка или Vector3"],
    R: ["referência de entidade", "entity reference", "ссылка на объект"],
    O: ["referência CObject", "CObject reference", "ссылка CObject"], F: ["referência fwEntity", "fwEntity reference", "ссылка fwEntity"],
    U: ["referência de classe 0x830b8272 (sem nome)", "reference to class 0x830b8272 (unnamed)", "ссылка на класс 0x830b8272 (без имени)"],
    P: ["referência CPed", "CPed reference", "ссылка CPed"], V: ["referência CVehicle", "CVehicle reference", "ссылка CVehicle"],
    E: ["referência CEntity", "CEntity reference", "ссылка CEntity"], D: ["referência CDynamicEntity", "CDynamicEntity reference", "ссылка CDynamicEntity"],
    s: ["estrutura (não separada)", "structure (not split)", "структура (не разделена)"], _: ["não lido", "not read", "не читается"],
    n: ["nenhum observado", "none observed", "не обнаружен"], "?": ["não reconhecido", "not recognised", "не распознан"]
  };
  const short = { i: "int", b: "bool", f: "float", q: "i64", v: "Vector3", x: "x16", R: "Entity", O: "Object", F: "Entity", U: "Ref", P: "Ped", V: "Vehicle", E: "Entity", D: "Entity", s: "struct…", _: "_", n: "void?", "?": "?" };
  const evText = {
    live: ["executado por C#", "run from C#", "выполнено из C#"], server: ["servidor", "server", "сервер"], part: ["executado em parte", "partly run", "выполнено частично"],
    none: ["não executado", "not run", "не выполнялось"], sim: ["testado com motor falso", "tested with a fake engine", "проверено с имитацией движка"],
    run: ["executada no jogo", "run in the game", "выполнено в игре"], static: ["só análise estática", "static analysis only", "только статический анализ"],
    third: ["nome de terceiros", "third-party name", "стороннее имя"],
    infer: ["tipos inferidos", "inferred types", "типы выведены"]
  };
  const evClass = { live: "tag-run", run: "tag-run", server: "", part: "tag-static", none: "tag-none", sim: "tag-static", static: "tag-static", third: "tag-none", infer: "tag-none" };
  const $ = id => document.getElementById(id);
  const el = (tag, cls, text) => {
    const e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text !== undefined) e.textContent = text;
    return e;
  };
  const tag = ev => el("span", "tag " + evClass[ev], evText[ev][L]);
  const norm = s => s.normalize("NFD").replace(/[̀-ͯ]/g, "").toLowerCase();

  // ---- dados
  const info = window.VITA_INFO, data = window.VITA_NATIVES, third = window.VITA_NAMES;
  const items = [], groups = [], byKey = new Map();
  info.api.forEach(g => {
    const key = "api:" + g.ns;
    groups.push({ key, label: g.ns, api: true, n: g.items.length });
    g.items.forEach(([sig, ret, ev, text, op]) => {
      const name = g.ns + "." + sig.split(/[(<]/)[0];
      const it = { api: true, group: key, name, sig: g.ns + "." + sig, ret, ev, text: text[L], op, path: "api/" + name };
      it.find = norm([it.sig, ret, it.text, op || ""].join(" "));
      items.push(it); byKey.set(it.path, it);
    });
  });
  data.groups.forEach(g => {
    const key = "nat:" + (g.other ? "other" : g.first);
    const hint = info.groupHints[g.first];
    const label = g.other ? T("other") : "0x" + g.first;
    groups.push({ key, label, hint, n: g.rows.length });
    g.rows.forEach(([hash, rva, args, ret]) => {
      const k = info.known[hash];
      const e = third.names[hash];
      const it = { hash, rva, args, ret, known: k, ext: e, group: key, name: k ? k.name : e ? e[0] : "0x" + hash, ev: k ? k.ev : e ? "third" : "infer", path: "native/0x" + hash };
      it.find = norm(["0x" + hash, "0x" + rva, e ? e[0].replace(/_/g, " ") + " " + e[0] + " " + e[1] : "", k ? k.name.replace(/_/g, " ") + " " + k.name + " " + k.text[L] : ""].join(" "));
      items.push(it); byKey.set(it.path, it);
    });
  });

  // ---- assinatura e exemplo
  const REF = "PVEDOFUR";
  const REFS = ["entity", "ped", "vehicle", "attacker"];
  function params(it) {
    const out = [];
    let slot = 0;
    [...it.args].forEach((t, i) => {
      const n = (it.known && it.known.params[i]) || "a" + i;
      // Com identificação documentada, os 16 bytes deixam de ser ambíguos.
      const kind = t === "x" && REFS.includes(n) ? "R" : t === "x" && n === "position" ? "v" : t;
      out.push({ t: kind, slot, name: n });
      slot += "v".includes(t) || t === "x" || REF.includes(t) ? 2 : 1;
    });
    return out;
  }
  function signature(it) {
    if (it.api) return it.sig + " : " + it.ret;
    return (it.known || it.ext ? it.name : "0x" + it.hash) + "(" + params(it).map(p => short[p.t] + (p.t === "_" ? "" : " " + p.name)).join(", ") + ") : " + short[it.ret];
  }
  // Espelha os limites de NativeArg.Encode (C#) e EngineApi.native_call (Python).
  function problems(it) {
    const why = new Set(), ps = params(it);
    let bytes = 0;
    ps.forEach((p, i) => {
      if (p.t === "s") why.add("s");
      else if (p.t === "U" || p.t === "O") why.add("kind");
      else if (p.t === "q") why.add("q");
      else if (REF.includes(p.t) && i) why.add("ref");
      if (!(i === 0 && (p.t === "x" || REF.includes(p.t)))) bytes += "xv".includes(p.t) ? 16 : 8;
    });
    if (ps.length > 12 || bytes > 0x68) why.add("many");
    return [...why];
  }
  function example(it) {
    const val = (p, i) => {
      if (i === 0 && (p.t === "V" || p.name === "vehicle")) return "NativeArg.Entity(vehicle)";
      if (i === 0 && ("P" === p.t || p.name === "ped")) return "NativeArg.LocalPed";
      if (i === 0 && REF.includes(p.t)) return "NativeArg.Entity(entity)";
      if (i === 0 && p.t === "x") return "NativeArg.LocalPed /* " + T("refOrVec") + " */";
      return { i: "0", b: "false", f: "0f", v: "new Vector3(0, 0, 0)", x: "new Vector3(0, 0, 0) /* " + T("refOrVec") + " */", _: "0 /* " + types._[L] + " */" }[p.t];
    };
    const read = { i: "result.AsInt", b: "result.AsBool", f: "result.AsFloat" }[it.ret] || "result.Raw";
    const call = "player.CallNativeAsync(" + ["0x" + it.hash, ...params(it).map(val)].join(",\n        ") + ");";
    return "if (player.Supports(\"native.call\"))\n{\n    " + (it.ret === "n" ? "await " + call : "var result = await " + call + "\n    Server.Log($\"{" + read + "}\");") + "\n}";
  }

  // ---- páginas
  const main = $("native-main"), list = $("native-list"), detail = $("native-detail");
  const search = $("native-search"), fEv = $("f-evidence"), fRet = $("f-return"), fCall = $("f-callable"), fPar = $("f-param"), count = $("native-count"), more = $("native-more");
  const PAGE = 100;
  let shown = PAGE, found = [], group = "";

  function filter() {
    const words = norm(search.value.trim()).split(/\s+/).filter(Boolean);
    found = items.filter(it => (!group || it.group === group) &&
      (!fEv.value || (fEv.value === "named" ? it.known || it.ext || it.api : it.ev === fEv.value)) &&
      (!fRet.value || (!it.api && it.ret === fRet.value)) &&
      (!fPar.value || (!it.api && params(it).some(p => fPar.value.includes(p.t)))) &&
      (!fCall.checked || it.api || problems(it).length === 0) &&
      words.every(w => it.find.includes(w)));
    shown = PAGE;
    renderList();
  }
  function renderList() {
    list.replaceChildren();
    found.slice(0, shown).forEach(it => {
      const a = el("a", "native-row");
      a.href = "#" + it.path;
      const sig = el("code", "", signature(it));
      const meta = el("span", "native-meta");
      meta.append(tag(it.ev));
      if (!it.api) meta.append(el("span", "native-rva", "RVA 0x" + it.rva));
      a.append(sig, meta);
      if (it.api || it.known) a.append(el("span", "native-desc", it.api ? it.text : it.known.text[L]));
      list.append(a);
    });
    if (!found.length) list.append(el("p", "note", T("none")));
    count.textContent = T("results") + ": " + found.length.toLocaleString(root.lang);
    more.hidden = shown >= found.length;
  }
  function codeBlock(title, code) {
    const box = el("div", "code-block"), head = el("div", "code-head"), button = el("button", "copy-button", T("copy"));
    button.type = "button";
    head.append(el("span", "", title), button);
    const pre = el("pre");
    pre.append(el("code", "", code));
    box.append(head, pre);
    button.addEventListener("click", async () => {
      try { await navigator.clipboard.writeText(code); button.textContent = T("copied"); button.classList.add("copied"); }
      catch { button.textContent = T("select"); }
      setTimeout(() => { button.textContent = T("copy"); button.classList.remove("copied"); }, 1800);
    });
    return box;
  }
  function callout(title, text, neutral) {
    const c = el("div", "callout " + (neutral ? "callout-neutral" : "callout-important"));
    const b = el("div");
    if (title) b.append(el("strong", "", title));
    b.append(el("p", "", text));
    const icon = el("div", "callout-icon", neutral ? "i" : "!");
    icon.setAttribute("aria-hidden", "true");
    c.append(icon, b);
    return c;
  }
  function apiLink(name) {
    const a = el("a", "", name);
    a.href = "#api/" + name;
    return a;
  }
  function renderDetail(it) {
    detail.replaceChildren();
    const back = el("a", "native-back", T("back"));
    back.href = "#" + (group ? "group/" + group : "");
    detail.append(back);
    if (!it) { detail.append(el("p", "note", T("missing"))); return; }
    const g = groups.find(x => x.key === it.group);
    detail.append(el("div", "section-kicker", it.api ? T("api") + " / " + g.label : T("natives") + " / " + T("group") + " " + g.label));
    detail.append(el("h2", "native-title", it.name));
    const meta = el("p", "native-meta");
    meta.append(tag(it.ev));
    if (!it.api) {
      meta.append(el("code", "", "0x" + it.hash), el("span", "native-rva", "RVA 0x" + it.rva));
    } else if (it.op) {
      meta.append(el("span", "native-rva", T("operation") + ": "), el("code", "", it.op));
    }
    detail.append(meta);
    const sig = el("pre", "native-sig");
    sig.append(el("code", "", signature(it)));
    detail.append(sig);
    if (it.api) {
      detail.append(el("p", "", it.text));
      return;
    }
    detail.append(el("p", "", it.known ? it.known.text[L] : T("unknown")));
    if (it.ext) {
      const p = el("p", "note", T("third") + " " + third.levels[it.ext[2]] + ". "), a = el("a", "", it.ext[1] + "::" + it.ext[0]);
      a.href = third.source;
      p.append(a);
      detail.append(p);
    }
    if (it.known) {
      detail.append(el("p", "note", T("equivalent")));
      if (it.known.api) {
        const p = el("p");
        p.append(T("useApi") + " ", apiLink(it.known.api));
        detail.append(p);
      }
    }
    detail.append(el("h3", "", T("params")));
    const ps = params(it);
    if (ps.length) {
      const wrap = el("div", "table-wrap"), table = el("table"), head = el("tr"), body = el("tbody"), thead = el("thead");
      [T("slot"), T("name"), T("type")].forEach(h => head.append(el("th", "", h)));
      ps.forEach(p => {
        const tr = el("tr");
        tr.append(el("td", "", String(p.slot)), el("td", "", p.name), el("td", "", types[p.t][L]));
        body.append(tr);
      });
      thead.append(head);
      table.append(thead, body);
      wrap.append(table);
      detail.append(wrap);
    } else detail.append(el("p", "", T("noParams")));
    detail.append(el("p", "note", T("lower")));
    detail.append(el("h3", "", T("returns")), el("p", "", types[it.ret][L] + (it.ret === "x" ? ". " + T("ret16") : "")));
    const why = problems(it);
    detail.append(el("h3", "", T("example")));
    if (why.length) detail.append(callout("", T("notEncodable") + " " + why.map(w => tx.why[w][L]).join("; ") + ".", true));
    else detail.append(codeBlock("C# · Vita.Server", example(it)));
    detail.append(callout("", T("danger")));
    if (it.known) {
      const p = el("p", "native-source"), a = el("a", "", T("source"));
      a.href = info.docs[it.known.doc];
      p.append(a);
      detail.append(p);
    }
  }

  // ---- navegação
  const nav = $("native-nav");
  const navLinks = new Map();
  function addLink(key, label, n, hint) {
    const a = el("a", "nav-link");
    a.href = "#" + (key ? "group/" + key : "");
    a.append(el("span", "", label));
    if (hint) a.append(el("span", "nav-hint", T("hint") + " " + hint));
    a.append(el("span", "nav-count", n.toLocaleString(root.lang)));
    nav.append(a);
    navLinks.set(key, a);
  }
  nav.append(el("p", "nav-label", T("api").toUpperCase()));
  groups.filter(g => g.api).forEach(g => addLink(g.key, g.label, g.n));
  nav.append(el("p", "nav-label", T("natives").toUpperCase()));
  groups.filter(g => !g.api).forEach(g => addLink(g.key, g.label, g.n, g.hint));

  function route() {
    let h = "";
    try { h = decodeURIComponent(location.hash.slice(1)); } catch { /* hash inválido */ }
    const isItem = h.startsWith("native/") || h.startsWith("api/");
    if (isItem) {
      const key = h.startsWith("native/") ? h.toLowerCase() : h;
      const it = byKey.get(key);
      renderDetail(it);
      document.title = (it ? it.name + " · " : "") + T("title");
      mark(it ? it.group : "");
    } else {
      const g = h.startsWith("group/") ? h.slice(6) : "";
      group = groups.some(x => x.key === g) ? g : "";
      document.title = T("title");
      mark(group);
      filter();
    }
    detail.hidden = !isItem;
    main.hidden = isItem;
    $("native-intro").hidden = isItem || group !== "";
    window.scrollTo(0, 0);
    setMenu(false);
  }
  function mark(key) {
    navLinks.forEach((a, k) => {
      a.classList.toggle("active", k === key);
      if (k === key) a.setAttribute("aria-current", "location"); else a.removeAttribute("aria-current");
    });
  }
  let timer = 0;
  search.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      if (!detail.hidden) { location.hash = ""; return; } // route() filtra de novo
      filter();
    }, 120);
  });
  [fEv, fRet, fPar, fCall].forEach(f => f.addEventListener("change", filter));
  more.addEventListener("click", () => { shown += PAGE; renderList(); });
  window.addEventListener("hashchange", route);
  document.addEventListener("keydown", e => {
    if (e.key === "Escape") setMenu(false);
    if (e.key === "/" && !e.ctrlKey && !e.metaKey && !["INPUT", "TEXTAREA", "SELECT"].includes(document.activeElement.tagName)) {
      e.preventDefault();
      if (innerWidth <= 860) setMenu(true);
      search.focus();
    }
  });

  // ---- tema, menu e idioma
  const themeButton = $("theme-toggle"), menuButton = $("menu-toggle"), sidebar = $("sidebar"), backdrop = $("mobile-backdrop");
  function applyTheme(t) {
    root.dataset.theme = t;
    themeButton.setAttribute("aria-label", t === "dark" ? T("light") : T("dark"));
    themeButton.title = t === "dark" ? T("light") : T("dark");
  }
  let theme = "light";
  try { theme = localStorage.getItem("vita-docs-theme") || (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"); } catch { /* sem armazenamento */ }
  applyTheme(theme);
  themeButton.addEventListener("click", () => {
    const next = root.dataset.theme === "dark" ? "light" : "dark";
    applyTheme(next);
    try { localStorage.setItem("vita-docs-theme", next); } catch { /* sem armazenamento */ }
  });
  function setMenu(open) {
    sidebar.classList.toggle("open", open);
    backdrop.hidden = !open;
    menuButton.setAttribute("aria-expanded", String(open));
    menuButton.setAttribute("aria-label", open ? T("close") : T("open"));
    document.body.style.overflow = open ? "hidden" : "";
  }
  menuButton.addEventListener("click", () => setMenu(!sidebar.classList.contains("open")));
  backdrop.addEventListener("click", () => setMenu(false));
  window.addEventListener("resize", () => { if (innerWidth > 860 && sidebar.classList.contains("open")) setMenu(false); });
  document.querySelectorAll(".lang-switch a").forEach(a => a.addEventListener("click", () => { a.hash = location.hash; }));

  $("native-total").textContent = data.total.toLocaleString(root.lang);
  $("native-known").textContent = items.filter(i => i.known || i.ext).length.toLocaleString(root.lang);
  $("native-api").textContent = items.filter(i => i.api).length.toLocaleString(root.lang);
  route();
})();
