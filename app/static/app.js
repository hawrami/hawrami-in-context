const $ = (s, r = document) => r.querySelector(s);
const el = (t, props = {}, ...kids) => {
  const n = Object.assign(document.createElement(t), props);
  n.append(...kids.filter(k => k != null));
  return n;
};
const fill = (n, ...kids) => n.replaceChildren(...kids.filter(k => k != null));
const num = n => Number(n).toLocaleString("en-US");
const arabic = s => /[؀-ۿ]/.test(s);
let stats = null, layout = null, ticket = 0;
// recorded runs read the whole corpus, so their marks need its sizes even where the two book blocks have not been fetched
const layoutReady = fetch("/static/recorded_layout.json").then(r => r.json()).then(l => { layout = l; }).catch(() => {});

const statsReady = fetch("/api/stats").then(r => r.json()).then(s => {
  stats = s;
  $("#size").textContent = `${num(s.entries)} numbered entries, about ${num(s.tokens)} tokens. ` +
    (s.sample ? "This is a small sample of the corpus." : "In whole-corpus mode the model reads all of it for every request.");
  $("#legend").append(...s.blocks.map(b => el("div", {},
    el("strong", { textContent: b.key }),
    el("span", {}, b.title, el("small", { textContent: `${b.source || ""}${b.licence ? " (" + b.licence + ")" : ""}` })),
    el("span", { className: "n e", textContent: `${num(b.entries)} entries` }),
    el("span", { className: "n", textContent: `${num(b.tokens)} tokens` }))));
}).catch(() => { $("#size").textContent = "The server did not answer. Check that it is running, then reload."; });

function strip(run) {
  const NS = "http://www.w3.org/2000/svg", W = 1000, map = (run.recorded && layout) || stats, f = W / map.tokens;
  const svg = document.createElementNS(NS, "svg");
  svg.setAttribute("viewBox", `0 0 ${W} 22`);
  svg.setAttribute("preserveAspectRatio", "none");
  svg.setAttribute("aria-hidden", "true");
  const rect = (x, w, fill, o = 1) => {
    const r = document.createElementNS(NS, "rect");
    for (const [k, v] of Object.entries({ x, y: 0, width: w, height: 22, fill, "fill-opacity": o })) r.setAttribute(k, v);
    svg.append(r);
  };
  const full = run.ask.mode === "full";
  let at = 0;
  map.blocks.forEach((b, i) => {
    rect(at * f, Math.max(b.tokens * f - 1, .5), full ? "var(--c)" : "var(--empty)", full ? (i % 2 ? .5 : .72) : 1);
    at += b.tokens;
  });
  if (!full) run.spans.forEach(([a, n]) => rect(a * f, Math.max(n * f, .9), "var(--c)"));
  const ticks = run.evidence.map(e => {
    const b = el("button", { type: "button", className: "tick", title: e.id });
    b.style.left = `${(e.at + e.n / 2) * f / 10}%`;
    b.setAttribute("aria-label", `Open ${e.id}`);
    b.onclick = () => open_(e.id);
    return b;
  });
  const d = el("div", { className: "strip" });
  d.append(svg, ...ticks);
  return d;
}

function show(card, run) {
  const full = run.ask.mode === "full";
  const g = run.gloss.map(x => el("div", {},
    x.cite ? el("button", { type: "button", textContent: x.w, title: x.cite, onclick: () => open_(x.cite) }) : el("b", { textContent: x.w }),
    el("i", { textContent: x.m })));
  const gloss = el("div", { className: "gloss" }, ...g);
  gloss.dir = run.gloss.some(x => arabic(x.w)) ? "rtl" : "ltr";
  const out = el("p", { className: "out", textContent: run.translation });
  out.dir = arabic(run.translation) ? "rtl" : "ltr";
  out.lang = out.dir === "rtl" ? "hac" : "en";
  const items = run.items ? el("ol", { className: "set" }, ...run.items.map(x => el("li", {},
    el("b", { dir: "auto", textContent: x.item }),
    ...x.cites.slice(0, 3).map(c => el("button", { type: "button", textContent: c, onclick: () => open_(c) }))))) : null;
  fill(card,
    el("h3", { textContent: full ? "Whole corpus" : "Retrieved passages" }),
    el("p", { className: "meta", textContent:
      `Read ${num(run.prompt_tokens)} tokens, ${num(run.entries_seen)} entries. ` +
      (run.cached_tokens ? `${num(run.cached_tokens)} came from the prompt cache. ` : "") +
      `${Math.round(run.seconds)} s.` + (run.recorded ? ` Recorded ${run.recorded_at}.` : "") }),
    strip(run),
    ...(items ? [el("p", { className: "out count", textContent: run.grade ? `${run.items.length} listed, ${run.grade.correct} of the ${run.truth} true members` : `${run.items.length} listed` }), items] : [out, run.latin ? el("p", { className: "latin", textContent: `Reading: ${run.latin}` }) : null, gloss].filter(Boolean)),
    items ? null : el("ul", { className: "ev" }, ...run.evidence.map(e => el("li", {}, el("button", { type: "button", onclick: () => open_(e.id) },
      el("span", { className: "id", textContent: e.id }),
      el("span", { className: "q", dir: "auto", textContent: e.text ?? `${e.source} (text not shown: the source is in copyright)` }),
      el("span", { className: "why", textContent: e.why }))))),
    run.unsure ? el("p", { className: "unsure", textContent: "Unsure: " + run.unsure }) : null,
    run.bad_ids.length ? el("p", { className: "unsure err", textContent:
      `${run.bad_ids.length} citation${run.bad_ids.length > 1 ? "s" : ""} removed because the ID does not exist in what the model read: ${run.bad_ids.join(", ")}` }) : null);
}

async function live(ask, card, mine) {
  const t0 = Date.now();
  const say = el("p", { className: "meta" });
  let stage = "Sending";
  const tick = () => { say.textContent = `${stage}. ${Math.round((Date.now() - t0) / 1000)} s`; };
  tick();
  const timer = setInterval(tick, 1000);
  card.replaceChildren(el("h3", { textContent: ask.mode === "full" ? "Whole corpus" : "Retrieved passages" }), say, el("div", { className: "bar" }));
  const fail = m => card.replaceChildren(el("h3", { textContent: ask.mode === "full" ? "Whole corpus" : "Retrieved passages" }), el("p", { className: "err", textContent: m }));
  try {
    const r = await fetch("/api/translate", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(ask) });
    if (!r.ok) return fail((await r.json().catch(() => ({}))).detail?.toString() || "The request was refused. Check the text and try again.");
    const rd = r.body.pipeThrough(new TextDecoderStream()).getReader();
    let buf = "";
    for (;;) {
      const { value, done } = await rd.read();
      if (done) return fail("The connection closed before the answer arrived. Try again.");
      buf += value;
      let i;
      while ((i = buf.indexOf("\n\n")) >= 0) {
        const msg = buf.slice(0, i); buf = buf.slice(i + 2);
        const ev = /^event: (.+)$/m.exec(msg)?.[1], data = /^data: (.+)$/m.exec(msg)?.[1];
        if (!ev || mine !== ticket) continue;
        const v = JSON.parse(data);
        if (ev === "stage") { stage = v; tick(); }
        if (ev === "error") return fail(v);
        if (ev === "done") { await statsReady; return show(card, v); }
      }
    }
  } catch { fail("The server did not answer. Check that it is running, then try again."); }
  finally { clearInterval(timer); }
}

$("#ask").onsubmit = async e => {
  e.preventDefault();
  const f = new FormData(e.target), mode = f.get("mode"), mine = ++ticket, go = $(".go");
  const base = { text: f.get("text").trim(), direction: f.get("direction"), variety: f.get("variety") };
  const modes = mode === "both" ? ["full", "rag"] : [mode];
  const cards = modes.map(m => el("article", { className: `run ${m}` }));
  $("#results").replaceChildren(...cards);
  $("#recorded").value = "";
  go.disabled = true;
  await Promise.all(modes.map((m, i) => live({ ...base, mode: m }, cards[i], mine)));
  go.disabled = false;
};

const SAMPLE = { ask: "In which narratives (NAR entries) does the English translation mention money? Give the narrative codes.", other: $("#ask").text.value };
$("#dir").onchange = () => {
  const f = $("#ask"), ask = f.direction.value === "ask";
  $("#variety").hidden = ask;
  if (ask && f.text.value === SAMPLE.other) f.text.value = SAMPLE.ask;
  else if (!ask && f.text.value === SAMPLE.ask) f.text.value = SAMPLE.other;
};

let last;
async function open_(id) {
  last = document.activeElement;
  const r = await fetch("/api/entry?id=" + encodeURIComponent(id));
  const e = await r.json();
  if (!r.ok) return;
  const lines = t => t.split(/ \| (?=[A-Z-]+: )/).map(x => el("p", { dir: "auto", textContent: x }));
  fill($("#entry"),
    el("h3", { textContent: e.id }),
    el("p", { className: "src", textContent: `${e.title}. ${e.source || ""}${e.page ? ", p. " + e.page : ""}. ${e.licence || ""}` }),
    el("div", { className: "body" }, ...(e.text ? lines(e.text) : [el("p", { textContent: "The text is not shown here because the source is in copyright. The reference above says where to find it." })])),
    e.near.length ? el("div", { className: "near" }, el("p", { textContent: "Neighbouring entries" }), ...e.near.filter(n => n.text).map(n => el("p", { dir: "auto", textContent: `[${n.id}] ${n.text.slice(0, 260)}` }))) : null);
  $("#drawer").hidden = false;
  $("#drawer").scrollTop = 0;
  $("#close").focus();
}
const shut = () => { $("#drawer").hidden = true; last?.focus(); };
$("#close").onclick = shut;
addEventListener("keydown", e => { if (e.key === "Escape" && !$("#drawer").hidden) shut(); });

fetch("/api/recorded").then(r => r.json()).then(runs => {
  if (!runs.length) return;
  const by = new Map();
  runs.forEach(r => { const k = r.ask.direction + r.ask.variety + r.ask.text; by.set(k, [...(by.get(k) || []), r]); });
  const list = [...by.values()];
  $("#recorded").append(...list.map((g, i) => el("option", { value: i, textContent: g[0].title || g[0].ask.text.slice(0, 70) })));
  $("#recwrap").hidden = false;
  $("#recorded").onchange = async e => {
    if (e.target.value === "") return;
    ticket++;
    await Promise.all([statsReady, layoutReady]);
    const g = list[e.target.value].sort((a, b) => a.ask.mode.localeCompare(b.ask.mode));
    const f = $("#ask");
    f.text.value = g[0].ask.text; f.direction.value = g[0].ask.direction; f.variety.value = g[0].ask.variety;
    $("#variety").hidden = g[0].ask.direction === "ask";
    f.mode.value = g.length > 1 ? "both" : g[0].ask.mode;
    $("#results").replaceChildren(...g.map(r => { const c = el("article", { className: `run ${r.ask.mode}` }); show(c, { ...r, recorded: true }); return c; }));
  };
}).catch(() => {});
