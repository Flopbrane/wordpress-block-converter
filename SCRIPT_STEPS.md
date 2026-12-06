# 改修記録

## 2026-12-06: Markdown標準構文の解析をmarkdown-it-pyへ移行

### 方針と役割

- `markdown-it-py 4.3.0` を採用。標準Markdownの見出し、段落、引用、リスト、表、コードフェンス、リンク、文字装飾の解析をトークン経由で行う。
- `converters/markdown_converter.py` を変換入口だけに整理し、標準トークンからGutenberg出力への接続を `converters/markdown_it_converter.py`、wp-conv固有の単独行記法と囲み枠用の参照リンクを `converters/markdown_specials.py` に分けた。
- `@@@` 装飾枠、`:::html` 等のレイアウト、目次、スペーサー、アンカー、WordPressブロック、表のCSS、Linter用辞書はwp-convが引き続き担当する。囲み枠内のコードフェンス処理は変更しない。
- Markdown表のセル内容はライブラリがレンダリングした安全なHTMLを使用する。既存の表出力辞書を通して、セルCSSと配置を維持する。他形式からの表変換は従来どおり。

### 互換性・依存関係

- 既存のWordPress出力で使用する段落の連結、通常の1行改行の `<br><br>`、日本語アンカー、二重バックスラッシュ改行、単独行のメディアURL・画像・ショートコード、参照リンクを維持した。本文中の画像はライブラリの解析結果からカスタムHTMLを生成する。
- Markdown標準のエスケープ処理に従い、表内の `\\</strong>` のバックスラッシュは表示されない。タグ自体は文字列としてエスケープされる。
- `requirements.txt` の既存の固定済み依存一覧を保持し、`requestments_dev.txt` に `markdown-it-py==4.3.0` と `mdurl==0.1.2` を追加した。
- `wp-converter.spec` と `build.ps1` は変更不要。PyInstallerで新しい依存を収録し、既存辞書JSON等3件の同梱・SHA-256照合に成功した。

### 確認結果

- 回帰テスト353件、変更ファイルのRuff、`pip check`、差分チェックに成功した。Setext見出し、入れ子のリンク装飾、リスト内の複数行コード、通常段落の改行も追加確認した。
- 配布用EXEを再ビルドし、Markdown見出し・装飾枠・カスタムHTML表・リスト・コードフェンスを含む原稿のCLI変換を確認した。
- Regex-Pad側は変更していない。実際のWordPressでの表示、下書き保存、再編集は未確認。

## 2026-12-06: Markdown表の表示仕様を修復

### Git履歴・旧実装の調査

- `blocks/table.py` と `dictionaries/table_block_templates.json` の履歴を確認した。初期版からコアtable形式が中心で、復旧可能な `div`＋インラインCSSの旧表テンプレートは見つからなかった。
- 変更前の新規生成表は `wp:html` の内側でも `<figure class="wp-block-table"><table class="has-fixed-layout">` を使い、表示用の幅・罫線・余白・背景色・文字揃えを明示していなかった。

### 辞書・Regex-Pad・コードフェンスの調査

- Regex-Padの `wp_conv_core/wp_blocks/wp_table.py`、Markdown変換、表辞書を参照した。こちらもコアtable形式で、装飾用の旧CSS実装はなかった。短い表行を列数に合わせる処理は参考にした。Regex-Pad側は読み取りのみで、変更していない。
- 今回のコードフェンス対応は `@@@` 装飾枠側の処理で、表の出力テンプレート変更とは別経路だった。コードフェンス処理には手を加えていない。
- EXEによる表だけの `.md` の確認で、内容判定がMarkdown表を区切り値データと誤認し、配置行を本文行にしていることを発見した。

### 改修内容・旧仕様との差

- Markdown・JSON・CSV等・PRE-WPから新規生成する表だけ、1つの `wp:html` 内に横スクロール用 `div`、`figure`、`table` を生成する。`has-fixed-layout` 依存を外し、表幅・罫線・余白・背景色を辞書のインラインCSSで指定する。背景色は `th` / `td` に直接指定する。
- Markdownの左右中央揃えを `data-align` とセルの `text-align` に反映する。短い行は空セルで補い、インラインコード、装飾、リンク、特殊文字のエスケープを維持する。
- `.md` は表だけの内容でもMarkdown変換へ送る。既存HTML表のクラス・style・キャプション・セル内HTMLはそのまま保持し、既存の `wp:html` を二重に囲まない。
- 表の外形とセルCSSは `dictionaries/table_block_templates.json` で変更可能。`README.md`、`README_jp.md`、配布用readme、`AGENTS.md` に新仕様を反映した。

### テスト・配布確認

- 既存の346件を含む全350件の回帰テスト、変更ファイルのRuff、`git diff --check` に成功した。通常表、ヘッダー、配置、空セル、短い行、装飾、リンク、エスケープ、複数表、HTML混在、Regex-PadからのMarkdownファイル相当の入力を確認した。
- `.spec` と `build.ps1` は表テンプレートJSONを既に同梱しており、修正不要だった。EXEを再ビルドし、辞書JSON等3件の同梱とSHA-256一致を確認した。EXE CLIでMarkdown表の横スクロール設定、左右配置、コード、リンク、配置行の扱いを確認した。
- 実際のWordPressテーマでの表示・下書き保存とRegex-Pad GUIでの操作は未確認。次の現地確認項目とする。

## 2026-12-06: 生成する囲み枠本体にもinline-blockを指定

- `@@@` 全6種類の装飾枠、PRE-WPの囲い込み・注意・補足枠の外側 `div` に `display:inline-block` を追加した。強調コード枠は既に `inline-block` だった。
- 対象はwp-convが生成する枠のみ。HTML入力に既に書かれた `<nav>` や `<div>` のstyleは保持する（利用者確認済み）。
- 字下げ幅の異なる `inline-block` の `span` が連続すると横並びになるため、グループ間に `<br>` を入れた。枠の色・余白・本文は維持する。
- 回帰テスト348件、Ruff、差分チェックに成功。EXEを再ビルドして辞書JSON等3件の同梱を確認し、CLIでMarkdown装飾枠・PRE-WP囲い込み・注意枠の外側 `div` が `display:inline-block` になることを確認。

## 2026-12-06: 枠囲みの字下げspanをinline-blockに統一

- `@@@` 装飾枠内で連続する字下げ行をまとめる `span` の `display` を `block` から `inline-block` に変更した。字下げ幅、空行、リンク、エスケープ処理は維持する。
- 枠囲み生成処理の `display:block` を全検索し、該当箇所はこの1件だった。CSS lint用のテスト文字列にある `display:block` は変換出力ではないため対象外。
- 回帰テスト348件、Ruff、差分チェックに成功。EXEを再ビルドし、CLI変換で `display:inline-block` が1件、`display:block` が0件であることを確認。実際のWordPressでの表示は未確認。

## 2026-12-06: フェンスなし装飾枠のSQL字下げ表示

- 再現: `@@@INFO` 内のフェンスなしSQLで、行頭の半角スペースが `_render_role()` の `strip()` によって消えていた。空行を挟んだ行は別段落になり、同じ字下げ幅として扱われなかった。
- 修正: 枠本文の行頭から半角スペース・タブ・先頭の `&#x20;` / `&#32;` を数え、同じ幅の行をまとめた `span` に `display:inline-block`、`padding-left:幅ch`、`white-space:pre-wrap` を付ける。グループ内の空行は `<br>` で保持し、本文とリンク等のHTMLエスケープを維持する。フェンス付きコードと字下げのない通常文章の処理は変更しない。
- 確認: 実際に提示されたSQL例に近い入力、2スペース・4スペース・タブ、空行、HTML文字、インラインリンクを回帰テストに追加。全348件成功、Ruffと `git diff --check` 成功。配布用EXEを再ビルドし、CLIで単一の `wp:html` と3行をまとめた `padding-left:4ch` を確認。実際のWordPressでの表示・保存は未確認。

## 2026-12-06: 装飾枠内のコードフェンスとインデント保持

- 原因: `expand_role_markers()` が枠内のコードフェンスを一律に拒否していた。枠本文は `_render_role()` が各行に `strip()` を適用して段落へ変換するため、フェンスのないSQLの字下げは失われていた。
- 改修: 全種類の `@@@` 装飾枠でフェンスの開始・終了を状態管理し、コード中の `@@@END` 等を文字として扱う。枠内の説明文とコードを同時に出力し、コードは既存のエスケープ処理を使用して `pre/code` にする。言語名を検証し、字下げ・タブ・空行を保持する。生成した `:::html` 内の `pre` にある `:::` もレイアウト終了記号と混同しない。
- エラー: 閉じ忘れたフェンス、不正な言語名、入れ子のマーカーについて行番号・対象枠・修正ヒントを返す。枠内のフェンス閉じ忘れで一般のMarkdownエラーが重複しないようにした。
- 未解決・注意: フェンスのない通常文章とプログラムコードは自動判別しない。空白を正確に残すコードはフェンスで囲む。実際のWordPressテーマでの表示・保存とRegex-Pad GUI操作は未確認。
- 回帰確認: 全346件成功、変更したPythonファイルのRuff成功。WordPress HTML lintで生成結果にエラーなし。Regex-Padで編集したMarkdownを想定した `.md` ファイルの入出力を確認。フェンスを両方削除した原稿はエラーなし、片側だけ残る原稿は残存フェンス行を報告する。
- 配布確認: `build.ps1` でEXEを再ビルドし、辞書JSON 2件と `correct_data.json` の同梱検証が成功。配布用READMEも同梱し、EXEのCLIでSQLコードの4スペース・タブと単一カスタムHTML枠を確認。`.spec` の追加変更は不要。

## 2026-12-05: 表・リスト・囲み枠をカスタムHTMLで出力

- Markdown・HTML・JSON・区切り値・PRE-WPテキスト由来の表は、生成処理から `wp:html` で囲む。生成した表の `figure`・`table`・`thead`・`tbody`・`tr`・`th`・`td` と、配置・装飾・リンク・空セル・HTMLエスケープを維持する。
- リストは `ul` / `ol` と `li` を `wp:html` 内に出力する。HTML入力の既存属性、クラス、style、子要素は保持する。従来の `wp:list` コメントは新規生成しない。
- Markdownの `@@@` 枠囲み、PRE-WPの `[Box]`、HTMLのstyle付き枠囲みは、引き続き単一の `wp:html` で出力する。既存の `wp:html` は二重に囲まない。
- 安全変換モードでは、表とリストのカスタムHTML境界を残す。タグ・属性の安全フィルターは従来どおり適用する。
- 表テンプレートから新規生成用のコアtableコメントとWordPressバージョン指定を外した。旧 `wp:table` を読み込む場合のlintは維持する。
- `wp-converter.spec` と `build.ps1` を確認。必要な辞書JSON 2件と `correct_data.json` は収集・検証対象に含まれ、新しい配布資産は追加していない。
- 自動テスト: 324件成功。Ruff確認済み。Regex-Padで編集したMarkdownを模したファイルの変換を確認。実際のRegex-Pad GUI連携とWordPressでの表示・保存は現場での確認待ち。
- `build.ps1` で配布用EXEを再ビルド。辞書JSON 2件と `correct_data.json` の同梱・SHA-256一致を確認。生成EXEでMarkdownを変換し、通常モードで枠囲み・リスト・表がそれぞれ単一の `wp:html` となることを確認。
- 安全変換モードでは従来の方針により枠囲みのstyleを除去し、枠の装飾は残さない。表・リストのHTMLブロック境界は保持する。
