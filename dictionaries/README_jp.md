# 変換辞書の編集

レジパで次のJSONを開き、UTF-8で保存してください。保存後の変更は次の変換から読み込みます。wp-convの再起動や、色・余白を変えるためのexe再ビルドは不要です。今回のJSON対応を初めてexeへ入れる際には再ビルドが必要です。

| ファイル | 編集する内容 |
| --- | --- |
| `standard_dict/standard_rules.json` | 独自記法の正規表現、変換先、囲み枠の色、スペーサーの高さ、拡張子、許可タグなど |
| `standard_dict/standard_markers.json` | 独自マーカーの種類と指定可能なstyle属性 |
| `replace_dict/replace_blocks.json` | 段落・見出し・囲み枠・コード・リスト・画像などの出力HTML、CSS、改行、標準Markdownの出力タグ |
| `replace_dict/replace_tables.json` | 表の外枠、セル、背景色、文字の配置、余白 |

Python側の `*_dict.py` はJSONを読むための窓口です。変換ルールの実データや、読めないときに代用する辞書は入っていません。ファイルが見つからない、不正なJSON、キーの重複、正規表現の誤り、循環参照などはエラーになります。

## よく使う編集場所

JSON内を次の名前で検索すると、該当項目を見つけられます。

| 変更したいもの | セクション | 項目 |
| --- | --- | --- |
| INFOなど6種類の枠の色・文字サイズ | `converters.markdown_role_markers` | `ROLE_STYLES` |
| 枠の余白・線・角丸・行の高さ | `converters.markdown_role_markers` | `render_role_style`（ひな型側） |
| `@@@` のスペーサー高さ | `converters.markdown_role_markers` | `SPACER_HEIGHT` |
| 枠本文の1回の改行 | `converters.markdown_role_markers` | `append_text`、`flush_paragraph`、`flush_indented_2`（ひな型側） |
| フェンス付きコードの枠 | `blocks.code` | `create_framed_code_html_frame_style`、`create_framed_code_html_pre_style`、`create_framed_code_html_code_style`（ひな型側） |
| Mermaidの図 | `blocks.code` | `mermaid_open`、`mermaid_close`、`mermaid_script`（ひな型側） |
| SVG・GeoJSON・TopoJSON・ASCII STLの図 | `blocks.code` | `VISUAL_FENCES`（ルール側）と各 `*_open`・`*_script`（ひな型側） |
| 通常のMarkdown本文 | `converters.markdown_it_converter` | `render_paragraph`（ひな型側） |
| 標準Markdownの太字・リンク・インラインコード | `markdown_tokens` | `strong_open`、`link_open`、`code_inline`（ひな型側） |
| WP-TXTの注意・補足枠 | `converters.wp_txt_converter` | `NOTE_BOX_STYLES` |
| 平文の改行 | `dictionaries.text_dict` | `TEXT_LINE_BREAK_HTML`（出力ひな型側） |
| 独自スペーサーの記法 | `dictionaries.markdown_dict` | `MARKDOWN_SPACER_PATTERN` |
| WP-TXTの開始・終了記法 | `dictionaries.wp_txt_dict` | `WP_TXT_CODE_START_EN`、`WP_TXT_CODE_END_EN`など |

## 色の例

`ROLE_STYLES` の `INFO` は次の形式です。`items` の順番は「文字と線の色」「背景色」「文字サイズ」です。文字サイズを空文字列にすると、枠共通のサイズを使います。

```json
"INFO": {
  "$type": "tuple",
  "items": ["#24445C", "#E8F4FC", ""]
}
```

## ひな型の例

`render_role_style` では、`display:block;width:fit-content;` と `margin:1.5em auto;` で枠全体を中央配置します。`text-align:left;` は枠内の本文の左揃えです。`max-width:100%;box-sizing:border-box;overflow-wrap:anywhere;` で長い本文が枠を押し広げにくくしています。

`render_role_style` の `padding:14px 16px;` を `padding:8px 12px;` にすると、枠内の余白が変わります。`{color}` と `{background}` には、色の辞書から値が入ります。

ひな型の `{safe_text}` や `{safe_html}` は、Pythonで安全に処理した本文を差し込む場所です。HTMLの引用符はJSON内で `\"`、改行は `\n` と書きます。文字としての波括弧は `{{` と `}}` にします。差し込み名にPython式を書くことはできません。

Gutenbergの開始・終了コメントは対にしてください。開始タグやブロック境界を変える場合は、対応する閉じタグ・結合判定用ひな型も合わせる必要があります。通常の色・余白変更ではCSS部分を編集すれば十分です。

## 正規表現・参照・変換先

```json
"MARKDOWN_SPACER_PATTERN": {
  "$type": "regex",
  "pattern": "^\\s*\\[spacer(?::(\\d+))?\\]\\s*$",
  "flags": ["IGNORECASE"]
}
```

JSONではバックスラッシュを2個で書きます。括弧で取り出す値の順番は変換処理と対応しています。例えばスペーサーでは、最初の括弧が高さです。

`{"$ref": "セクション.項目"}` は別項目への参照です。同じ記法や値を別々に編集せずに済むように使っています。`$type` の `set` は重複しない一覧、`tuple` は順番のある一覧、`mapping` はキーと値の組、`union` は一覧の合成、`join` は文字列の結合です。

変換先関数は `{"$type":"converter","name":"blocks.spacer:create_spacer_block"}` のように指定しています。既存の `blocks` 内の `create_...` 関数だけを使い、引数の意味と数が合うものを指定します。JSONにPythonコードを埋め込んで実行する仕組みではありません。

標準Markdownの文法解析は引き続き `markdown-it-py` が担当します。JSONで変更できるのは独自記法の判定・変換先・出力です。`dictionaries.markdown_dict` にある見出しなどの正規表現は、Linter等でも参照しますが、ライブラリが解析する標準Markdownの文法を置き換えるものではありません。新しい解析処理が必要な記法や、新しい種類の変換関数を作る場合はPython側も追加します。

## exe版で開く場所

ビルド後は、`wp-converter.exe` と同じ階層の `dictionaries` フォルダーにある4ファイルを編集します。このフォルダーがある場合、同梱の初期値より優先して読み込みます。必要なJSONが欠けていたらエラーにします。

外部の `dictionaries` フォルダーがない配布形式では、`_internal/dictionaries` 内のJSONを使います。

`build.ps1` は `dictionaries` 内の全JSONを自動で同梱し、同梱後にJSONの構文とハッシュを確認します。通常の再ビルドでは、exeの隣の編集用辞書4ファイルも最新のソース辞書で更新し、ソースとのハッシュ一致を確認します。以前の編集用辞書はビルド前に `dist/dictionary-backups/日時/` へ保存するので、必要な編集を後から戻せます。`correct_data.json` の個人設定は従来どおり保持します。

既存の編集用辞書をそのまま使う場合は `./build.ps1 -PreserveEditableDictionaries` を指定します。この場合、古い辞書の見た目が優先されるため、新しい中央配置などの変更は自動反映されません。

ビルドせずに辞書の読み込みと一覧だけを確認する場合は `./build.ps1 -ValidateOnly` を使います。
