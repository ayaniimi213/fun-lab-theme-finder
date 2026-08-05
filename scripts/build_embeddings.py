from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch
from transformers import AutoModel, AutoTokenizer


def mean_pool(last_hidden_state: torch.Tensor, attention_mask: torch.Tensor) -> torch.Tensor:
    mask = attention_mask.unsqueeze(-1).expand(last_hidden_state.size()).float()
    summed = torch.sum(last_hidden_state * mask, dim=1)
    counts = torch.clamp(mask.sum(dim=1), min=1e-9)
    return summed / counts


def main() -> None:
    parser = argparse.ArgumentParser(description="Precompute optional BERT vectors for document chunks.")
    parser.add_argument("--index", default="docs/data/search-index.json")
    parser.add_argument("--output", default="docs/data/embeddings.npz")
    parser.add_argument("--model", default="tohoku-nlp/bert-base-japanese-v3")
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--max-length", type=int, default=512)
    args = parser.parse_args()

    root = Path(__file__).resolve().parents[1]
    chunks = json.loads((root / args.index).read_text(encoding="utf-8"))
    tokenizer = AutoTokenizer.from_pretrained(args.model)
    model = AutoModel.from_pretrained(args.model)
    model.eval()

    vectors: list[np.ndarray] = []
    texts = [chunk["text"] for chunk in chunks]
    with torch.inference_mode():
        for start in range(0, len(texts), args.batch_size):
            batch = tokenizer(
                texts[start : start + args.batch_size],
                padding=True,
                truncation=True,
                max_length=args.max_length,
                return_tensors="pt",
            )
            output = model(**batch)
            pooled = mean_pool(output.last_hidden_state, batch["attention_mask"])
            pooled = torch.nn.functional.normalize(pooled, p=2, dim=1)
            vectors.append(pooled.cpu().numpy().astype("float32"))

    matrix = np.concatenate(vectors, axis=0)
    output_path = root / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(output_path, ids=np.array([c["id"] for c in chunks]), vectors=matrix)
    print(f"Saved {matrix.shape} embeddings to {output_path}")


if __name__ == "__main__":
    main()
