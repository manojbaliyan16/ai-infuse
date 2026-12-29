// The screen's behaviour. Everything from a PDF or the model is put on the page as text, never as HTML.
const $ = s => document.querySelector(s);
const state = { docs: [], history: [], file: null, page: 1, marks: {}, busy: false };

// (127) Build an element with attributes and children.
function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(props)) {
    if (key === "class") node.className = value;
    else if (key.startsWith("on")) node[key] = value;
    else node.setAttribute(key, value);
  }
  node.append(...children.filter(c => c !== null && c !== undefined));
  return node;
}
const plural = (n, word) => `${n} ${word}${n === 1 ? "" : "s"}`;
const pageUrl = (file, page) => `/api/page?file=${encodeURIComponent(file)}&number=${page}`;

// (128) Call the server and explain a failure in words.
async function api(path, options = {}) {
  const reply = await fetch(path, options);
  if (!reply.ok) throw new Error((await reply.json().catch(() => ({}))).detail || "The server did not answer. Try again.");
  return reply.json();
}
const json = body => ({ method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });

// (129) Turn the model's simple Markdown into elements, with a clickable chip at each citation.
function answerNodes(text, sources) {
  const inline = line => {
    // single asterisks mean italics, which are not shown: drop them and keep **bold**
    line = line.replace(/(?<!\*)\*(?!\*)/g, "");
    const out = [];
    const pattern = /\*\*(.+?)\*\*|[\[(]?\b([\w.-]+\.pdf)\b,?\s*(?:page|p\.)\s*(\d+)[\])]?/gi;
    let last = 0, match;
    while ((match = pattern.exec(line))) {
      out.push(line.slice(last, match.index));
      if (match[1]) out.push(el("strong", {}, ...inline(match[1])));
      else {
        const file = match[2], page = Number(match[3]);
        const source = sources.find(s => s.file === file && s.page === page) || { file, page };
        out.push(state.docs.some(d => d.name === file)
          ? el("button", { class: "cite", title: `${file}, page ${page}`, onclick: () => open(source) }, `p. ${page}`) : match[0]);
      }
      last = pattern.lastIndex;
    }
    out.push(line.slice(last));
    return out;
  };
  const nodes = []; let list = null;
  for (const raw of text.split("\n")) {
    const line = raw.trim().replace(/^#+\s*/, "");
    if (!line) { list = null; continue; }
    const bullet = line.match(/^[-•*]\s+(.*)/);
    if (bullet) { if (!list) nodes.push(list = el("ul")); list.append(el("li", {}, ...inline(bullet[1]))); }
    else { list = null; nodes.push(el("p", {}, ...inline(line))); }
  }
  return nodes;
}

// (130) The shelf of documents, each with a picture of its first page.
function renderDocs() {
  $("#docs").replaceChildren(...state.docs.map(d => el("li", { class: "doc", "aria-current": String(d.name === state.file) },
    el("button", { type: "button", title: d.name, onclick: () => open({ file: d.name, page: 1 }) },
      d.pages ? el("img", { src: pageUrl(d.name, 1), alt: "" }) : el("b", {}, "·"),
      el("span", {}, d.name, el("small", {}, d.status || (d.pages ? `${plural(d.pages, "page")}, ready` : "add again to see pages")))),
    d.status ? null : el("span", { class: "acts" },
      el("button", { title: "Remove", "aria-label": `Remove ${d.name}`, onclick: () => remove(d.name) }, "✕"),
      el("button", { title: "Map relationships", "aria-label": `Map relationships in ${d.name}`, onclick: () => buildGraph(d.name) }, "⛓")))));
}

// (131) A line in the conversation that is not an answer.
function notice(text, kind = "wait") {
  const node = el("div", { class: "a " + kind }, text);
  $("#thread").append(node); node.scrollIntoView({ block: "end" });
  return node;
}

// (132) Ask a question and fill the answer as it arrives.
async function ask(question) {
  question = question.trim();
  if (!question || state.busy) return;
  state.busy = true; $(".send").disabled = true; $("main").classList.add("talking");
  $("#thread").append(el("div", { class: "q" }, question));
  const answer = notice("Searching your pages...");
  $("#question").value = "";
  let last = null;
  try {
    const reply = await fetch("/api/ask", json({ question, history: state.history.slice(-6), agent: $("#agent").checked,
      technique: $("#technique").value, graph: $("#graph").checked, key: $("#key").value.trim() }));
    if (!reply.ok) throw new Error("The server did not answer. Reload the page and try again.");
    const reader = reply.body.getReader(), decoder = new TextDecoder();
    let buffer = "";
    for (;;) {
      const { done, value } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const lines = buffer.split("\n"); buffer = lines.pop();
      for (const line of lines.filter(Boolean)) {
        last = JSON.parse(line);
        show(answer, last);
      }
    }
    if (!last?.done) throw new Error("The connection was lost. Try again.");
  } catch (error) { answer.className = "a error"; answer.textContent = error.message; last = null; }
  if (last && !last.error) state.history.push({ role: "user", content: question }, { role: "assistant", content: last.answer });
  state.busy = false; $(".send").disabled = false;
}

// (133) Draw one update of an answer.
function show(answer, event) {
  const sources = event.sources || [];
  answer.className = event.error ? "a error" : "a";
  answer.replaceChildren(
    ...(event.steps?.length ? [el("ul", { class: "steps" }, ...event.steps.map(s => el("li", {}, s)))] : []),
    ...answerNodes(event.error || event.answer || "Thinking...", sources));
  if (event.done && sources.length) {
    sources.forEach(s => state.marks[`${s.file}:${s.page}`] = s.boxes);
    answer.append(el("div", { class: "sources" }, ...sources.map(s =>
      el("button", { class: "cite", onclick: () => open(s) }, `${s.file}, page ${s.page}`))));
    open(sources[0]);
  }
  $("#thread").scrollTop = $("#thread").scrollHeight;
}

// (134) Show one page and bring its marked lines into view.
function open(source) {
  state.file = source.file; state.page = source.page;
  if (source.boxes) state.marks[`${source.file}:${source.page}`] = source.boxes;
  renderDocs(); renderPage();
}
function renderPage() {
  const doc = state.docs.find(d => d.name === state.file && d.pages);
  $(".tools").hidden = !doc;
  const hint = state.docs.length ? "Ask a question and the page that answers it lights up here." : "Add a PDF to begin. Then ask, and watch the page answer.";
  if (!doc) { $("#page").replaceChildren(el("div", { class: "blank" }, hint)); return; }
  $("#v-name").textContent = doc.name; $("#v-page").textContent = `page ${state.page} of ${doc.pages}`;
  $("#prev").disabled = state.page <= 1; $("#next").disabled = state.page >= doc.pages;
  const image = el("img", { src: pageUrl(doc.name, state.page), alt: `Page ${state.page} of ${doc.name}` });
  const sheet = el("div", { class: "sheet" }, image);
  for (const [x, y, w, h] of state.marks[`${state.file}:${state.page}`] || []) {
    const mark = el("i", { class: "hl" });
    Object.assign(mark.style, { left: x + "%", top: y + "%", width: w + "%", height: h + "%" });
    sheet.append(mark);
  }
  $("#page").replaceChildren(sheet);
  image.onload = () => { const first = sheet.querySelector(".hl"); $("#page").scrollTop = first ? Math.max(0, first.offsetTop - $("#page").clientHeight / 2) : 0; };
}

// (135) Documents: list, add, remove, map.
async function refresh() {
  state.docs = await api("/api/documents");
  renderDocs(); renderPage();
}
async function change(work) {
  try { const report = await work(); (report.messages || [report.message]).filter(m => m && !/: (added|removed)/.test(m)).forEach(m => notice(m)); }
  catch (error) { notice(error.message, "error"); }
  await refresh();
}
function upload(files) {
  const form = new FormData(), names = [...files].map(f => f.name);
  [...files].forEach(f => form.append("files", f));
  state.docs = [...state.docs.filter(d => !names.includes(d.name)), ...names.map(name => ({ name, status: "Reading..." }))];
  renderDocs();
  names.forEach(n => Object.keys(state.marks).filter(k => k.startsWith(n + ":")).forEach(k => delete state.marks[k]));
  change(() => api("/api/documents", { method: "POST", body: form }));
}
function remove(name) {
  if (!confirm(`Remove ${name}?`)) return;
  if (state.file === name) state.file = null;
  change(() => api(`/api/documents/${encodeURIComponent(name)}`, { method: "DELETE" }));
}
async function buildGraph(name) {
  notice(`Mapping relationships in ${name}...`);
  change(() => api("/api/graph", json({ file: name, key: $("#key").value.trim() })));
}

$("#composer").onsubmit = e => { e.preventDefault(); ask($("#question").value); };
$("#file").onchange = e => { if (e.target.files.length) upload(e.target.files); e.target.value = ""; };
$("#settings-open").onclick = () => $("#settings").showModal();
$("#prev").onclick = () => { state.page--; renderPage(); };
$("#next").onclick = () => { state.page++; renderPage(); };
$("#big").onclick = () => { const big = $("main").classList.toggle("big"); $("#big").setAttribute("aria-pressed", big); $("#big").textContent = big ? "Shrink" : "Enlarge"; };

(async () => {
  try {
    const info = await api("/api/session");
    $("#key-field").hidden = !info.shared; $("#limit").textContent = `up to ${info.maxFiles}`;
    await refresh();
  } catch (error) { notice(error.message, "error"); }
})();
