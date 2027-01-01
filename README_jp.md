# WordPress Block Converter

平文、Markdown、簡単なHTMLを、WordPressのGutenbergブロック用HTMLへ変換するPythonツールです。  

WordPressの記事下書きを作るときに、手作業でブロックコメントを書く負担を減らすことを目的にしています。  

このツールは、WordPressのビジュアルエディター上での自動整形を避け、  

安定したブロックHTMLを作成してコードエディターへ貼り付けるための補助ツールです。  

## できること

- 平文 `.txt` を段落ブロックへ変換
- マーカー付き平文 `.prewp_txt`, `.wp_txt`, `.wptxt` を見出し、本文、リスト、引用、コード、表、画像などへ変換
- Markdownの見出し、本文、リスト、引用、コード、表、区切り線、画像、ショートコードを変換
- HTMLの見出し、段落、リスト、引用、コード、表、画像、リンク、ショートコードを変換
- CSV/SSV/TSV/PSVなどの区切り値ファイルを表ブロックへ変換
- JSONの構造データから見出し、段落、リスト、表、FAQを変換
- YouTube、YouTube Shorts、TikTok、VimeoなどのURLを埋め込みブロックへ変換
- 画像・動画・音声・PDFなどの直接URLを、それぞれ適したブロックへ変換
- リンク、太字、斜体などの基本的な本文装飾を保持
- 平文の段落間に24pxの余白ブロックを挿入
- GUIでload_fileとsave_fileを選択
- コマンドラインからも実行可能
- `wp_html_lint` でWordPressブロックHTMLの閉じ忘れや属性不足を確認
- Python標準ライブラリのみで動作

## 対応しているload_file

| 種類 | 拡張子 |
|---|---|
| 平文 | `.txt` |
| マーカー付き平文 | `.prewp_txt`, `.wp_txt`, `.wptxt` |
| Markdown | `.md`, `.markdown` |
| 文書からMarkdownへ | `.rtf`, `.doc`, `.docx` |
| HTML | `.html`, `.htm` |
| 区切り値ファイル | `.csv`, `.ssv`, `.tsv`, `.psv`, `.pipesv` |
| JSON | `.json` |

`.rtf` / `.docx` は編集画面でMarkdownに取り出して開きます。元の文書は残し、保存時に `.md` の保存先を指定してください。その後、編集画面からWordPress HTMLへ変換できます。`.doc` には別途インストールしたLibreOfficeが必要です。見つからない場合は公式ダウンロード先を案内するダイアログが出ます。そこで公式サイトを開くか、閉じて先に `.docx` として保存し直すかを選べます。LibreOfficeはwp-convに同梱していません。PDF本文の読み込みは今回の対象外です。文書の画像や複雑なレイアウトはMarkdownへ引き継げないため、保存前に内容を確認してください。

## 平文をMarkdownで整えるルール

普通の `.txt` は、直接変換した場合、空行で段落を分けるシンプルな平文として扱います。見出し、リスト、引用、コードブロック、表、リンク、画像などを指定したい場合は、`text_editor`で開き、右クリックメニューから標準Markdown記法を付けます。編集後は元の`.txt`を残し、`.md`として保存するのが標準です。

`.txt`または`.md`を開いた場合、編集画面には「編集形式: Markdown」と表示されます。右クリックメニューでは、見出し、箇条書き、番号付きリスト、引用、太字、インラインコード、コードブロック、リンク、画像、表、区切り線を挿入できます。

右クリックメニューには「ページ内リンク」「リンク先付き見出し」「リンク先付き段落」もあります。挿入後、リンクの `#section` とリンク先の `{#section}` を同じIDに編集してください。

「WordPress HTMLへ変換して保存」を選ぶと、最初にMarkdownの保存先を確認します。Markdown保存が完了した場合だけ、続けて`.wp_html`の保存先を確認し、保存済みMarkdownを読み直して変換します。最初の保存画面をキャンセルした場合は、WordPress変換も中止します。

既存の独自マーカー付き原稿は、`.prewp_txt`、`.wp_txt`、`.wptxt`として引き続き変換できます。これらを開いた場合だけ「編集形式: PRE-WP（互換）」と表示し、従来の独自マーカーメニューとlintを使用します。新しい通常原稿ではMarkdownを使用してください。

## バージョン対応

| バージョン | 対応内容 | 状態 |
|---|---|---|
| Ver.1.0 | 平文、Markdown、HTMLの基本変換 | 対応済み |
| Ver.1.1 | 埋め込みURL、画像、動画、音声、ファイルURL、3段階変換モード | 対応済み |
| Ver.1.2 | CSV / SSV / TSV / PSVをtableブロックへ変換 | 対応済み |
| Ver.1.3 | JSONから見出し、段落、リスト、表、FAQを生成 | 対応済み |
| Ver.1.4 | Markdown独自レイアウト記法。画像横並び、画像＋文章、CTA、FAQ、カード型レイアウト | 着手中 |
| Ver.1.5 | wp_html_lint。ブロックコメント、見出しlevel、表、リンク、画像の簡易チェック | 対応済み |
| Ver.1.6 | WP-TXT記法。平文に少し印を足して見出し、リスト、引用、コード、表、画像を安定変換 | 対応済み |

## 対応しているWordPressブロック

| 内容 | WordPressブロック |
|---|---|
| 段落 | `core/paragraph` |
| 見出し | `core/heading` |
| リスト | `core/html`（`ul` / `ol`） |
| コード | `core/code` |
| 引用 | `core/quote` |
| 余白 | `core/spacer` |
| 区切り線 | `core/separator` |
| 表 | `core/html`（`figure` / `table`） |
| カスタムHTML | `core/html` |
| 画像 | `core/image` |
| 動画ファイル | `core/video` |
| 音声ファイル | `core/audio` |
| ダウンロードファイル | `core/file` |
| ショートコード | `core/shortcode` |
| 外部サービスURL | `core/embed` |

## 変換ルールの概要

### 平文

- 空行で段落を分けます。
- 段落内の改行は `<br><br>` に変換します。
- 段落と段落の間には24pxのspacerブロックを入れます。

### マーカー付き平文

`.txt` より少しだけ印を増やした、記事作成向けの記法です。新しく作る場合は `.prewp_txt` を使います。既存互換のため `.wp_txt` と `.wptxt` も使えます。

| 書き方 | 変換先 |
|---|---|
| `【見出し】` | h2見出し |
| `《小見出し》` | h3見出し |
| 空行 | 段落区切り |
| `・項目` | 箇条書き |
| `1. 項目` | 番号付きリスト |
| `> 引用文` | 引用 |
| `---` | 区切り線 |
| `[余白:50]` | 50pxの余白 |
| `[リンク:表示文字|URL]` | リンク |
| `[画像:URL|代替テキスト]` | 画像 |
| `[コード]` から `[/コード]` | コードブロック |
| `[強調コード]` から `[/強調コード]` | 強調コードブロック |
| `[表]` から `[/表]` | 表 |

例:

```text
【WordPressとは】

WordPressは、ホームページやブログを作るための仕組みです。

《できること》

・記事を書く
・画像を入れる
・表を作る

詳しくは [リンク:公式サイト|https://example.com/] をご覧ください。

[画像:https://example.com/image.jpg|説明画像]

[コード]
<p>これは段落です。</p>
[/コード]

[強調コード]
functions.php
[/強調コード]

[表]
項目|説明
h2|大きな区切り
[/表]
```

### Markdown

対応している主な書き方です。

- 見出し: `#` から `######`
- 段落
- 箇条書き: `-`, `*`, `+`
- 番号付きリスト: `1.` または `1)`
- コードブロック: 三連バッククォート
- インラインコード: `` `text` `` を `<code>text</code>` へ変換
- 引用: `> 引用文`
- 表: `| 列 | 列 |`
- 画像: `![代替テキスト](https://example.com/image.jpg)`
- リンク: `[表示名](https://example.com/)`
- ページ内リンク: `[案内へ](#section)` と、リンク先の `## 案内 {#section}` または `本文 {#section}` を組み合わせます。`#` はリンクの `href` 側だけに付け、リンク先のHTMLは `id="section"` になります。
- 太字・斜体: `**太字**`, `*斜体*`
- 区切り線: `---`, `***`, `___`
- 余白指定: `[spacer]` または `[spacer:60]`
- WordPressショートコード: `[shortcode ...]`
- 単独行のURL

バッククォート記法はMarkdown専用として扱います。変換対象は `.md` と `.markdown` だけです。シングルバッククォートの `` `text` `` はインラインの `<code>text</code>` へ、三連バッククォートで囲まれた範囲はWordPressの `wp:code` ブロックへ変換します。`.txt`、`.html`、`.htm`、その他の形式では、バッククォートを通常の文字としてそのまま保持します。

#### 目次と追加のMarkdown記法

目次を置きたい位置に `[wpconv-toc]` を単独行で書きます。その後の見出しからリンク一覧を作り、各見出しに重複しないリンク先IDを付けます。見出しをコピーして `[]()` に書き換える作業は不要です。原稿中の見出しは `#`、`##` などで始めてください。`\#` は見出しになりません。

```markdown
## 目次
[wpconv-toc]

# 1. 建築CAD検定では何をするの？
## 2-1. 級別の試験内容
## まとめ
```

語句そのものをリンク先にする場合は `前[対象語]{#point}後`、リンク側は `[ここへ](#point)` と書きます。この段落は語句の位置を守るためCustom HTMLになります。参照形式リンク `[案内][ref]`、タイトル付きリンク、URL内の丸括弧、字下げしたリスト、表の列配置、`~~~` のコード囲みも変換します。生HTMLを明示して残す場合は `:::html` と `:::` の間に書きます。`~~旧文~~` は取り消し線に変換します。

相対画像 `![写真](images/photo.png)` は画像ブロックになりますが、貼り付け先のWordPressにも画像があるか確認してください。

#### Markdown独自レイアウト記法

Ver.1.4では、`:::名前` から `:::` までを1つのレイアウト指定として扱います。

対応予定、または対応中の主な記法です。

- `:::image_text_left`: 画像左、文章右
- `:::image_text_right`: 画像右、文章左
- `:::image_row_3_gap`: 画像3枚、隙間あり
- `:::image_row_3_no_gap`: 画像3枚、隙間なし
- `:::float_image_left`: 画像左回り込み
- `:::float_image_right`: 画像右回り込み
- `:::cta`: CTA見出し、本文、ボタン
- `:::faq`: FAQ
- `:::cards`: カード型レイアウト

例:

```markdown
:::image_text_left
image: https://example.com/service.jpg
alt: サービス紹介画像
title: 私たちのサービス
text: ここに説明文を入れます。
width: 40
:::
```

回り込み画像の例:

```markdown
:::float_image_left
image: https://example.com/sample.jpg
alt: サンプル画像
width: 240
:::
```

### HTML

対応している主なHTMLです。

- `<p>`, `<h1>` から `<h6>`
- `<ul>`, `<ol>`, `<li>`
- `<blockquote>`
- `<pre>`, `<code>`
- `<table>`, `<tr>`, `<th>`, `<td>`
- `<img>`
- `<a>`
- `<strong>`, `<b>`, `<em>`, `<i>`

Markdown・JSON・区切り値・PRE-WPテキストから作る表は、本文幅内に収める `div` と `figure`、`table`、`thead`、`tbody`、`tr`、`th`、`td` を組み立て、`wp:html` で囲みます。表の幅、罫線、余白、背景色はインラインCSSで指定します。Markdownの列配置はセルごとの `text-align` に反映し、セル内の強調・リンク・空セルとHTMLエスケープを維持します。列数の足りないMarkdown行は空セルで補います。表だけの `.md` もMarkdownとして判定し、区切り行を配置指定として扱います。

新規生成表は内容の長さを基準に幅を決め、本文幅に達したら列内の文字を折り返します。表の横スクロールは使いません。見出しセルは太字・左右中央・上下中央、本文セルは左揃え・上下中央です。内側の余白は上下5px・左右10pxです。Markdownの明示的な列揃えは既定の左右位置より優先します。これらの装飾はHTML入力の既存表には自動適用しません。

Markdownの見出し・段落・リスト・表・コードフェンス・リンク・文字装飾の解析には `markdown-it-py 4.3.0` を使用します。`@@@` 枠、`:::` レイアウト、スペーサー、表の装飾、アンカー、Gutenbergブロック生成はwp-convが担当します。構文辞書はLinterとwp-conv独自記法で引き続き使用します。ソース版の実行前に `requirements.txt` を仮想環境へインストールしてください。`requestments_dev.txt` にも実行用依存を含めています。

HTML入力の表も装飾の有無にかかわらず `wp:html` にします。既存の `figure`、CSSクラス、style、キャプション、セル内のHTMLやリンクは保持し、元の `wp:table` コメントは外します。既存の `wp:html` は二重に囲みません。HTMLのリストとstyle付き囲み枠もカスタムHTMLで保持します。

表のHTML外形とセルの装飾は `dictionaries/replace_dict/replace_tables.json` に保存しています。可変の行・セルデータはPythonで安全に生成し、PyInstaller配布にもこのUTF-8辞書を同梱します。装飾の自動追加は新規生成表だけに適用し、HTML入力の表は元の属性とstyleを保持します。行データから生成する表には従来の `has-fixed-layout` を付けません。

### EXEビルドと辞書ファイル

PyInstallerビルドは、プロジェクトフォルダーで次を実行します。

```powershell
.\build.ps1
```

使用するPythonを明示する場合:

```powershell
.\build.ps1 -PythonPath D:\Dev\venvs\venv_wp_conv312\Scripts\python.exe
```

`build.ps1`は、PyInstallerが利用できるPythonを環境変数`WP_CONVERTER_PYTHON`、プロジェクト内`.venv`、既定の`venv_wp_conv312`、通常の`python`の順で探します。

配布版には次の実行時データを収録します。

- `_internal/dictionaries/replace_dict/replace_tables.json`
- `_internal/dictionaries/lint_reference.json`
- `_internal/correct_data.json`
- EXEと同じ場所の編集可能な`correct_data.json`

ビルド前にJSON構文、ビルド後にEXEと収録ファイルの存在、JSON構文、元ファイルとのSHA-256一致を確認します。EXE隣接の`correct_data.json`が既にある場合は、利用者の内容を再ビルド後も保持します。

配布するときは`wp-converter.exe`だけを取り出さず、`dist\wp-converter\`フォルダー全体を配布してください。

既存原稿から読み込む旧 `wp:table` については、WP HTML lintが `hasFixedLayout` と `has-fixed-layout` クラスの不一致や、行・セルの `style` を引き続き検査します。新規生成する `wp:html` の表は、この旧ブロック用の検査対象外です。

`.html`／`.htm`は、先頭に既存の`<!-- wp:... -->`コメントがあっても、常に変換元HTMLとして扱います。既存Gutenbergコメントを外し、段落・見出し・リスト・表などをWordPressブロックへ再変換します。完全HTML文書では`<body>`内部だけを記事本文として使用します。`.wp_html`など変換済みのWordPress HTMLでは、旧 `wp:list`・`wp:table` と装飾付き `wp:group` の囲み枠をカスタムHTMLへ移行します。その他のブロックは保持します。構造が壊れたブロックや動的な子ブロックを含む枠は推測で変更しません。対応するネイティブ変換要素がないHTMLも、生HTMLや空文字では返さず、1個の`wp:html`ブロックへ収めます。
- `<hr>`

`<b>` は `<strong>` に、`<i>` は `<em>` に寄せて出力します。

`.html` と `.htm` の中にあるバッククォートは、通常の文字としてそのまま保持します。特に `script`、`style`、`pre`、`code` 要素の中は、バッククォートを含めて加工しない方針です。

### 区切り値ファイル

CSV、TSV、SSV、PSVをWordPressのtableブロックへ変換します。

- `.csv`: カンマ区切り
- `.tsv`: タブ区切り
- `.ssv`: スペース区切り、またはセミコロン区切り
- `.psv`, `.pipesv`: パイプ区切り

区切り文字はファイル内容からも推定します。1行目は見出し行として扱います。

### JSON

JSONの構造データから、WordPressの基本ブロックを生成します。

- `title`, `heading`: 見出し
- `text`, `body`, `description`: 段落
- `sections`, `blocks`, `content`: セクション
- `items`, `list`: リスト
- `table`, `rows`: 表
- `faq`, `faqs`: FAQ

1つのJSONから、会社紹介ページ、サービス紹介ページ、FAQ、商品一覧のような下書きを作れます。

### URLの分別

単独行のURLは、種類によって変換先を分けます。

| URLの種類 | 変換先 |
|---|---|
| YouTube / YouTube Shorts / TikTok / Vimeo / Instagram / X / Twitter / Dailymotion / Twitch / TED / Spotify / SoundCloud | `core/embed` |
| `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.svg`, `.avif` | `core/image` |
| `.mp4`, `.webm`, `.mov`, `.m4v` | `core/video` |
| `.mp3`, `.wav`, `.ogg`, `.m4a` | `core/audio` |
| `.pdf`, `.zip`, Officeファイル | `core/file` |
| 本文中のその他URL | 通常のHTMLリンク |

## 必要環境

- Python 3.10 以降

外部パッケージのインストールは不要です。

## 使い方

安全モードのURL・最終出力検査を強化しました。Normalは信頼できる原稿の表現維持用です。Middle/officeとHigh-Security/hi-securityは安全化後の書式調整結果も検査します。WordPress側の権限やブラウザーによる違いと許可URLの範囲は [WC-05記録](security/WC-05.md) を参照してください。

### GUIで使う場合

```powershell
python .\main.py --gui
```

画面が開いたら、次の順番で選択します。

1. 変換したいファイルを選択します。CtrlキーやShiftキーで複数選択できます。
2. 保存先とファイル名を指定します。「全てのファイルをこのフォルダに保存する」をチェックすると、残りの選択ファイルは同じフォルダへ標準ファイル名で保存します。同名ファイルがある場合は `_2` などを付けて上書きを避けます。
3. 完了画面で「フォルダを開く」「次のファイルを変換する」「終了」を選びます。「次のファイルを変換する」は選択済みの次のファイルへ進み、最後のファイルなら新たにファイル選択画面を開きます。

チェックしなかった場合、次のファイルでも保存先を確認します。`.txt` と文書ファイルは従来どおり編集画面へ進み、編集画面を閉じると選択済みの次のファイルへ進みます。

引数なしで実行した場合も、自動的にGUIが開きます。

```powershell
python .\main.py
```

### コマンドラインで使う場合

```powershell
python .\main.py .\sample.md .\sample_wordpress.html
```

`load_file_path` と `save_file_path` を指定して変換します。

平文下書きを補助エディタで開く場合:

```powershell
python .\main.py .\sample.txt --edit-text
```

### 変換モード

`--mode` で出力ルールを切り替えられます。

| モード | 用途 |
|---|---|
| `normal` | 通常変換。HTML、Markdown、埋め込みなど既存の出力を優先します。 |
| `middle` | 事業所WordPress向け。記事本文で崩れにくいように、h1をh2へ丸め、見出しlevelを明記し、危険HTMLを除去します。 |
| `high-security` | 高制限向け。CSS、危険タグ、危険属性を避け、WordPress保存後に崩れにくい安全寄りの出力にします。 |

```powershell
python .\main.py .\sample.md .\sample_wordpress.html --mode middle
```

互換性のため、旧名の `office` は `middle` と同じ動き、`hi-security` は `high-security` と同じ動きとして使えます。

`middle`、`high-security`、`office`、`hi-security` では、前後が空白の `\\` を明示的な段落内改行として `<br><br>` に変換します。Windowsパスの `C:\Users\...` のように文字へくっついているバックスラッシュは、パスを壊さないように置換しません。

事業所WP向けの出力では、段落・見出しなどは対応するコアブロックを使い、表・リスト・囲み枠は `<!-- wp:html -->` で囲むHTMLタグとして生成します。安全変換モードでは表・リストのカスタムHTML境界を残し、危険なタグやstyle属性は従来どおり除去します。

### WP HTML / CSS lint

変換済みのWordPressブロックHTMLと、ダウンロード済みCSSファイルを確認できます。

PowerShellでプロジェクトフォルダへ移動してから実行するのがおすすめです。

```powershell
cd D:\PC\Python\wp_converter
python .\lint.py .\sample_wordpress.html
```

`.wp_html` ファイルを確認する場合:

```powershell
python .\lint.py .\your_article.wp_html
```

`.css` ファイルは拡張子で自動的にCSSファイルモードとして確認します。

```powershell
python .\lint.py .\style.css
```

モードを明示したい場合は `--input-type` を使えます。

```powershell
python .\lint.py .\style.txt --input-type css
python .\lint.py .\your_article.html --input-type wp-html
```

事業所WPや高セキュリティ環境を想定して確認する場合は、`--mode` を指定できます。省略時は `normal` として確認します。

```powershell
python .\lint.py .\your_article.wp_html --mode middle
python .\lint.py .\your_article.wp_html --mode high-security
python .\lint.py .\your_article.wp_html --mode normal
```

`normal` では通常表示向けの構文チェックを行い、`middle` / `office` / `high-security` / `hi-security` では、事業所WPで表示されない・崩れやすいブロックやclassも警告します。

`python -m` で実行する場合は、1つ上のフォルダから実行します。

```powershell
cd D:\PC\Python
python -m wp_converter.lint .\wp_converter\your_article.wp_html
```

`D:\PC\Python\wp_converter\dictionaries` など別フォルダにいる場合は、先に `D:\PC\Python\wp_converter` へ戻ってから実行してください。

WordPress HTMLでは主に次を確認します。

- `<!-- wp:paragraph -->` と `<!-- /wp:paragraph -->` の対応
- `<!-- wp:paragaph -->` のようなコアブロック名typo
- paragraph ブロック内の `<p>` と `</p>`
- heading ブロックコメントの `level` と `<h2>` から `<h5>` の一致
- table ブロック内の `<figure class="wp-block-table">` と `<table>`
- HTML単体とWordPressブロックHTML内の `<strnog>`、`<spna>` のようなHTMLタグtypo
- `<a>` タグの `href`
- `target="_blank"` 時の `rel="noopener"`
- `<img>` タグの `src` と `alt`
- 空の paragraph ブロック。`<p></p>` などは `paragraph ブロックが空です。` と表示します。
- paragraph ブロック内の `<p>` 内部にある空行。Gutenbergが通常の段落ブロックとして扱えず、カスタムHTMLへ退避する原因になります。
- `<p><strong>本文</p>` のようなHTMLタグの入れ子ミス
- `wp:paragraph` 内で `<strong>` が開いたままになるような、コアブロック内HTMLタグの閉じ忘れ
- `script`、`iframe`、`style`、`onclick`、`javascript:` などの危険なHTML
- 非normalモードでは、`core/embed`、`core/html`、`core/shortcode`、`core/video`、`core/audio`、`core/file`、`core/gallery`、`core/media-text`、`core/columns`、`core/buttons`、`core/spacer` など、表示が無効化・不安定化しやすいコアブロック
- 非normalモードでは、`hidden-post`、`samearea-otheroffice`、`blog-officelist`、`modal`、`swiper`、`visually-hidden`、`screen-reader`、`sr-only` など、解析済みCSSで非表示・表示不安定になりやすいclass
- 非normalモードでは、`display:none`、`visibility:hidden`、`opacity:0`、`pointer-events:none`、`user-select:none`、`overflow:hidden` など、表示や操作を制限するインラインstyle
- 非normalモードでは、`wp:html` として親子ごと保護した方がよい囲み記事用の `div`。対象は `border`、`padding`、`background-color`、`max-width`、`border-radius`、`display`、`grid-*`、`flex-*` などの装飾・レイアウトstyleです。

事業所WP向けの一時 warning:

- HTML入力に囲み記事用のstyle付き `div` がある場合、変換器は親 `div` と子要素をまとめて1つの Custom HTML ブロックとして保持します。PRE-WPとMarkdownの枠囲みも Custom HTML です。
- この場合、中の `p`、`ul`、`ol`、入れ子 `div` は個別のGutenbergブロックへ分解しません。
- 保護対象の囲み枠内に `wp:paragraph` や `wp:list` などのGutenbergブロックコメントが混ざっている場合は、コメントだけを取り除き、通常HTMLだけを `wp:html` 内に残します。
- 既に `wp:html` 済みの入力は、さらに `wp:html` で二重に包みません。
- 事業所WPで保存後に追加規制が見つかった場合は、保存後HTMLを実働回帰サンプルとして追加してください。

CSSファイルでは主に次を確認します。

- `display:none`、`visibility:hidden`、`content-visibility:hidden`、`opacity:0`、`width:0`、`height:0` など、表示を消す指定
- `pointer-events:none`、`user-select:none`、操作不可カーソル、スクロールバー非表示など、操作を制限する指定
- `overflow:hidden`、`clip`、`clip-path`、`position:fixed`、大きすぎる `z-index` など、WordPressやスマホ表示で崩れやすい指定
- `@import`、`url(https://...)` など、外部CSS・画像・フォントへの依存
- CSSの波括弧問題。`}` の閉じ忘れ、余分な `}`、`/* ... */` コメントの閉じ忘れがあると、後続のCSSがまとめて効かなくなることがあります。

問題がある場合は、行番号、重要度、問題内容、修正ヒントを表示します。
WordPress保存時に崩れやすい文法破損はエラー、制限環境での表示リスクは警告として扱います。

`text_editor` で `ツール > lintチェック` を実行すると、問題行がハイライトされます。ハイライト行にマウスを乗せると、警告内容と修正ヒントがホバー表示されます。`.txt` / `.md` / `.markdown`では、閉じていないコードフェンス、閉じ丸括弧のないリンク・画像、見出し直後の空白漏れ、対になっていないインラインコードを確認します。`.prewp_txt`系は従来の独自マーカーlint、`.css`はCSS lint、`.wp_html` / `.html`、または本文に `<!-- wp:` がある場合はWordPress HTML lintとして確認します。

実文章ベースのlint実働試験は、次のコマンドで実行できます。

```powershell
python -m pytest tests/test_wp_html_lint_real_world_tester.py
```

## 変換例

入力Markdown:

```markdown
# 動画テスト

これは本文です。

https://www.youtube.com/watch?v=dQw4w9WgXcQ
```

出力HTML:

```html
<!-- wp:heading {"level":1} -->
<h1>動画テスト</h1>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>これは本文です。</p>
<!-- /wp:paragraph -->

<!-- wp:embed {"url":"https://www.youtube.com/watch?v=dQw4w9WgXcQ","type":"video","providerNameSlug":"youtube","responsive":true,"className":"wp-embed-aspect-16-9 wp-has-aspect-ratio"} -->
<figure class="wp-block-embed is-type-video is-provider-youtube wp-block-embed-youtube wp-embed-aspect-16-9 wp-has-aspect-ratio">
<div class="wp-block-embed__wrapper">
https://www.youtube.com/watch?v=dQw4w9WgXcQ
</div>
</figure>
<!-- /wp:embed -->
```

## フォルダ構成

保存は一時ファイルからの置換方式になりました。変換元と同一先、リンク先への変換保存を拒否し、不正なJSON辞書や上限超過はエラーで知らせます。上限と未検証事項は [WC-06記録](security/WC-06.md) を参照してください。

```text
wp_converter/
├─ main.py
├─ storage.py
├─ file_checker.py
├─ gui_maker.py
├─ lint.py
├─ converters/
│  ├─ document_converter.py
│  ├─ hi_security_filter.py
│  ├─ html_converter.py
│  ├─ json_converter.py
│  ├─ markdown_layout_converter.py
│  ├─ markdown_converter.py
│  ├─ separated_values_converter.py
│  ├─ text_converter.py
│  ├─ wp_txt_converter.py
├─ blocks/
│  ├─ code.py
│  ├─ embed.py
│  ├─ heading.py
│  ├─ html_block.py
│  ├─ image.py
│  ├─ inline.py
│  ├─ list_block.py
│  ├─ layout.py
│  ├─ media.py
│  ├─ paragraph.py
│  ├─ quote.py
│  ├─ separator.py
│  ├─ shortcode.py
│  ├─ spacer.py
│  └─ table.py
└─ dictionaries/
   ├─ hi_security_dict.py
   ├─ html_dict.py
   ├─ layout_dict.py
   ├─ json_dict.py
   ├─ markdown_dict.py
   ├─ separated_values_dict.py
   ├─ standard_dict/
   ├─ replace_dict/
   ├─ file_guide.md
   ├─ table_templates.py
   ├─ text_dict.py
   └─ wp_txt_dict.py
```

## 各フォルダの役割

| 場所 | 役割 |
|---|---|
| `main.py` | 引数処理、変換全体の流れ |
| `storage.py` | load_fileの読み込み、save_fileの保存 |
| `file_checker.py` | 対応拡張子の確認、converter選択 |
| `gui_maker.py` | GUI表示、ファイル選択画面 |
| `lint.py` | WordPressブロックHTMLとCSSの簡易チェック |
| `converters/` | 入力形式ごとの変換処理 |
| `blocks/` | WordPressブロックHTMLを作る部品 |
| `dictionaries/` | 変換ルール、正規表現、対応拡張子 |

## 開発方針

最初から大きな変換エンジンにせず、初心者でも追いやすいように小さな関数で分けています。

現在の目標は、完璧なMarkdownパーサーやHTMLパーサーを作ることではなく、WordPressへ貼り付けやすい安定したHTMLを作ることです。

## 注意点

複雑なHTML、WordPressテーマ独自の装飾、プラグイン専用ブロックには完全対応していません。

変換後は、WordPressの編集画面やプレビュー画面で表示確認することをおすすめします。

## ライセンス

まだライセンスは設定していません。

## `@@@` 役割マーカー（Markdown原稿）

枠内の字下げ用 `span` は `display:inline-block` で出力します。
wp-convが生成する `@@@` 装飾枠、PRE-WPの囲い込み・注意・補足枠本体も `display:inline-block` で出力します。

Regex-Padで編集した `.md` / `.markdown` に、マーカーを**単独行**で記入します。wp-convでWordPress HTMLへ変換するときに自動展開します。

有効な `@@@` マーカーの前後に空行は不要です。本文や見出しと隣接していても、変換前に単独ブロックとして区切ります。

| マーカー | 変換結果 |
| --- | --- |
| `@@@` | 25pxのスペーサー |
| `@@@IMPORTANT` | 黄色の重要事項枠 |
| `@@@INFO` | 青色の補足枠 |
| `@@@ADVICE` | 青緑色の助言枠 |
| `@@@CAUTION` | オレンジ色の注意枠 |
| `@@@WARNING` | 赤色の最重要事項枠 |
| `@@@BOX` | 緑色の通常枠 |

`@@@TOC` は使用を停止しました。目次はRegex-Padの目次作成機能で生成してください。既存の `[wpconv-toc]` は引き続き利用できます。

囲み枠と表は、開始行に `style="..."` を付けると、その表または枠だけを装飾できます。省略した項目は既定値を使います。表の次の本文は空行なしでも表から分離します。

```markdown
@@@INFO(style="background-color:#E8F4FC;padding:18px")
補足の文章
@@@END

@@@TABLE(style="out-border:2px solid #8097A5;in-border:1px solid #CCD8DF;header-background-color:#E8F4FC;tbody-stripe:#F8FFE6;column-2-font-weight:bold")
| 項目 | 内容 |
| --- | --- |
| A | 説明 |
ここから本文
```

`@@@TABLE` は直後の表一つに適用します。表専用項目は `out-border`、`in-border`、`header-border`、`header-font-weight`、`header-background-color`、`tbody-stripe`、`cell-padding`、`column-N-background-color`、`column-N-font-weight` です。`N` は1から始まる列番号です。指定可能な項目・値は `dictionaries/standard_dict/standard_markers.json` と `marker_style_spec.py` で検査します。Regex-Padにも同じ2ファイルを同梱しているため、構文を増やす際は両リポジトリを同期します。`@@@END` に `style` は不要です。空の `style=""` は許容しますが、装飾は開始マーカー側に書きます。

Regex-Padの挿入メニューから `@@@INFO` などを入れると、変更可能な囲み枠の項目が `style="..."` に全て表示されます。使わない項目を消すと、この枠の既定値を使います。`border-style` は `solid`（実線）、`dashed`（破線）、`dotted`（点線）、`double`（二重線）から選べます。

装飾枠は `@@@種類` の次の行から本文を書き、最後に `@@@END` を単独行で置きます。本文は複数段落、太字、リンク、インラインコードに対応します。枠内でバッククォートまたはチルダのコードフェンスも使えます。コードは `<pre><code>` として出力し、字下げ、タブ、空行と言語名を保持します。フェンスのない本文では、行頭に半角スペースやタブがある行を字下げ幅ごとにまとめ、`span` の `padding-left` で表示します。行頭に `&#x20;` または `&#32;` を書いた場合も、半角スペース1個として数えます。枠内の文章には `<p>` や `wp:paragraph` を付けず、通常の改行を `<br>`、空行を追加の `<br>` として表示します。枠外に残った通常本文だけを段落ブロックに変換します。コードの空白を厳密に残したい場合はフェンスで囲んでください。

```markdown
@@@WARNING
2027年度から受験環境が変わります。**公式情報**をご確認ください。
@@@END

@@@
@@@INFO
詳しくは[公式サイト](https://example.com)をご確認ください。
@@@END
```

開始・終了マーカーの不足、入れ子、未知のマーカーは変換前にエラーになります。コードブロックと `:::html` 内のマーカーは置換しません。生成する装飾枠は `wp:html` です。既存のRegex-Padの `@@@` 置換マクロを同じ原稿に重ねて実行しないでください。実際のWordPressテーマ上での色と余白は確認してください。

枠内のコードフェンスの閉じ忘れや不正な言語名も行番号付きで検出します。コードフェンス内の `@@@END` は枠の終了とは解釈しません。言語名は英字で始め、英数字・`_`・`+`・`.`・`#`・`-` を使用できます。言語名の保存はシンタックスハイライトの提供を意味しません。

## Markdownコードフェンスの灰色枠

図形描画の外部ライブラリーは既定で無効です。Mermaid・地図・STLはソース表示を保持します。信頼できる原稿で外部描画を使う場合は、`dictionaries/replace_dict/replace_blocks.json` の `visual_security.allow_external_scripts` を `true` にしてください。上限・未検証事項は [WC-04記録](security/WC-04.md) を参照してください。

言語名が `mermaid` のコードフェンスは、通常モードで図の描画用HTMLへ変換します。記事に含まれる図は、ブラウザーが jsDelivr から Mermaid を読み込んで描画します。WordPressでスクリプトが除去される場合や、安全モードで変換した場合は、図の定義がテキストで表示されます。

通常モードでは、次の言語名も図として表示できます。図の描画に失敗した場合は元のコードが表示されます。

| 言語名 | 表示内容 |
| --- | --- |
| `svg` | `xmlns="http://www.w3.org/2000/svg"` を持つSVGを画像として表示 |
| `geojson` / `topojson` | 点・線・領域の形状を表示。背景地図なし。描画には jsDelivr のライブラリーを使用 |
| `stl` | ASCII STLのモデルを表示。ドラッグで回転でき、描画に esm.sh のThree.jsとWebGLを使用 |

Markdownの三連バッククォートなどで囲んだコードフェンスは、灰色の `<div>` 枠と `<pre><code>` を含む単一のカスタムHTMLブロックに変換します。背景は `#f2f2f2`、枠線は灰色の1px、角丸は8px、余白は16px、文字は18pxの太字等幅です。横に長い行は枠内でスクロールできます。SQLの `--`、改行、タブ、インデント、HTML特殊文字をコードとして保持します。

`@@@INFO` などの装飾枠内にコードフェンスを書いた場合は、既存の色付き枠の内側に同じ灰色のコード枠を置きます。リストや引用の中のコードフェンスも灰色枠になります。閉じフェンスの行にセミコロンを付けると閉じられず、後続の本文までコードとして扱われます。`;` は直前のSQL行末に置き、閉じフェンスは単独行にしてください。この書き方はMarkdown Linterが警告します。


## JSON変換辞書

記法と基準定義は `dictionaries/standard_dict`、出力するHTML・CSSは `dictionaries/replace_dict` にあります。配布版では、EXEと同じ階層にある辞書をRegex-Padで開き、JSONのキーと `{content}` などの差し込み名を保ってUTF-8で保存します。変更後はサンプルを変換して結果を確認します。[辞書ファイル案内](dictionaries/file_guide.md) [変換辞書の編集例](dictionaries/README_jp.md)

## 削除補助ツールの安全確認（2026-12-31）

`module_cleaner.py` は、インストール前後の記録と差分が一致する、
専用venv・モジュール・許可されたキャッシュ配下の個別ファイルだけを削除します。
原稿、変換結果、モデル、辞書、ログ、記録、フォルダー自体は残します。
リンク・ジャンクション等の再解析ポイント、ハードリンク、管理範囲外、
インストール後にサイズや更新時刻が変わったファイルは削除しません。

まず `python module_cleaner.py --dry-run --app-root "実際の配布フォルダー"`
で一覧を確認します。削除する場合は `--dry-run` を `--clean` に変え、
表示された一覧を確認して `DELETE` を入力してください。
`--yes` でも対象と記録の再検証は行います。
旧形式の記録が不完全な場合は拒否します。削除のために記録を手で補わないでください。

更新時刻はインストーラーが整数の `mtime_ns` として記録し、削除前にもナノ秒単位で照合します。
同じ秒内・同サイズの変更も、記録時から更新時刻が異なれば削除しません。
インストール後の記録または差分に `mtime_ns` がない旧記録では、そのファイルを保持します。
秒単位の表示用時刻や現在のファイルから高精度の記録を推定・補完しません。

これは誤削除を減らす防御です。同じ権限の別プロセスが記録すべてを改ざんした場合や、
検査と削除の間のごく短い競合まで完全に防ぐものではありません。
Windows実機のジャンクションと配布EXEは未検証です。

## 「開く」の初期フォルダー（config.json）

アプリを終了してから、EXEの隣の `config.json` に `"default_open_folder": "D:/oka-lab"` を指定します。既存の設定がある場合は、この項目だけを追加・変更してください。Windowsの区切り文字は `/` または JSONでエスケープした `\\` を使用します。再起動後の「開く」画面に適用されます。名前を付けて保存の場所や、起動時のファイル復元は変更しません。

空文字列・未指定・存在しないフォルダー・ファイルを指定した場合は、従来のダイアログの既定場所を使います。相対パスはconfig.jsonのあるフォルダーを基準にします。EXE版ではEXEの隣、ソース実行時はプロジェクトルートの設定を使用します。`config.example.json` は項目の見本です。wp-convは設定ファイルを自動作成・上書きしません。

ビルドは個人設定を配布用の標準設定に変える場合があるため、ビルド後に実際に起動するEXEの隣のconfig.jsonを確認してください。Regex-Padでは見本の1項目だけで既存のconfig.json全体を置き換えず、既存項目を残して追記します。

ビルド時は `config.example.json` を同梱して検証し、EXEの隣に `config.json` がなければ標準設定を配置します。既存のconfig.jsonは `dist/config-backups/` に控えを保存し、再ビルド後もバイト単位で保持します。個人用のプロジェクト直下config.jsonは配布用標準値に取り込みません。アプリ実行時には設定を自動作成・上書きしません。
