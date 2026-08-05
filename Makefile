.PHONY: build glossary-candidates glossary-generate preview embeddings test

build:
	python scripts/build_search_data.py --mecab-dic "$${NEOLOGD_PATH}"

glossary-candidates:
	python scripts/extract_glossary_candidates.py --mecab-dic "$${NEOLOGD_PATH}"

glossary-generate:
	python scripts/generate_glossary.py

preview:
	python -m http.server 8000 --directory docs

embeddings:
	python scripts/build_embeddings.py

test:
	python -m unittest discover -s tests -v
