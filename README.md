# fun-lab-theme-finder

公立はこだて未来大学 情報システムコースの「研究室・卒業研究テーマ一覧」を、キーワードで検索する静的Webアプリケーションです。

公開部分はHTML、CSS、JavaScriptのみで構成し、GitHub Pagesへ配置できます。PDFからのテキスト抽出、研究室文書の分割、チャンク生成、MeCab＋mecab-ipadic-NEologdによる形態素解析は、Google Colabまたはローカル環境で事前に実行します。

元の卒業研究テーマ一覧は学内限定のため、元PDFをリポジトリやGitHub Pagesには含めません。画面上の「元資料」リンクは、次のHOPEページへ誘導します。

```text
https://hope.fun.ac.jp/mod/page/view.php?id=125139
```

## 公開範囲に関する重要な注意

GitHub Pagesには、利用者認証を行う仕組みがありません。また、`docs/data/search-index.json` には、PDFから抽出した検索対象文が含まれます。

したがって、**元資料の文章自体も学内限定である場合、公開GitHub Pagesへ検索索引を配置すると、その文章を学外から閲覧できる状態になります**。元PDFへのリンクをHOPEへ変更するだけでは、検索索引の公開範囲は制限できません。

運用前に、次のいずれかを確認してください。

- 抽出した文章を一般公開してよいことを確認する
- GitHub Pagesではなく、学内認証を利用できるWebサーバーへ配置する
- 学外公開してよい要約・キーワードだけで検索索引を作る

## 主な機能

- PDFの行途中の不要な改行、ページ番号、連続空白を整理
- ページをまたぐ文章を連結し、箇条書き記号を保持
- ページ先頭の教員見出しを研究室境界として文書化
- 研究室境界を越えない範囲でチャンク分割
- MeCab＋mecab-ipadic-NEologdで名詞・動詞・形容詞を原形化
- 部分一致と形態素単位一致を併用
- 複数キーワードはOR検索
- 検索結果は元資料の掲載順で表示
- オーバーラップ等による重複結果を許容
- 専門用語候補を自動抽出し、ローカルLLMで大学3年生向けの解説文を生成
- 承認済みの専門用語をマウスオーバーまたはタップで解説
- 元資料の確認は学内限定HOPEページへ誘導
- 将来の意味検索用に `tohoku-nlp/bert-base-japanese-v3` を設定済み

## リポジトリ構成

```text
fun-lab-theme-finder/
├─ .github/workflows/pages.yml       生成済みの静的サイトをGitHub Pagesへ配置
├─ config/
│  ├─ config.yaml                    前処理、チャンク、検索条件、元資料URL
│  ├─ aliases.json                   表記揺れの正規化辞書
│  ├─ glossary.json                  自動生成・確認済みの専門用語辞書
│  ├─ known_terms.txt                3年生が既修とみなす語
│  └─ stopwords.txt                  検索から除外する一般語
├─ data/source/                      Colab・ローカル処理時だけPDFを配置
├─ docs/                             配置する静的サイト
│  ├─ assets/                        CSS・JavaScript
│  └─ data/                          検索索引、形態素辞書、メタデータ
├─ notebooks/
│  └─ build_search_index_colab.ipynb Google Colab用の事前処理Notebook
├─ scripts/                          PDF抽出、索引生成、用語候補抽出・解説生成
├─ requirements-glossary.txt         ローカルLLMによる解説生成用
├─ tests/                            Python・JavaScriptのテスト
├─ COLAB.md                          Colab実行の簡易案内
└─ README.md
```

`data/source/*.pdf` と `docs/data/*.pdf` は `.gitignore` の対象です。元PDFをGitHubへcommitしないでください。

## 推奨する利用手順

### 1. GitHubリポジトリを作成する

リポジトリ名は次のとおりです。

```text
fun-lab-theme-finder
```

ZIPを展開し、フォルダ内のファイルをリポジトリのルートへ登録します。

```bash
git init
git add .
git commit -m "Initial version of fun-lab-theme-finder"
git branch -M main
git remote add origin https://github.com/<GitHubユーザー名>/fun-lab-theme-finder.git
git push -u origin main
```

### 2. Google Colabで検索索引を生成する

`notebooks/build_search_index_colab.ipynb` をGoogle Colabで開き、上から順に実行します。

GitHub上のNotebookを直接Colabで開くURLは次の形式です。

```text
https://colab.research.google.com/github/<GitHubユーザー名>/fun-lab-theme-finder/blob/main/notebooks/build_search_index_colab.ipynb
```

Notebookでは次の処理を行います。

1. プロジェクト雛形をColabへ展開
2. MeCabとmecab-ipadic-NEologdを導入
3. 学内から取得した研究室・卒業研究テーマ一覧PDFを一時的にアップロード
4. `config/config.yaml` を更新
5. 研究室文書を抽出してチャンクを生成
6. MeCab＋NEologdで検索語を生成
7. 専門用語候補を自動抽出
8. ローカルLLMで大学3年生向けの解説文を生成
9. 生成文を確認し、公開対象を承認
10. 承認済み用語を含むGitHub Pages用検索索引を `docs/data/` に出力
11. 研究室数、チャンク数、抽出本文を確認
12. Notebook上で検索を試行
13. テストを実行
14. 元PDFを除外したGitHub登録用ZIPをダウンロード

NotebookでアップロードしたPDFはColabの一時環境でのみ使用し、出力ZIPには含めません。

### 3. 生成物を確認する

GitHubへpushする前に、少なくとも次を確認します。

- `docs/data/meta.json` の `sourceUrl` がHOPEページになっている
- `data/source/` と `docs/data/` にPDFが残っていない
- 検索結果の文章を学外公開してよいか確認済みである
- `config/glossary.json` で公開対象が `approved` になっている
- 自動生成された専門用語の説明文が大学3年生向けとして適切である

### 4. GitHub Pagesを有効にする

GitHubリポジトリで次の設定を行います。

1. **Settings** を開く
2. 左側の **Pages** を開く
3. **Build and deployment** の **Source** を **GitHub Actions** に設定
4. `main` ブランチへpush

`.github/workflows/pages.yml` は、Colabまたはローカル環境で生成済みの `docs/` をGitHub Pagesへ配置します。GitHub Actions上では元PDFの解析を行いません。

公開URLは通常、次の形式です。

```text
https://<GitHubユーザー名>.github.io/fun-lab-theme-finder/
```

## 設定方法

主な設定は `config/config.yaml` にまとめています。

### 文書と元資料リンク

```yaml
document:
  source_pdf: data/source/research-themes-2026.pdf
  source_url: https://hope.fun.ac.jp/mod/page/view.php?id=125139
  title: 2026年度卒業研究テーマ一覧（情報システムコース）
  boundary:
    method: page_first_line
    min_heading_font_size: 12.0
    max_heading_y: 180
    exclude_first_pages: 1
```

| 設定 | 内容 |
|---|---|
| `source_pdf` | Colab・ローカル環境で事前処理するPDFの一時配置先 |
| `source_url` | Web画面から元資料を確認するときのリンク先 |
| `title` | Web画面とメタデータに表示する文書名 |
| `method` | ページ先頭の教員見出しで研究室境界を判定 |
| `min_heading_font_size` | 教員見出しとみなす最小フォントサイズ |
| `max_heading_y` | ページ上端から見出し候補を探す範囲 |
| `exclude_first_pages` | 表紙など、見出し判定から除外する先頭ページ数 |

`source_url` は学内限定ページです。アクセス時にはHOPEへのログインが必要です。

### PDF前処理

```yaml
preprocessing:
  remove_page_numbers: true
  remove_line_breaks_inside_paragraphs: true
  join_across_pages: true
  normalize_spaces: true
  preserve_bullets: true
```

原文表示用テキストは可能な限り保持し、検索用テキストには別途正規化を適用します。

### 表記の正規化

```yaml
normalization:
  unicode_form: NFKC
  lowercase_alphabet: true
  normalize_hyphens: true
  collapse_spaces: true
  compact_for_substring: true
  aliases_file: config/aliases.json
```

`config/aliases.json` には、`Wi-Fi` と `wifi` など、検索時に同一視したい表記を追加できます。

### チャンク条件

```yaml
chunking:
  method: paragraph
  min_chars: 40
  max_chars: 600
  overlap_chars: 0
  sentences_per_chunk: 3
  sentence_overlap: 1
  prevent_crossing_laboratory_boundary: true
```

`method` は次の方式に変更できます。

| 値 | 分割方法 |
|---|---|
| `paragraph` | 段落を基本単位として分割 |
| `fixed_chars` | 固定文字数で分割 |
| `sentence_window` | 一定数の文をまとめて分割 |

### 形態素解析

```yaml
morphological_analysis:
  engine: mecab
  dictionary: neologd
  target_pos:
    - 名詞
    - 動詞
    - 形容詞
  use_base_form: true
  keep_surface_when_base_missing: true
  min_term_length: 2
  stopwords_file: config/stopwords.txt
```

- 動詞と形容詞は原形を使用します。
- 原形が取得できない語は表層形を使用します。
- 助詞、助動詞、記号などは検索語から除外します。
- 一般的すぎる語は `config/stopwords.txt` で管理します。
- 「システム」と「開発」はストップワードに含めません。

### 検索方式

```yaml
search:
  method: keyword
  operator: or
  use_substring_match: true
  use_morpheme_match: true
  result_order: document_order
  allow_overlapping_results: true
  page_size: 20
```

初期版では、部分一致と形態素単位一致を併用したOR検索です。検索結果はスコア順にせず、元資料の掲載順で表示します。

### 専門用語の自動抽出と解説文生成

専門用語は、検索索引の生成後に次の2段階で自動処理します。

1. **候補語抽出**：英字略語、カタカナ複合語、連続名詞、長い専門的な名詞を抽出し、出現頻度、登場研究室数、語形の特徴から候補を順位付けします。
2. **解説文生成**：候補語とPDF内の用例をローカルの指示追従型LLMへ渡し、研究室配属を予定している情報システムコース3年生向けの説明文を1～2文で生成します。

BERTは埋め込み生成用であり、解説文生成には使用しません。解説文生成の既定モデルは `Qwen/Qwen3-4B` です。元資料の文脈を外部APIへ送らず、Google Colab上でローカル実行する構成です。

設定は `config/config.yaml` の `glossary` で変更できます。

```yaml
glossary:
  candidate_output: work/glossary-candidates.json
  review_csv_output: work/glossary-candidates.csv
  known_terms_file: config/known_terms.txt
  max_candidates: 120
  publish_statuses:
    - approved
  generation:
    model_name: Qwen/Qwen3-4B
    audience: 情報システムコースで研究室配属を予定している大学3年生
    max_terms: 80
```

候補抽出：

```bash
python scripts/extract_glossary_candidates.py \
  --mecab-dic /usr/local/lib/mecab/dic/mecab-ipadic-neologd
```

解説文生成：

```bash
pip install -r requirements-glossary.txt
python scripts/generate_glossary.py --limit 80
```

生成結果は `config/glossary.json` に `status: generated` として追加されます。自動生成文をそのまま公開せず、内容を確認して `status` を `approved` に変更してください。公開用 `docs/data/glossary.json` には、`publish_statuses` に含まれる項目だけが出力されます。

```json
{
  "term": "セグメンテーション",
  "aliases": [],
  "description": "画像を画素単位で複数の領域に分け、それぞれが何を表すかを識別する処理です。医用画像では、臓器や病変の範囲を自動抽出するために用いられます。",
  "status": "approved",
  "confidence": 0.92,
  "needsReview": false
}
```

対象学生が既に知っているとみなす語は `config/known_terms.txt` に記載します。授業内容や年度に応じて調整してください。

### BERT設定

```yaml
embedding:
  enabled: false
  model_name: tohoku-nlp/bert-base-japanese-v3
  tokenizer_name: tohoku-nlp/bert-base-japanese-v3
  pooling: mean
  normalize_embeddings: true
  max_length: 512
```

初期版はキーワード検索のみを使用します。BERTベクトルを生成する場合は、Colab Notebook冒頭の `BUILD_BERT_EMBEDDINGS` を `True` にします。

## 年度更新時の作業

1. 新しいPDFをColabへアップロード
2. Notebook冒頭のタイトルと一時ファイル名を更新
3. 必要に応じて `source_url` を更新
4. 研究室境界とチャンクを確認
5. 専門用語候補を自動抽出し、解説文を生成
6. 自動生成された解説文を確認し、公開対象を `approved` に変更
7. `aliases.json`、`stopwords.txt`、`known_terms.txt` を必要に応じて更新
8. 元PDFを除外したZIPを出力
9. 公開範囲を確認してcommit・push

## ローカルでの索引生成

MeCabとmecab-ipadic-NEologdをインストールした環境で実行します。

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# data/source/へPDFを一時配置して実行
python scripts/build_search_data.py \
  --mecab-dic /usr/local/lib/mecab/dic/mecab-ipadic-neologd
```

処理後は元PDFをcommitしないでください。

## ローカル表示

```bash
make preview
```

その後、次を開きます。

```text
http://localhost:8000/
```

## テスト

```bash
python -m pytest -q
node --test tests/test_search_core.mjs
```

## ライセンス

プログラムのライセンスは `LICENSE` を確認してください。元PDFおよびPDFから抽出した文章の権利・公開範囲は、プログラムのライセンスとは別に扱われます。


## Colabで検索索引生成が終了コード1になる場合

2026年度PDFの42ページには、テキスト抽出時にNUL制御文字
(`\x00`)として取得される箇所があります。MeCabはNULを含む
文字列を解析できないため、修正版では次の二段階で制御文字を
通常の空白へ置換します。

1. PDFから各行を抽出した直後
2. MeCabへ文章を渡す直前

修正版Notebookでは冒頭に次が表示されます。

```text
Notebook revision: control-char-fix-v2
```

古いNotebookではなく、`fun-lab-theme-finder-colab-v2.ipynb`
を新しくColabへアップロードして実行してください。


## Colab v3：専門用語の自動生成とPDF除外

`notebooks/build_search_index_colab.ipynb` は、次の処理を一連で実行します。

1. PDFから検索索引を生成
2. MeCab＋NEologdで専門用語候補を自動抽出
3. `Qwen/Qwen3-4B` をColab上で実行し、大学3年生向けの解説文を自動生成
4. 生成された解説を公開用 `docs/data/glossary.json` へ反映
5. GitHub登録用ZIPを作成
6. ZIP内にPDFが1件もないことを検査してからダウンロード

Notebook冒頭の主な設定は次のとおりです。

```python
GENERATE_GLOSSARY = True
GLOSSARY_MODEL = "Qwen/Qwen3-4B"
GLOSSARY_MAX_CANDIDATES = 80
PUBLISH_GENERATED_GLOSSARY = True
```

`PUBLISH_GENERATED_GLOSSARY=True` の場合、自動生成された説明をそのまま
Webアプリに反映します。内容確認後のみ公開する運用では `False` にし、
`config/glossary.json` の確認済み項目を `approved` に変更してください。

元PDFはColabの一時作業フォルダにだけ置かれます。
`scripts/export_github_zip.py` は拡張子が `.pdf` のファイルをすべて除外し、
作成後のZIPを再検査します。


## v4：公開用メタデータの確認方法

公開用の `docs/data/meta.json` には、元PDFのパスを表す
`sourcePdf` は保存しません。元資料への案内には
`sourceUrl` を使用します。

Colab内の作業用PDFは、`config/config.yaml` の
`document.source_pdf` で指定した一時ファイルとして確認します。

v4 Notebookでは次を別々に検査します。

- Colab内に作業用PDFが存在する
- 公開用メタデータに `sourcePdf` が存在しない
- `sourceUrl` がHOPEの学内限定ページと一致する

Notebook冒頭の版表示は次です。

```text
Notebook revision: source-url-metadata-fix-v4
```


## v5：専門用語候補抽出の安定化

検索索引生成時に、各チャンクはすでに
MeCab＋NEologdで解析されています。
その結果は `search-index.json` の
`searchTerms` に保存されます。

v5では、専門用語候補抽出時にMeCabを
再初期化せず、この `searchTerms` を
再利用します。

```text
Notebook revision: index-based-glossary-fix-v5
```
