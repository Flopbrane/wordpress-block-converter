# wp-convの変換辞書

## 生成HTMLの改行・字下げ

`replace_dict/replace_blocks.json` の `html_readability` で、生成表の字下げと長い生成CSSの整形開始長を変更できます。

```json
"html_readability": {
  "indent": "  ",
  "css_line_length": 320
}
```

`indent` は半角スペース・タブだけ、`css_line_length` は1以上の整数にしてください。旧編集用辞書にセクションがない場合は、同梱辞書の設定を使います。CSS整形開始長は最大行長の保証ではありません。引用符内・URL/関数内・カスタムプロパティ・HTMLエンティティなど、安全に分けられない部分は保持します。

通常のBRは連続するタグの末尾で改行し、既存のソース改行は増やしません。表の締めタグや、生成レイアウト・メディアの安全な締めタグ後も改行します。本文途中のリンク・強調の境界や、コード・white-space指定の領域、取り込んだ既存HTMLは保持します。

Regex-Padの既存 `wp_html_replace.json` のBR改行追加ルールを整形済み出力へ重ねて実行すると、空行が増えます。この目的での後処理は不要です。`@@@` スペーサーもwp-convが直接生成します。

Regex-Padで対象のJSONを開き、UTF-8で保存します。配布版では、EXEと同じ階層の `dictionaries` を編集します。各ファイルの先頭はJSONオブジェクトです。既存のセクションとキーを保持し、必要な値だけを変更すると差分を追いやすくなります。

| ファイル | 内容 | 編集例 |
| --- | --- | --- |
| `standard_dict/standard_rules.json` | 入力形式、独自記法、タグ判定、型つきの変換規則と各種既定値 | `converters.markdown_role_markers` の `ROLE_STYLES` で囲み枠の配色を変更 |
| `standard_dict/standard_markers.json` | Regex-Padと共有する `@@@` の役割と指定可能な属性 | 対応項目の確認に使用。仕様を変更する場合は、両アプリの検証処理も合わせて変更 |
| `replace_dict/replace_blocks.json` | 変換対象ごとのHTML、CSS、改行、置換テンプレート | `blocks.code` の `create_framed_code_html_frame_style` でコード枠の余白を変更 |
| `replace_dict/replace_tables.json` | 表のラッパー、テーブル、行、セルの出力 | `standard_table.cell_style.td` で本文セルの既定スタイルを変更 |
| `lint_reference.json` | WordPress HTMLの検査用辞書 | 変換時の出力テンプレートとは別に管理 |

`standard_` は入力や基準の定義、`replace_` は出力用データです。末尾の `rules`、`markers`、`blocks`、`tables` は対象を示します。基準定義で配列や正規表現が必要な項目は既存の `$type` を保持してください。出力ひな型では `{content}` や `{safe_text}` のような差し込み名を維持します。

## 表の装飾

表を1つだけ変える場合は、Markdownのその表の直前にある `@@@TABLE(style="…")` を編集します。すべての新規生成表に共通の既定値は `replace_tables.json` で変更します。列指定の背景色は `tbody-stripe` より優先されます。1列目も縞色にするには、その表の `column-1-background-color` を省きます。

`table_open` は共通の開始タグです。自動レイアウトと区別したい場合は `table_open_auto_layout` を追加できます。旧辞書にこのキーがあれば、その指定が優先されます。

## 旧辞書・検証

旧配布版のEXE隣の `conversion_rules.json`、`block_templates.json`、`table_block_templates.json` は、新パスの対応ファイルがない場合に利用できます。`build.ps1 -PreserveEditableDictionaries` は既存の編集用辞書を新しいパスへ引き継ぎます。通常のビルドでは新しい既定値をコピーし、ビルド前の編集用辞書を `dist/dictionary-backups/` 以下へ退避します。

辞書チェック対応版のRegex-Padでは、編集中に `F7` で構文、重複キー、参照、ひな型、セルCSSを確認できます。`build.ps1 -ValidateOnly` はソースのJSONを確認します。編集後はサンプルを変換し、生成HTMLを確認してください。`_internal/dictionaries` は同梱の既定値です。配布時に編集したい内容はEXEの隣に置きます。
