import { runKeywordSearch } from "./search-core.js";

const DATA_BASE = "data";
const state = {
  chunks: [], lexicon: [], glossary: [], metadata: null,
  results: [], shown: 0, pageSize: 20, queryTerms: []
};

const elements = {
  form: document.querySelector("#search-form"),
  input: document.querySelector("#search-input"),
  teacher: document.querySelector("#teacher-filter"),
  clear: document.querySelector("#clear-button"),
  status: document.querySelector("#status"),
  note: document.querySelector("#data-note"),
  results: document.querySelector("#results"),
  more: document.querySelector("#more-button"),
  source: document.querySelector("#source-link")
};

function search(queryText) {
  const aliases = state.metadata.normalizationAliases || {};
  const {query, results} = runKeywordSearch(
    state.chunks, queryText, state.lexicon, aliases, elements.teacher.value
  );
  state.queryTerms = query.all;
  state.results = results;
  // The index itself is in PDF order; no relevance ranking is applied.
  state.shown = 0;
  elements.results.replaceChildren();
  renderMore();
  const preview = query.morphological.slice(0, 8);
  const suffix = query.morphological.length > preview.length ? "…" : "";
  const morphologyNote = preview.length
    ? ` 形態素候補: ${preview.join("、")}${suffix}` : "";
  elements.status.textContent = `${state.results.length}件見つかりました。元資料の掲載順に表示します。${morphologyNote}`;
}

function pageLabel(chunk) {
  return chunk.startPage === chunk.endPage ? `${chunk.startPage}ページ` : `${chunk.startPage}–${chunk.endPage}ページ`;
}

function glossaryPatterns() {
  const patterns = [];
  for (const entry of state.glossary) {
    for (const name of [entry.term, ...(entry.aliases || [])]) {
      if (name) patterns.push({name, description: entry.description});
    }
  }
  return patterns.sort((a,b) => b.name.length-a.name.length);
}

function appendHighlightedText(parent, text, terms) {
  const candidates = [...new Set(terms)].filter(Boolean).sort((a,b) => b.length-a.length);
  if (!candidates.length) {
    parent.append(document.createTextNode(text));
    return;
  }
  const escaped = candidates.map(term => term.replace(/[.*+?^${}()|[\]\\]/g, "\\$&"));
  const pattern = new RegExp(`(${escaped.join("|")})`, "gi");
  let last = 0;
  for (const match of text.matchAll(pattern)) {
    if (match.index > last) parent.append(document.createTextNode(text.slice(last, match.index)));
    const mark = document.createElement("mark");
    mark.textContent = match[0];
    parent.append(mark);
    last = match.index + match[0].length;
  }
  if (last < text.length) parent.append(document.createTextNode(text.slice(last)));
}

function buildAnnotatedFragment(text, matchTerms) {
  const fragment = document.createDocumentFragment();
  const lower = text.toLocaleLowerCase("ja-JP");
  const occupied = new Uint8Array(text.length);
  const matches = [];

  for (const entry of glossaryPatterns()) {
    const needle = entry.name.toLocaleLowerCase("ja-JP");
    let from = 0;
    while (needle && from < lower.length) {
      const index = lower.indexOf(needle, from);
      if (index < 0) break;
      const end = index + needle.length;
      let overlaps = false;
      for (let i = index; i < end; i += 1) {
        if (occupied[i]) { overlaps = true; break; }
      }
      if (!overlaps) {
        for (let i = index; i < end; i += 1) occupied[i] = 1;
        matches.push({start: index, end, description: entry.description});
      }
      from = index + Math.max(1, needle.length);
    }
  }
  matches.sort((a,b) => a.start-b.start);

  let cursor = 0;
  for (const match of matches) {
    if (match.start > cursor) appendHighlightedText(fragment, text.slice(cursor, match.start), matchTerms);
    const span = document.createElement("span");
    span.className = "glossary-term";
    span.tabIndex = 0;
    span.dataset.description = match.description;
    span.textContent = text.slice(match.start, match.end);
    fragment.append(span);
    cursor = match.end;
  }
  if (cursor < text.length) appendHighlightedText(fragment, text.slice(cursor), matchTerms);
  return fragment;
}

function renderCard(item) {
  const {chunk, match} = item;
  const article = document.createElement("article");
  article.className = "result-card";
  const sourceUrl = state.metadata.sourceUrl;

  const header = document.createElement("header");
  header.className = "result-header";
  const heading = document.createElement("h2");
  heading.textContent = chunk.teacher;
  const pageLink = document.createElement("a");
  pageLink.className = "page-link";
  pageLink.href = sourceUrl;
  pageLink.target = "_blank";
  pageLink.rel = "noopener";
  pageLink.textContent = `元資料を学内ページで確認（${pageLabel(chunk)}）`;
  header.append(heading, pageLink);

  const body = document.createElement("p");
  body.className = "result-text";
  body.append(buildAnnotatedFragment(chunk.text, match.terms));

  const info = document.createElement("p");
  info.className = "match-info";
  info.textContent = `一致語: ${match.terms.join("、") || "-"} / ${match.methods.join("・")}`;

  article.append(header, body, info);
  return article;
}

function renderMore() {
  const end = Math.min(state.shown + state.pageSize, state.results.length);
  const fragment = document.createDocumentFragment();
  for (let index = state.shown; index < end; index += 1) fragment.append(renderCard(state.results[index]));
  elements.results.append(fragment);
  state.shown = end;
  elements.more.hidden = state.shown >= state.results.length;
}

function installTooltip() {
  let tooltip = null;
  const hide = () => { if (tooltip) tooltip.remove(); tooltip = null; };
  const show = target => {
    hide();
    tooltip = document.createElement("div");
    tooltip.className = "tooltip";
    tooltip.textContent = target.dataset.description;
    document.body.append(tooltip);
    const rect = target.getBoundingClientRect();
    const trect = tooltip.getBoundingClientRect();
    const left = Math.min(window.innerWidth - trect.width - 12, Math.max(12, rect.left));
    const top = rect.bottom + trect.height + 12 < window.innerHeight ? rect.bottom + 8 : rect.top - trect.height - 8;
    tooltip.style.left = `${left}px`;
    tooltip.style.top = `${Math.max(8, top)}px`;
  };
  document.addEventListener("mouseover", event => { if (event.target.matches(".glossary-term")) show(event.target); });
  document.addEventListener("mouseout", event => { if (event.target.matches(".glossary-term")) hide(); });
  document.addEventListener("focusin", event => { if (event.target.matches(".glossary-term")) show(event.target); });
  document.addEventListener("focusout", event => { if (event.target.matches(".glossary-term")) hide(); });
  document.addEventListener("click", event => {
    if (event.target.matches(".glossary-term")) { event.preventDefault(); show(event.target); }
    else hide();
  });
}

async function loadJson(name) {
  const response = await fetch(`${DATA_BASE}/${name}`);
  if (!response.ok) throw new Error(`${name}: ${response.status}`);
  return response.json();
}

async function initialize() {
  try {
    [state.chunks, state.lexicon, state.glossary, state.metadata] = await Promise.all([
      loadJson("search-index.json"), loadJson("lexicon.json"), loadJson("glossary.json"), loadJson("meta.json")
    ]);
    state.pageSize = state.metadata.search.page_size || 20;
    elements.source.href = state.metadata.sourceUrl;
    for (const teacher of state.metadata.teachers) {
      const option = document.createElement("option");
      option.value = teacher; option.textContent = teacher;
      elements.teacher.append(option);
    }
    elements.status.textContent = "キーワードを入力して検索してください。";
    const previewWarning = state.metadata.analyzer === "regex-fallback"
      ? "（画面確認用の簡易索引。公開時はGitHub ActionsでMeCab＋NEologd索引に更新されます）"
      : "";
    elements.note.textContent = `検索対象: ${state.metadata.laboratoryCount}研究室・${state.metadata.chunkCount}チャンク / 索引: ${state.metadata.analyzer}${previewWarning}`;
  } catch (error) {
    console.error(error);
    elements.status.textContent = "検索データを読み込めませんでした。HTTPサーバー経由で開いてください。";
  }
}

elements.form.addEventListener("submit", event => {
  event.preventDefault();
  const query = elements.input.value.trim();
  if (query) search(query);
});
elements.teacher.addEventListener("change", () => { if (elements.input.value.trim()) search(elements.input.value.trim()); });
elements.clear.addEventListener("click", () => {
  elements.input.value = ""; elements.teacher.value = "";
  state.results = []; state.shown = 0; elements.results.replaceChildren(); elements.more.hidden = true;
  elements.status.textContent = "キーワードを入力して検索してください。";
  elements.input.focus();
});
elements.more.addEventListener("click", renderMore);
installTooltip();
initialize();
