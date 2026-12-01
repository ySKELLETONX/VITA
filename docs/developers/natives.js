(() => {
  "use strict";
  const root = document.documentElement;
  const L = { pt: 0, en: 1, ru: 2 }[root.lang.slice(0, 2)] || 0;
  const tx = {
    api: ["API do VITA", "VITA API", "API VITA"],
    natives: ["Natives da build", "Build natives", "Нативы сборки"],
    other: ["Outros", "Other", "Прочие"],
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
    third: ["Nome do ScriptHook VI (CC BY 4.0). Confiança declarada lá:", "Name from ScriptHook VI (CC BY 4.0), not confirmed by VITA. Confidence stated there:", "Имя из ScriptHook VI (CC BY 4.0), не подтверждено VITA. Заявленная там достоверность:"],
    lower: ["Tipos lidos do código do handler; nomes de parâmetros são de terceiros. Um inteiro pode ser hash, booleano ou enumeração.", "Types read from the handler's code; parameter names are third-party. An integer may be a hash, boolean or enumeration.", "Типы прочитаны из кода обработчика; имена параметров сторонние. Целое может быть хешем, флагом или перечислением."],
    danger: ["O servidor e a ponte conferem tipos e quantidade, mas um valor errado ainda pode derrubar o jogo. Exige --allow-natives no cliente.", "The server and the bridge check types and count, but a wrong value can still crash the game. Needs --allow-natives on the client.", "Сервер и мост проверяют типы и количество, но неверное значение всё же может обрушить игру. Нужен --allow-natives на клиенте."],
    copy: ["Copiar", "Copy", "Копировать"], copied: ["Copiado", "Copied", "Скопировано"], select: ["Selecione o código", "Select the code", "Выделите код"],
    light: ["Ativar tema claro", "Use light theme", "Включить светлую тему"], dark: ["Ativar tema escuro", "Use dark theme", "Включить тёмную тему"],
    open: ["Abrir navegação", "Open navigation", "Открыть навигацию"], close: ["Fechar navegação", "Close navigation", "Закрыть навигацию"],
    slot: ["Slot", "Slot", "Слот"], type: ["Tipo inferido", "Inferred type", "Выведенный тип"], name: ["Nome", "Name", "Имя"],
    title: ["Referência de natives · VITA Docs", "Native reference · VITA Docs", "Справочник нативов · VITA Docs"],
    missing: ["Esta entrada não existe nesta build.", "This entry does not exist in this build.", "Этой записи нет в данной сборке."]
  };
  const T = k => tx[k][L];
  const types = {
    i: ["int32", "int32", "int32"], h: ["hash de 32 bits", "32-bit hash", "32-битный хеш"], b: ["bool", "bool", "bool"], f: ["float", "float", "float"],
    q: ["64 bits", "64-bit", "64 бита"], v: ["Vector3", "Vector3", "Vector3"], P: ["ped", "ped", "пед"], V: ["veículo", "vehicle", "транспорт"], O: ["objeto", "object", "объект"],
    E: ["entidade", "entity", "сущность"], I: ["saída int32", "int32 output", "выход int32"], H: ["saída hash", "hash output", "выход хеш"], B: ["saída bool", "bool output", "выход bool"],
    F: ["saída float", "float output", "выход float"], W: ["saída Vector3 (ou float)", "Vector3 output (or float)", "выход Vector3 (или float)"],
    p: ["ponteiro de estrutura", "structure pointer", "указатель на структуру"], s: ["texto do script", "script string", "строка скрипта"],
    A: ["16 bytes que não são referência nem vetor", "16 bytes, neither reference nor vector", "16 байт: не ссылка и не вектор"], X: ["mais de 16 bytes", "more than 16 bytes", "более 16 байт"], n: ["nenhum", "none", "нет"]
  };
  const short = { i: "int", h: "hash", b: "bool", f: "float", q: "long", v: "Vector3", P: "Ped", V: "Vehicle", O: "Object", E: "Entity", I: "out int", H: "out hash", B: "out bool", F: "out float", W: "out Vector3", p: "struct", s: "string", A: "x16", X: "struct", n: "void" };
  const evText = {
    live: ["executado por C#", "run from C#", "выполнено из C#"], server: ["servidor", "server", "сервер"], part: ["executado em parte", "partly run", "выполнено частично"],
    none: ["não executado", "not run", "не выполнялось"], sim: ["testado com motor falso", "tested with a fake engine", "проверено с имитацией движка"],
    run: ["executada no jogo", "run in the game", "выполнено в игре"], static: ["só análise estática", "static analysis only", "только статический анализ"],
    confirm: ["efeito conferido no jogo", "effect checked in the game", "эффект проверен в игре"],
    tried: ["executada no jogo", "ran in the game", "выполнена в игре"],
    refused: ["recusada pela ponte", "refused by the bridge", "отклоняется мостом"],
    third: ["nome de terceiros", "third-party name", "стороннее имя"],
    infer: ["tipos inferidos", "inferred types", "типы выведены"]
  };
  const evClass = { confirm: "tag-run", tried: "tag-run", refused: "tag-none", live: "tag-run", run: "tag-run", server: "", part: "tag-static", none: "tag-none", sim: "tag-static", static: "tag-static", third: "tag-none", infer: "tag-none" };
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
  const info = window.VITA_INFO, data = window.VITA_NATIVES, third = window.VITA_NAMES, cat = window.VITA_CATALOG, X = window.VITA_TEXT, U = X.ui;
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
  const bare = n => n.replace(/^_/, "");
  const byName = new Map();
  const order = data.groups.flatMap(g => g.rows).sort((a, b) => parseInt(a[1], 16) - parseInt(b[1], 16));
  // Vizinhos de nome conferido pela ordem do código: dizem em que faixa alfabética uma native sem nome está.
  const around = new Map();
  let before = null, open = [];
  order.forEach(([hash]) => {
    const n = third.names[hash];
    if (n && n[2] <= 4) { open.forEach(h => around.get(h).push(hash)); open = []; before = hash; }
    else { around.set(hash, [before]); open.push(hash); }
  });
  const spaceCount = new Map();
  data.groups.forEach(g => {
    const key = "nat:" + (g.other ? "other" : g.first);
    const seen = new Map();
    g.rows.forEach(([hash]) => { const n = third.names[hash]; if (n) seen.set(n[1], (seen.get(n[1]) || 0) + 1); });
    const hint = [...seen].sort((a, b) => b[1] - a[1]).filter((x, i) => i < 4 && x[1] >= 7).map(x => x[0]).join(" · ");
    const label = g.other ? T("other") : "0x" + g.first;
    groups.push({ key, label, hint, n: g.rows.length, seen });
    g.rows.forEach(([hash, rva]) => {
      const k = info.known[hash], e = third.names[hash], c = cat[hash] || {};
      const trial = c.e, sig = c.s || "", ret = c.t || "n", flags = c.o || 0;
      const refused = flags & 1 ? "thread" : flags & 2 ? "crash" : /[psA]/.test(sig) || "XA".includes(ret) ? "type" : "";
      const ev = trial && trial[0] === "s" ? "confirm" : k && k.ev !== "static" ? k.ev : refused && !k ? "refused" : trial && trial[0] !== "x" ? "tried" : k ? k.ev : e ? "third" : "infer";
      const it = { hash, rva, c, sig, ret, refused, trial, known: k, ext: e, group: key, name: k ? k.name : e ? e[0] : "0x" + hash, ev, path: "native/0x" + hash, space: e ? e[1] : (c.d && (c.d.t || (c.d.n && c.d.n[1] > 1 && c.d.n[0]))) || c.ns || "" };
      it.guess = !e && !!it.space;
      it.text = summary(it);
      it.find = norm(["0x" + hash, "0x" + rva, it.name, it.name.replace(/_/g, " "), it.space, it.text, ((it.c.d || {}).p || "") + " " + [...((it.c.d || {}).l || []), ...((it.c.d || {}).s || []), (it.c.d || {}).m || ""].join(" "), e ? e[0].replace(/_/g, " ") + " " + e[0] : "", (c.k || []).join(" "), termList(it.name).join(" ")].join(" "));
      if (e) { spaceCount.set(e[1], (spaceCount.get(e[1]) || 0) + 1); byName.set(bare(e[0]), it); }
      items.push(it); byKey.set(it.path, it);
    });
  });

  // ---- explicação
  function termList(name) {
    if (L === 1 || !/^_?[A-Z]/.test(name)) return [];
    const seen = new Set();
    return bare(name).split("_").slice(1).filter(w => X.words[w] && !seen.has(w) && seen.add(w)).map(w => w.toLowerCase() + " = " + X.words[w][L ? 1 : 0]);
  }
  function fromName(name) {
    const w = bare(name).split("_"), verb = X.verbs[w[0]];
    const rest = (verb ? w.slice(1) : w).join(" ").toLowerCase();
    return (verb ? verb[L] + " " : "") + "“" + rest + "”";
  }
  function shape(it) {
    const list = [...it.sig].map(s => types[s][L]);
    return U.takes[L] + " " + (list.length ? list.join(", ") : U.nothing[L]) + (it.ret === "n" ? "" : "; " + U.gives[L] + " " + types[it.ret][L]) + ".";
  }
  function summary(it) {
    if (it.known) return it.known.text[L];
    if (it.ext) { const g = X.guides[bare(it.ext[0])]; return g ? g[L] : fromName(it.ext[0]) + "."; }
    return it.c.m ? it.c.m + " (ScriptHook VI)" : guess(it);
  }
  // ---- sem nome: só deduções, cada uma com o método e a precisão medida
  function fill(text, ...v) { return v.reduce((s, x, i) => s.replace("{" + i + "}", x), text); }
  function score(k) { const m = k.reduce((o, x) => o && o[x], window.VITA_MEASURED); return m ? m[0] + "/" + m[1] : "?"; }
  function place(path) {
    const m = /^C([0-9a-f]+)\+(.+)$/.exec(path);
    return m ? U.d.field[L] + " " + "+" + m[2] + " " + U.d.component[L] + " 0x" + m[1] : U.d.field[L] + " " + path.replace(/^[A-Z]\+/, "+");
  }
  function exact(b) {
    if (b[0] === "nop") return U.d.nop[L];
    if (b[0] === "const") return fill(U.d.const[L], b[1]);
    return fill(U.d[b[0]][L], b[2], b[0][0] === "g" && b[0] !== "get" ? "0x" + b[1] : place(b[1])) + ".";
  }
  function guess(it) {
    const d = it.c.d || {}, out = [];
    const first = d.p ? d.p.split("_")[0] : "", verb = X.verbs[first];
    const on = /^[PVOE]/.test(it.sig) ? U.d.about[L] + " " + types[it.sig[0]][L] : U.d.world[L];
    if (d.p) out.push((verb ? verb[L] + (d.p.includes("_") ? " “" + d.p.split("_").slice(1).join(" ").toLowerCase() + "…”" : "") : d.p + "…"));
    else out.push((it.ret === "n" ? U.d.action : U.d.query)[L] + " " + on);
    if (d.m) return U.d.math[L] + ": " + d.m + ".";
    if (d.b) out.push(exact(d.b));
    if (d.w) out.push(U.d.same[L] + " " + d.w.slice(0, 2).map(h => third.names[h][0]).join(", "));
    else if (d.s) out.push(U.d.inside[L] + ": " + d.s.slice(0, 3).join(", "));
    if (d.n) out.push((d.n[1] > 1 ? U.d.topic : U.d.maybe)[L] + ": " + d.n[0]);
    if (d.t || d.T) out.push((d.t ? U.d.topic : U.d.maybe)[L] + ": " + (d.t || d.T));
    return U.unnamed[L] + out.map(s => s.replace(/[.]$/, "")).join(". ") + ".";
  }
  function deductions(it) {
    const d = it.c.d || {}, ul = el("ul");
    const add = (text, hashes, after) => { const li = el("li", "", text); (hashes || []).forEach((h, i) => { li.append(i ? ", " : " ", nativeLink(h)); }); if (after) li.append(after); ul.append(li); };
    add(shape(it));
    if (d.m) add(U.d.math[L] + ": " + d.m + ".");
    if (d.b) add(exact(d.b));
    if (d.p) add(U.d.begins[L] + " " + d.p + " (" + fill(U.d.beginsWhy[L], score(["prefix_guide", String(Math.min(3, d.p.split("_").length))])) + ").");
    if (d.w) add(U.d.same[L], d.w, ".");
    if (d.t || d.T) add((d.t ? U.d.topic : U.d.maybe)[L] + ": " + (d.t || d.T) + " — " + X.spaces[d.t || d.T][L] + " (" + fill(U.d.topicWhy[L], score([d.t ? "topic" : "topic_wide"])) + ").");
    if (d.n) add((d.n[1] > 1 ? U.d.topic : U.d.maybe)[L] + ": " + d.n[0] + " — " + X.spaces[d.n[0]][L] + " (" + fill(U.d.placeWhy[L], score(["place", String(d.n[1])]), d.n[1]) + ").");
    if (d.c) add(U.d.like[L] + ":", d.c, ".");
    (d.u || []).forEach(([f, names]) => add(U.d.calls[L] + " 0x" + f + ", " + U.d.callsWith[L], names, "."));
    if (d.s) add(U.d.inside[L] + ": " + d.s.join(", ") + ".");
    if (d.l) add(U.d.texts[L] + ": " + d.l.join(", ") + ".");
    if (!d.b && !d.w && !d.m) add(U.d.open[L]);
    return ul;
  }
  function notes(it) {
    const n = bare(it.ext ? it.ext[0] : ""), out = [];
    if (/_THIS_FRAME/.test(n)) out.push("frame");
    if (/^(REQUEST|HAS)_.*(LOADED|MODEL|DICT|SET|ASSET|REQUEST)|^REQUEST_/.test(n)) out.push("load");
    if (/^TASK_/.test(n)) out.push("task");
    if (it.space === "NETWORK") out.push("net");
    if (/^(STATS|UNLOCK|COLLECTABLE|INVENTORY)$/.test(it.space) && it.ret === "n") out.push("save");
    if (it.sig.includes("h")) out.push("hash");
    if (params(it).some(p => p.t === "q" && /model/i.test(p.name))) out.push("model");
    if (/[IHBFW]/.test(it.sig)) out.push("out");
    if ("PVOE".includes(it.ret)) out.push("ref");
    if (/heading/i.test(n + (it.c.p || []).join(" "))) out.push("heading");
    out.push("local");
    return out;
  }

  // ---- assinatura e exemplo
  function params(it) {
    let slot = 0;
    return [...it.sig].map((s, i) => {
      const p = { t: s, slot, name: (it.known && it.known.params[i]) || (it.c.p || [])[i] || "a" + i };
      slot += "vPVOEA".includes(s) ? 2 : 1;
      return p;
    });
  }
  function signature(it) {
    if (it.api) return it.sig + " : " + it.ret;
    return (it.known || it.ext ? it.name : "0x" + it.hash) + "(" + params(it).map(p => short[p.t] + " " + p.name).join(", ") + ") : " + short[it.ret];
  }
  // Os mesmos limites de NativeInfo (C#) e native_call.py (ponte).
  function problem(it) {
    if (it.refused) return it.refused;
    return it.sig.length > 12 || params(it).reduce((n, p) => n + ("vPVOE".includes(p.t) ? 16 : 8), 0) > 104 ? "many" : "";
  }
  function constant(it) {
    if (!it.ext) return "0x" + it.hash;
    const n = it.ext[0];
    return "NativeHash." + it.ext[1] + "." + (/^[0-9]/.test(n) || n === it.ext[1] ? "_" + n : n);
  }
  function example(it) {
    const val = p => {
      if (p.t === "V") return "car";
      if (p.t === "O") return "NativeArg.Null";
      if (p.t === "P" || p.t === "E") return /target|attacker|killed|other|2$|1$/i.test(p.name) ? "npc" : "NativeArg.LocalPed";
      if ("IHBFW".includes(p.t)) return "NativeArg.Out";
      if (p.t === "h") return "GameHash.Joaat(\"NAME\")";
      if (p.t === "q") return /model/i.test(p.name) ? "GameHash.Model(\"akane\")" : "0L";
      return { i: "0", b: "true", f: /scale|multiplier|speed/i.test(p.name) ? "1f" : "0f", v: "new Vector3((float)here.X, (float)here.Y, (float)here.Z)" }[p.t];
    };
    const call = "player.CallNativeAsync(" + [constant(it), ...params(it).map(p => val(p) + (/^[ihq]$/.test(p.t) ? " /* " + p.name + " */" : ""))].join(",\n        ") + ");";
    const outs = [...it.sig].filter(s => "IHBFW".includes(s)).length;
    const read = { i: "result.AsInt", h: "result.AsHash", b: "result.AsBool", f: "result.AsFloat", q: "result.AsLong", v: "result.AsVector3", P: "result.AsEntity.IsNull", V: "result.AsEntity.IsNull", O: "result.AsEntity.IsNull", E: "result.AsEntity.IsNull" }[it.ret];
    const show = [...(read ? [read] : []), ...Array.from({ length: outs }, (_, i) => "result.Outs[" + i + "]")];
    const uses = [[/\bnpc\b/, "npc = CreateNpcAsync"], [/\bcar\b/, "car = CreateVehicleAsync"], [/\bhere\b/, "here = player.Pose.Value"]].filter(u => u[0].test(call)).map(u => u[1]);
    const head = uses.length ? "// " + uses.join("; ") + "\n" : "";
    return head + "if (player.Supports(\"native.call\"))\n{\n    " + (show.length ? "var result = await " + call + "\n    Server.Log($\"" + show.map(s => "{" + s + "}").join(" ") + "\");" : "await " + call) + "\n}";
  }

  // ---- páginas
  const main = $("native-main"), list = $("native-list"), detail = $("native-detail");
  const search = $("native-search"), fEv = $("f-evidence"), fRet = $("f-return"), fCall = $("f-callable"), fPar = $("f-param"), fSpace = $("f-space"), count = $("native-count"), more = $("native-more");
  const PAGE = 100;
  let shown = PAGE, found = [], group = "";

  function filter() {
    const words = norm(search.value.trim()).split(/\s+/).filter(Boolean);
    found = items.filter(it => (!group || it.group === group) &&
      (!fEv.value || (fEv.value === "named" ? it.known || it.ext || it.api : it.ev === fEv.value)) &&
      (!fRet.value || (!it.api && fRet.value.includes(it.ret))) &&
      (!fPar.value || (!it.api && [...it.sig].some(s => fPar.value.includes(s)))) &&
      (!fSpace.value || it.space === fSpace.value) &&
      (!fCall.checked || it.api || !problem(it)) &&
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
      a.append(el("span", "native-desc", (it.space && !it.api ? it.space + (it.guess ? "? · " : " · ") : "") + it.text));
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
  function nativeLink(hash) {
    const it = byKey.get("native/0x" + hash), a = el("a", "", it ? it.name : "0x" + hash);
    a.href = "#native/0x" + hash;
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
    detail.append(el("h3", "", U.purpose[L]), el("p", "", it.text));
    const guide = it.ext && X.guides[bare(it.ext[0])];
    if (guide && it.known) detail.append(el("p", "", guide[L]));
    if (it.ext && !it.known && !guide) detail.append(el("p", "note", (it.ev === "confirm" ? U.fromNameOk : U.fromName)[L] + "."));
    const words = it.ext ? termList(it.ext[0]) : [];
    if (words.length) detail.append(el("p", "", U.terms[L] + ": " + words.join("; ") + "."));
    if (it.space && X.spaces[it.space]) detail.append(el("p", "", U.space[L] + " " + it.space + (it.guess ? "?" : "") + ": " + X.spaces[it.space][L] + "."));
    if (it.ext) {
      const p = el("p", "note", T("third") + " " + third.levels[it.ext[2]] + ". "), a = el("a", "", it.ext[1] + "::" + it.ext[0]);
      a.href = third.source;
      p.append(a);
      detail.append(p);
    } else {
      detail.append(el("h3", "", U.deduced[L]), deductions(it));
      if (it.c.k) detail.append(el("p", "note", U.candidates[L] + " " + it.c.k.join(", ") + "."));
      const near = (around.get(it.hash) || []).filter(Boolean);
      if (near.length === 2) {
        const p = el("p", "", U.between[L] + " ");
        near.forEach((h, i) => { if (i) p.append(" / "); p.append(nativeLink(h)); });
        p.append(" (" + U.betweenNote[L] + ").");
        detail.append(p);
      }
    }
    if (it.known) {
      detail.append(el("p", "note", T("equivalent")));
      if (it.known.api) {
        const p = el("p");
        p.append(T("useApi") + " ", apiLink(it.known.api));
        detail.append(p);
      }
    }
    if (it.trial) {
      detail.append(el("h3", "", U.tried[L] + " · " + window.VITA_TRIAL_DATE));
      detail.append(el("p", "", U.t[it.trial[0]][L] + (it.trial[1] && it.trial[0] !== "x" ? ": " + it.trial[1] : "") + "."));
      if (it.trial[0] === "q") detail.append(el("p", "note", U.trialNote[L]));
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
    detail.append(el("h3", "", T("returns")), el("p", "", types[it.ret][L]));
    detail.append(el("h3", "", U.use[L]));
    const why = problem(it);
    if (why) detail.append(callout("", U.refuse[why][L], true));
    else {
      const ul = el("ul");
      notes(it).forEach(n => ul.append(el("li", "", U.n[n][L])));
      detail.append(ul, codeBlock("C# · Vita.Server", example(it)), callout("", T("danger")));
    }
    const f = it.c.f || {};
    detail.append(el("h3", "", U.code[L]));
    const facts = el("ul"), line = (k, list) => { if (list && list.length) facts.append(el("li", "", k[L] + ": " + list.map(x => x.replace(/^C([0-9a-f]+)\+/, "0x$1+").replace(/^[A-Z]\+/, "+")).join(", "))); };
    line(U.reads, f.r); line(U.writes, f.w); line(U.greads, (f.gr || []).map(x => "0x" + x)); line(U.gwrites, (f.gw || []).map(x => "0x" + x));
    if (f.c) facts.append(el("li", "", U.command[L] + " 0x" + f.c + ", " + f.n + " " + U.size[L]));
    if (it.c.u && it.c.u[0]) facts.append(el("li", "", U.sites[L] + " " + it.c.u[0].toLocaleString(root.lang) + " " + U.times[L] + " " + it.c.u[1] + " " + U.scripts[L] + " (ScriptHook VI)"));
    detail.append(facts);
    if (it.c.x) {
      detail.append(el("h3", "", U.related[L]), el("p", "note", U.share[L] + "."));
      const ul = el("ul");
      it.c.x.forEach(h => { const li = el("li"); li.append(nativeLink(h)); ul.append(li); });
      detail.append(ul);
    }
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
    if (hint) a.append(el("span", "nav-hint", hint));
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
  [fEv, fRet, fPar, fCall, fSpace].forEach(f => f.addEventListener("change", filter));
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

  [...spaceCount].sort().forEach(([n, c]) => {
    const o = el("option", "", n + " (" + c + ")");
    o.value = n;
    fSpace.append(o);
  });
  const topics = $("native-topics");
  X.topics.list.forEach(([title, names]) => {
    const box = el("div"), ul = el("p", "native-topic-links");
    names.map(n => byName.get(n)).filter(Boolean).forEach((it, i) => { if (i) ul.append(" · "); const a = el("a", "", it.name); a.href = "#" + it.path; ul.append(a); });
    box.append(el("strong", "", title[L]), ul);
    topics.append(box);
  });
  const spaces = $("native-spaces");
  [...spaceCount].sort((a, b) => b[1] - a[1]).forEach(([n, c]) => {
    const tr = el("tr"), b = el("button", "native-space", n);
    b.type = "button";
    b.addEventListener("click", () => { fSpace.value = n; if (location.hash.length > 1) location.hash = ""; else filter(); $("native-main").scrollIntoView(); });
    const td = el("td");
    td.append(b);
    tr.append(td, el("td", "", String(c)), el("td", "", X.spaces[n] ? X.spaces[n][L] : ""));
    spaces.append(tr);
  });
  const tested = items.filter(i => i.trial && i.trial[0] !== "x");
  $("native-tried").textContent = tested.length.toLocaleString(root.lang);
  $("native-callable").textContent = items.filter(i => !i.api && !problem(i)).length.toLocaleString(root.lang);
  $("native-total").textContent = data.total.toLocaleString(root.lang);
  $("native-known").textContent = items.filter(i => i.known || i.ext).length.toLocaleString(root.lang);
  $("native-api").textContent = items.filter(i => i.api).length.toLocaleString(root.lang);
  route();
})();
