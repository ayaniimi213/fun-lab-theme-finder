from __future__ import annotations

import argparse
import json
import re
from pathlib import Path
from typing import Any

import yaml


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate glossary explanations with a local instruction model.")
    parser.add_argument("--config", default="config/config.yaml")
    parser.add_argument("--model", default=None)
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--overwrite-generated", action="store_true")
    return parser.parse_args()


def extract_json(text: str) -> dict[str, Any]:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", text.strip(), flags=re.IGNORECASE | re.DOTALL)
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start < 0 or end < start:
        raise ValueError(f"JSON object was not found in model output: {text[:200]}")
    return json.loads(cleaned[start : end + 1])


def prompt_for(candidate: dict[str, Any], audience: str) -> str:
    contexts = "\n".join(
        f"- {item['teacher']}（{item['startPage']}ページ）: {item['text']}"
        for item in candidate.get("contexts", [])
    )
    return f"""あなたは大学の情報システム分野の用語集を作成しています。
対象読者は{audience}です。

用語: {candidate['term']}
表記候補: {', '.join(candidate.get('aliases', [])) or 'なし'}
卒業研究テーマ一覧での用例:
{contexts}

以下の規則に従ってください。
- 説明は日本語で1～2文、70～160文字程度にする。
- 高校生向けに単純化しすぎず、情報系学部3年生が研究室を選ぶ際に理解できる水準にする。
- 1文目で一般的な意味を説明する。
- 2文目を置く場合は、提示された用例から読み取れる研究上の使われ方を説明する。
- 同じ用語を言い換えずに繰り返すだけの循環定義を避ける。
- 略語は正式名称が確実な場合だけaliasesに追加する。
- 用例から確認できない研究固有の主張は作らない。
- 説明に自信がない場合はneedsReviewをtrueにする。
- JSON以外は出力しない。

出力形式:
{{
  "term": "代表表記",
  "aliases": ["別名"],
  "description": "説明文",
  "confidence": 0.0,
  "needsReview": true
}}
"""


def main() -> None:
    args = parse_args()
    root = Path(__file__).resolve().parents[1]
    config_path = (root / args.config).resolve()
    config: dict[str, Any] = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    glossary_cfg = config["glossary"]
    generation_cfg = glossary_cfg["generation"]
    model_name = args.model or generation_cfg["model_name"]
    limit = args.limit or int(generation_cfg.get("max_terms", 80))

    try:
        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer
    except ImportError as exc:
        raise RuntimeError("Install requirements-glossary.txt before running this script") from exc

    candidates = json.loads((root / glossary_cfg["candidate_output"]).read_text(encoding="utf-8"))
    glossary_path = root / config["site"]["glossary_source"]
    glossary = json.loads(glossary_path.read_text(encoding="utf-8")) if glossary_path.exists() else []
    existing_by_key = {entry["term"].strip().lower(): entry for entry in glossary}

    tokenizer = AutoTokenizer.from_pretrained(model_name, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(
        model_name,
        torch_dtype="auto",
        device_map="auto",
        trust_remote_code=True,
    )
    model.eval()

    generated_count = 0
    for candidate in candidates:
        key = candidate["term"].strip().lower()
        existing = existing_by_key.get(key)
        if existing and not (args.overwrite_generated and existing.get("status") == "generated"):
            continue
        messages = [
            {"role": "system", "content": "与えられた根拠と一般的な用語知識を区別し、簡潔で正確な日本語を出力してください。"},
            {"role": "user", "content": prompt_for(candidate, generation_cfg["audience"])},
        ]
        template_kwargs = {"tokenize": False, "add_generation_prompt": True}
        try:
            prompt = tokenizer.apply_chat_template(messages, enable_thinking=False, **template_kwargs)
        except TypeError:
            prompt = tokenizer.apply_chat_template(messages, **template_kwargs)
        inputs = tokenizer(prompt, return_tensors="pt").to(model.device)
        with torch.inference_mode():
            output = model.generate(
                **inputs,
                max_new_tokens=int(generation_cfg.get("max_new_tokens", 256)),
                do_sample=False,
                pad_token_id=tokenizer.eos_token_id,
            )
        generated = tokenizer.decode(output[0][inputs["input_ids"].shape[1] :], skip_special_tokens=True)
        try:
            payload = extract_json(generated)
        except Exception as exc:
            payload = {
                "term": candidate["term"],
                "aliases": candidate.get("aliases", []),
                "description": "",
                "confidence": 0.0,
                "needsReview": True,
                "generationError": str(exc),
                "rawOutput": generated[:1000],
            }
        entry = {
            "term": payload.get("term") or candidate["term"],
            "aliases": list(dict.fromkeys([*candidate.get("aliases", []), *payload.get("aliases", [])])),
            "description": payload.get("description", "").strip(),
            "status": "generated",
            "confidence": float(payload.get("confidence", 0.0)),
            "needsReview": bool(payload.get("needsReview", True)),
            "sourceContexts": candidate.get("contexts", []),
            "candidateScore": candidate.get("score"),
            "generatorModel": model_name,
        }
        if "generationError" in payload:
            entry["generationError"] = payload["generationError"]
            entry["rawOutput"] = payload.get("rawOutput", "")
        if existing:
            glossary[glossary.index(existing)] = entry
        else:
            glossary.append(entry)
        existing_by_key[key] = entry
        generated_count += 1
        glossary_path.write_text(json.dumps(glossary, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"[{generated_count}/{limit}] {entry['term']}: {entry['description'][:60]}")
        if generated_count >= limit:
            break

    print(f"Generated {generated_count} glossary drafts: {glossary_path}")


if __name__ == "__main__":
    main()
