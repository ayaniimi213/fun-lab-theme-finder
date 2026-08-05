import fs from "node:fs";
import assert from "node:assert/strict";
import { runKeywordSearch } from "../docs/assets/search-core.js";

const root = new URL("../", import.meta.url);
const chunks = JSON.parse(fs.readFileSync(new URL("docs/data/search-index.json", root), "utf8"));
const lexicon = JSON.parse(fs.readFileSync(new URL("docs/data/lexicon.json", root), "utf8"));
const meta = JSON.parse(fs.readFileSync(new URL("docs/data/meta.json", root), "utf8"));

const result = runKeywordSearch(chunks, "システム開発", lexicon, meta.normalizationAliases);
assert(result.results.length > 0);
assert.equal(result.results[0].chunk.teacher, "石尾隆");
for (let index = 1; index < result.results.length; index += 1) {
  assert(result.results[index - 1].chunk.documentOrder < result.results[index].chunk.documentOrder);
}
console.log(`search-core: ${result.results.length} results, order verified`);
