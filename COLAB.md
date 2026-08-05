# Google Colabでの検索索引生成

`notebooks/build_search_index_colab.ipynb` をGoogle Colabで開き、上から順に実行してください。

GitHubから直接開く場合のURL形式：

```text
https://colab.research.google.com/github/<GitHubユーザー名>/fun-lab-theme-finder/blob/main/notebooks/build_search_index_colab.ipynb
```

Notebookは次の処理を行います。

1. `fun-lab-theme-finder` のプロジェクト雛形を展開
2. MeCab＋mecab-ipadic-NEologdを導入
3. 学内から取得したPDFをColabへ一時的にアップロード
4. 文書情報、HOPEの元資料URL、見出し判定、チャンク条件を設定
5. 研究室文書と検索索引を生成
6. 抽出結果とキーワード検索結果を確認
7. Python・JavaScriptテストを実行
8. 元PDFを除外したGitHub登録用ZIPをダウンロード

元資料のリンク先は次の学内限定ページです。

```text
https://hope.fun.ac.jp/mod/page/view.php?id=125139
```

NotebookでアップロードしたPDFは、出力ZIPには含めません。

ただし、検索索引にはPDFから抽出した文章が含まれます。GitHub Pagesで公開する前に、その文章を学外公開してよいか確認してください。詳細はルートの `README.md` を参照してください。


## 修正版Notebook

`fun-lab-theme-finder-colab-v2.ipynb` を使用してください。
冒頭に `Notebook revision: control-char-fix-v2` と表示されます。


## v3の確認

Notebook冒頭に次が表示される版を使用してください。

```text
Notebook revision: glossary-and-safe-export-v3
```

v3では専門用語候補抽出、解説文生成、公開反映、PDFを除外した
GitHub用ZIP生成までを実行します。


## v4

次の版表示があるNotebookを使用してください。

```text
Notebook revision: source-url-metadata-fix-v4
```


## v5

```text
Notebook revision: index-based-glossary-fix-v5
```

専門用語候補は、検索索引内の
`searchTerms` から抽出します。
