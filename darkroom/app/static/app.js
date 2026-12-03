// M-Film Darkroom: the page. Talks to server.py on this computer only.
"use strict";

const $ = (id) => document.getElementById(id);
const el = (tag, cls, text) => {
  const e = document.createElement(tag);
  if (cls) e.className = cls;
  if (text != null) e.textContent = text;
  return e;
};
const api = async (path, body) => {
  const headers = { "X-Lang": LANG };
  if (body) headers["Content-Type"] = "application/json";
  const r = await fetch(path, body ? { method: "POST", headers, body: JSON.stringify(body) } : { headers });
  const j = await r.json().catch(() => ({ error: `${tr("error")} ${r.status}` }));
  if (!r.ok) throw new Error(j.error || `${tr("error")} ${r.status}`);
  return j;
};

const S = {
  films: [], byKey: {}, card: "", rolls: [], selected: new Set(),
  film: null, filmTab: 0, job: null, lb: { list: [], i: 0 }, drives: [], cardMsg: null,
};

// ---------------------------------------------------------------- start
async function init() {
  const st = await api("/api/state");
  S.films = st.films;
  S.films.forEach((f) => (S.byKey[f.key] = f));
  $("outPath").value = st.out;
  S.drives = st.drives;
  renderDrives();
  if (st.drives.length === 1) readCard(st.drives[0].path);
  renderFilmButton();
}

function renderDrives() {
  const sel = $("cardSel");
  const was = sel.value;
  sel.innerHTML = "";
  if (!S.drives.length) sel.append(new Option(tr("noCardOption"), ""));
  S.drives.forEach((d) => sel.append(new Option(d.label, d.path)));
  if (was) sel.value = was;
}

// a message in the card line, kept as a key so a change of language redraws it
function cardMsg(key, ...args) {
  S.cardMsg = [key, ...args];
  $("cardInfo").textContent = tr(key, ...args);
}
function cardText(text) {
  S.cardMsg = null;
  $("cardInfo").textContent = text;
}

// the language menu: the page redraws itself, and the server answers in the same language
const langSel = $("langSel");
for (const [code, name] of Object.entries(LANGS)) langSel.append(new Option(name, code));
langSel.value = LANG;
langSel.addEventListener("change", () => {
  setLang(langSel.value);
  renderDrives();
  if (S.cardMsg) cardMsg(...S.cardMsg);
  renderFilmButton();
  updatePanel();
  if ($("filmDlg").open) renderFilmDialog();
  if (S.card) readCard(S.card);
  if (S.job) progressText(S.job);
});
applyLang();

$("cardForm").addEventListener("submit", (e) => {
  e.preventDefault();
  const p = $("cardPath").value.trim() || $("cardSel").value;
  if (p) readCard(p);
  else cardMsg("noCardHelp");
});

async function readCard(path) {
  cardMsg("readingCard");
  try {
    const r = await api("/api/scan?card=" + encodeURIComponent(path));
    S.card = r.card;
    S.rolls = r.rolls;
    S.selected.clear();
    const frames = r.rolls.reduce((n, x) => n + x.shot, 0);
    const mfilm = r.rolls.filter((x) => x.kind !== "raw").length;
    const days = r.rolls.length - mfilm;
    const parts = [];
    if (mfilm) parts.push(tr("nRolls", mfilm));
    if (days) parts.push(tr("nDaysLoose", days));
    if (r.rolls.length) cardMsg("cardSummary", parts, frames, r.card);
    else cardMsg("nothingOnCard", r.card, r.raw);
    renderRolls();
    updatePanel();
  } catch (err) {
    cardText(err.message);
  }
}

// ---------------------------------------------------------------- the rolls as strips
function renderRolls() {
  const list = $("rollList");
  list.innerHTML = "";
  if (!S.rolls.length) {
    list.append(el("div", "empty", tr("emptyList")));
    return;
  }
  // M-Film's rolls first, newest on top; then the photos shot without a roll, by day, newest on top
  const rolls = S.rolls.filter((r) => r.kind !== "raw").reverse();
  const loose = S.rolls.filter((r) => r.kind === "raw").reverse();
  if (rolls.length && loose.length) list.append(el("h3", "list-group", tr("groupRolls", rolls.length)));
  for (const r of rolls.concat(loose)) {
    if (r === loose[0] && rolls.length) list.append(el("h3", "list-group", tr("groupLoose", loose.length)));
    const xpan = r.format === "xpan";
    const look = effectiveXpan(r);
    const rawRoll = r.kind === "raw";
    const art = el("article", "roll" + (look ? " xpan" : "") + (rawRoll ? " raw" : "") + (S.selected.has(r.id) ? " selected" : ""));
    art.tabIndex = 0;
    art.setAttribute("role", "checkbox");
    art.setAttribute("aria-checked", S.selected.has(r.id));
    art.setAttribute("aria-label", rawRoll ? `${r.model || r.tag}, ${fmtDate(r.day)}` : `${tr("roll", r.number)}, ${r.filmName}`);

    const meta = el("div", "roll-meta");
    const h = el("h3", null, rawRoll ? `${fmtDate(r.day)} ` : `${tr("roll", String(r.number).padStart(3, "0"))} `);
    h.append(el("span", "film", rawRoll ? r.model || r.tag : `${r.filmBrand ? titleBrand(r.filmBrand) + " " : ""}${r.filmName}`));
    meta.append(h);
    if (xpan) meta.append(el("span", "xp", "X-Pan"));
    const facts = rawRoll ? tr("photosInFolder", r.shot, r.folder)
      : tr("rollFacts", r.shot, r.exposures, r.loaded ? fmtDate(r.loaded) : "", r.rewound);
    meta.append(el("span", "facts", facts));
    if (!r.known && !rawRoll) meta.append(el("span", "warn", tr("unknownFilm")));
    if (r.raws < r.shot) meta.append(el("span", "warn", tr("withoutRaw", r.shot - r.raws)));
    if (r.developed.length) {
      const dl = el("div", "done-list");
      for (const d of r.developed) {
        const b = el("button", "done-chip", `${shortName(d.name)}: ${tr("nPrints", d.prints)}`);
        b.type = "button";
        b.title = tr("viewThese");
        b.addEventListener("click", (e) => { e.stopPropagation(); showFolder(r, d); });
        dl.append(b);
      }
      meta.append(dl);
    }
    art.append(meta);

    const strip = el("div", "strip");
    const edgeText = rawRoll ? `${(r.model || r.tag).toUpperCase()}   ▸ ${r.folder}`
      : `${(r.filmBrand + " " + r.filmName).toUpperCase()}   ▸ ${r.number}`;
    strip.append(el("span", "edge", (edgeText + "      ").repeat(6)));
    if (!r.frames.length) strip.append(el("span", "empty-roll", tr("nothingShot")));
    for (const f of r.frames) {
      const fig = el("figure", "frame" + (f.kind === "raw" ? "" : " bad"));
      if (f.kind === "raw") {
        const img = new Image();
        img.loading = "lazy";
        img.alt = tr("frameAlt", f.no);
        img.src = "/api/preview?path=" + encodeURIComponent(f.path);
        img.onload = () => { if (img.naturalHeight > img.naturalWidth) fig.classList.add("upright"); };
        img.onerror = () => img.replaceWith(el("div", "blank"));
        fig.append(img);
      } else {
        fig.append(el("div", "blank"));
        fig.title = tr(f.kind === "jpeg" ? "jpegOnly" : "fileMissing");
      }
      fig.append(el("figcaption", null, f.no));
      strip.append(fig);
    }
    art.append(strip);
    const toggle = () => {
      S.selected.has(r.id) ? S.selected.delete(r.id) : S.selected.add(r.id);
      art.classList.toggle("selected");
      art.setAttribute("aria-checked", S.selected.has(r.id));
      updatePanel();
    };
    art.addEventListener("click", toggle);
    art.addEventListener("keydown", (e) => { if (e.key === " " || e.key === "Enter") { e.preventDefault(); toggle(); } });
    list.append(art);
  }
}

// the frame the prints get: the roll's own, or what the panel says
function effectiveXpan(r) {
  const v = document.querySelector("input[name=xpan]:checked").value;
  return v === "on" ? true : v === "off" ? false : r.format === "xpan";
}
document.querySelectorAll("input[name=xpan]").forEach((i) => i.addEventListener("change", () => S.rolls.length && renderRolls()));

function fmtDate(s) {
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(s);
  if (!m) return s === "undated" || s === "onbekend" ? tr("undated") : s;
  const d = new Date(+m[1], +m[2] - 1, +m[3]);
  return new Intl.DateTimeFormat(LANG, { day: "numeric", month: "short", year: "numeric" }).format(d);
}

// a print folder's name without the roll's part: "ROLL_001 PORTRA400 XPAN" -> "PORTRA400 XPAN"
const shortName = (n) => n.replace(/^(ROLL_\d+|\S+_(\d{4}-\d{2}-\d{2}|onbekend|undated)_\S+) /, "");

// ---------------------------------------------------------------- the panel
function chosen() {
  return S.rolls.filter((r) => S.selected.has(r.id));
}

function updatePanel() {
  const rolls = chosen();
  const frames = rolls.reduce((n, r) => n + r.raws, 0);
  const unknown = !S.film && rolls.some((r) => !r.known);
  $("selInfo").textContent = rolls.length ? tr("selected", rolls.length, frames) : tr("clickStrip");
  if (unknown) $("selInfo").textContent += tr(rolls.some((r) => r.kind === "raw") ? "looseNeedFilm" : "rollUnknownFilm");
  const busy = S.job && !["done", "cancelled"].includes(S.job.stage);
  $("devBtn").disabled = !frames || unknown || busy;
  $("devBtn").textContent = frames ? tr("developN", frames) : tr("developBtn");
}

function renderFilmButton() {
  const f = S.film && S.byKey[S.film];
  $("filmName").textContent = f ? `${titleBrand(f.brand)} ${f.name}` : tr("asShot");
  $("filmSub").textContent = f ? tr("filmForAll", f.process, f.iso) : tr("asShotSub");
  $("filmSwatch").style.backgroundImage = f && f.sample ? `url("/static/films/${f.key}.jpg")` : "";
}
const titleBrand = (b) => (b ? b.charAt(0) + b.slice(1).toLowerCase() : "");

$("filmBtn").addEventListener("click", () => { renderFilmDialog(); $("filmDlg").showModal(); });
$("filmAsShot").addEventListener("click", () => { S.film = null; renderFilmButton(); updatePanel(); $("filmDlg").close(); });

function renderFilmDialog() {
  // the server sends each film's group as a number: 0 colour, 1 slide, 2 black & white, 3 cine, 4 other
  const groups = [...new Set(S.films.map((f) => f.group))].sort((x, y) => x - y);
  if (!groups.includes(S.filmTab)) S.filmTab = groups[0];
  const names = tr("groups");
  const tabs = $("filmTabs");
  tabs.innerHTML = "";
  for (const g of groups) {
    const b = el("button", null, `${names[g] ?? names[names.length - 1]} (${S.films.filter((f) => f.group === g).length})`);
    b.type = "button";
    b.setAttribute("role", "tab");
    b.setAttribute("aria-selected", g === S.filmTab);
    b.addEventListener("click", () => { S.filmTab = g; renderFilmDialog(); });
    tabs.append(b);
  }
  $("filmAsShot").classList.toggle("on", !S.film);
  const grid = $("filmGrid");
  grid.innerHTML = "";
  for (const f of S.films.filter((x) => x.group === S.filmTab)) {
    const b = el("button", "film-card" + (S.film === f.key ? " on" : ""));
    b.type = "button";
    if (f.sample) {
      const img = new Image();
      img.loading = "lazy";
      img.alt = "";
      img.src = `/static/films/${f.key}.jpg`;
      b.append(img);
    }
    b.append(el("b", null, f.name), el("small", null, `${titleBrand(f.brand)}, ${f.process}, ISO ${f.iso}`));
    b.addEventListener("click", () => { S.film = f.key; renderFilmButton(); updatePanel(); $("filmDlg").close(); });
    grid.append(b);
  }
}

$("outSave").addEventListener("click", async () => {
  try {
    const r = await api("/api/out", { out: $("outPath").value });
    $("outPath").value = r.out;
    if (S.card) readCard(S.card);
  } catch (err) {
    alert(err.message);
  }
});

// ---------------------------------------------------------------- developing
$("devBtn").addEventListener("click", async () => {
  const body = {
    card: S.card,
    rolls: chosen().map((r) => r.id),
    film: S.film,
    xpan: document.querySelector("input[name=xpan]:checked").value,
    size: document.querySelector("input[name=size]:checked").value,
    stamp: $("optStamp").checked,
    contact: $("optContact").checked,
  };
  try {
    const { id } = await api("/api/develop", body);
    S.job = { id, stage: "developing" };
    $("progress").hidden = false;
    $("trayImg").removeAttribute("src");
    $("barFill").style.width = "0";
    $("progText").textContent = tr("warming");
    updatePanel();
    poll(id, "");
  } catch (err) {
    $("progress").hidden = false;
    $("progText").textContent = err.message;
  }
});

$("cancelBtn").addEventListener("click", () => S.job && api("/api/cancel", { id: S.job.id }));

async function poll(id, shown) {
  let j;
  try {
    j = await api("/api/job/" + id);
  } catch (err) {
    $("progText").textContent = err.message;
    return;
  }
  S.job = j;
  const pct = j.total ? Math.round((100 * j.done) / j.total) : 0;
  $("barFill").style.width = pct + "%";
  progressText(j);
  if (j.latest && j.latest !== shown) {
    const img = $("trayImg");
    img.classList.remove("coming");
    img.src = "/api/print?size=640&path=" + encodeURIComponent(j.latest);
    void img.offsetWidth;
    img.classList.add("coming");
    shown = j.latest;
  }
  if (j.stage === "done" || j.stage === "cancelled") {
    $("cancelBtn").hidden = true;
    showResults(j);
    updatePanel();
    readCard(S.card);
    return;
  }
  $("cancelBtn").hidden = false;
  setTimeout(() => poll(id, shown), 600);
}

function progressText(j) {
  if (j.total == null) return;
  $("progText").textContent =
    j.stage === "contact" ? tr("makingSheets")
    : j.stage === "done" ? tr("done", j.done - j.errors.length, j.total)
    : j.stage === "cancelled" ? tr("cancelled", j.done, j.total)
    : tr("progress", j.done, j.total);
}

// ---------------------------------------------------------------- the prints
function showResults(job) {
  const box = $("resultList");
  box.innerHTML = "";
  $("results").hidden = false;
  for (const r of job.rolls) {
    box.append(printBlock(r.title, `${r.film}${r.xpan ? ", X-Pan" : ""}`,
      r.folder, r.prints.map((p) => ({ path: p.path, label: `${p.no}` })), r.sheet, r.xpan));
  }
  if (job.errors.length) {
    const ul = el("ul", "errors");
    job.errors.forEach((e) => ul.append(el("li", null, e)));
    box.append(ul);
  }
  $("results").scrollIntoView({ behavior: matchMedia("(prefers-reduced-motion: reduce)").matches ? "auto" : "smooth" });
}

async function showFolder(roll, d) {
  try {
    const r = await api("/api/folder?folder=" + encodeURIComponent(d.folder));
    const sheet = r.files.find((p) => /(contactafdruk|contact-sheet|planche-contact|kontaktabzug)\.jpg$/i.test(p));
    const prints = r.files.filter((p) => p !== sheet).map((p) => ({ path: p, label: p.split(/[\\/]/).pop().replace(/\.jpg$/i, "") }));
    const box = $("resultList");
    box.innerHTML = "";
    $("results").hidden = false;
    box.append(printBlock(roll.label, shortName(d.name), d.folder, prints, sheet, /XPAN/.test(d.name)));
    $("results").scrollIntoView();
  } catch (err) {
    alert(err.message);
  }
}

function printBlock(title, sub, folder, prints, sheet, xpan) {
  const sec = el("div", "result-roll");
  const head = el("div", "result-head");
  const h = el("h3", null, title + " ");
  h.append(el("span", "film", sub));
  head.append(h);
  const open = el("button", "btn ghost", tr("openFolder"));
  open.type = "button";
  open.addEventListener("click", () => api("/api/open", { folder }));
  head.append(open);
  sec.append(head);
  const grid = el("div", "prints" + (xpan ? " xpan" : ""));
  const all = [...prints];
  if (sheet) all.push({ path: sheet, label: tr("contactSheet"), sheet: true });
  all.forEach((p, i) => {
    const b = el("button", "print" + (p.sheet ? " sheet" : ""));
    b.type = "button";
    const img = new Image();
    img.loading = "lazy";
    img.alt = p.label;
    img.src = `/api/print?size=${p.sheet ? 1400 : 700}&path=` + encodeURIComponent(p.path);
    b.append(img, el("span", null, p.label));
    b.addEventListener("click", () => openLightbox(all, i));
    grid.append(b);
  });
  sec.append(grid);
  return sec;
}

// ---------------------------------------------------------------- the lightbox
function openLightbox(list, i) {
  S.lb = { list, i };
  showLb();
  $("lightbox").showModal();
}
function showLb() {
  const { list, i } = S.lb;
  $("lbImg").src = "/api/print?full=1&path=" + encodeURIComponent(list[i].path);
  $("lbCap").textContent = `${list[i].label}  (${tr("nOfM", i + 1, list.length)})`;
}
const lbStep = (d) => { S.lb.i = (S.lb.i + d + S.lb.list.length) % S.lb.list.length; showLb(); };
$("lbPrev").addEventListener("click", () => lbStep(-1));
$("lbNext").addEventListener("click", () => lbStep(1));
$("lbClose").addEventListener("click", () => $("lightbox").close());
$("lightbox").addEventListener("keydown", (e) => {
  if (e.key === "ArrowLeft") lbStep(-1);
  if (e.key === "ArrowRight") lbStep(1);
});

init().catch((err) => cardText(tr("startFail") + err.message));
