export function normalize(text, aliases = {}) {
  let value = text.normalize("NFKC")
    .toLowerCase()
    .replace(/[‐‑‒–—―−－﹘﹣]/g, "-")
    .replace(/\s+/g, " ")
    .trim();
  const entries = Object.entries(aliases).sort((a, b) => b[0].length - a[0].length);
  for (const [source, target] of entries) value = value.replaceAll(source, target);
  return value;
}

export function compact(text, aliases = {}) {
  return normalize(text, aliases).replace(/\s+/g, "");
}

export function explicitQueryTerms(query, aliases = {}) {
  const normalized = normalize(query, aliases);
  const split = normalized
    .split(/[\s,、，;；|｜]+/)
    .map(value => value.trim())
    .filter(Boolean);
  return [...new Set(split)];
}

export function lexiconQueryTerms(query, lexicon, aliases = {}) {
  const normalized = normalize(query, aliases);
  const found = [];
  for (const item of lexicon) {
    if (normalized.includes(item.surface)) found.push(item.base);
  }
  return [...new Set(found)];
}

export function buildQuery(query, lexicon, aliases = {}) {
  const explicit = explicitQueryTerms(query, aliases);
  const morphological = lexiconQueryTerms(query, lexicon, aliases);
  return {
    explicit,
    morphological,
    all: [...new Set([...explicit, ...morphological])]
  };
}

export function matchChunk(chunk, query, aliases = {}) {
  const partialMatches = query.explicit.filter(term =>
    chunk.compactText.includes(compact(term, aliases))
  );
  const chunkTerms = new Set(chunk.searchTerms);
  const morphemeMatches = query.morphological.filter(term => chunkTerms.has(term));
  return {
    matched: partialMatches.length > 0 || morphemeMatches.length > 0,
    terms: [...new Set([...partialMatches, ...morphemeMatches])],
    methods: [
      partialMatches.length ? "部分一致" : null,
      morphemeMatches.length ? "形態素一致" : null
    ].filter(Boolean)
  };
}

export function runKeywordSearch(chunks, queryText, lexicon, aliases = {}, teacher = "") {
  const query = buildQuery(queryText, lexicon, aliases);
  const results = [];
  for (const chunk of chunks) {
    if (teacher && chunk.teacher !== teacher) continue;
    const match = matchChunk(chunk, query, aliases);
    if (match.matched) results.push({chunk, match});
  }
  return {query, results};
}
