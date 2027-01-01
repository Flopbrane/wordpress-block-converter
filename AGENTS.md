# AGENTS.md

## Project Overview

This project is a Python tool that converts plain text, Markdown, and HTML files into WordPress Gutenberg-compatible HTML.

The main goal is to help beginners create WordPress articles safely and predictably.

## Language

Please explain changes and suggestions in Japanese.

Code comments may be in Japanese when they help readability.

## User's Python environments

- The current main wp-conv environment is `D:\Dev\venvs\venv_wp_conv312\Scripts\python.exe` (Python 3.12.10).
- A separate environment is available at `D:\Dev\venvs\venv_wp_conv314\Scripts\python.exe` (Python 3.14.11) for compatibility checks and future primary use.
- Preserve both environments. Do not change or reinstall their packages without authorization. The user reports that the 3.14 environment already has the modules used by the 3.12 environment; verify the actual versions when needed.
- Run selected tests using the desired environment's full Python path. For Windows builds use `build.ps1 -PythonPath <python.exe>` to choose explicitly; `-ValidateOnly` checks source JSON only and does not validate Python, run tests or build an EXE.

## Naming Rules

Use these names consistently:

- `load_file_path`: path of the input file
- `save_file_path`: path of the output file
- `load_file`: input data file
- `save_file`: output data file

Avoid using vague names such as `input_file` or `output_file` when the above names fit.

## Project Structure

```text
wp_converter/
├─ main.py
├─ converters/
│  ├─ markdown_converter.py
│  ├─ text_converter.py
│  └─ html_converter.py
├─ blocks/
│  ├─ paragraph.py
│  ├─ heading.py
│  ├─ code.py
│  └─ list_block.py
└─ dictionaries/
   ├─ markdown_dict.py
   ├─ text_dict.py
   └─ html_dict.py
````

## Responsibilities

### main.py

- Receive `load_file_path` and `save_file_path`
- Detect file type by extension
- Call the correct converter
- Save the converted WordPress HTML

### converters/

Converters read source text and convert it into WordPress block HTML.

- `markdown_converter.py`: Markdown変換の入口
- `markdown_it_converter.py`: markdown-it-pyのトークンをGutenbergブロックへ変換
- `markdown_specials.py`: 独自記法と囲み枠用の参照リンク
- `text_converter.py`: convert plain text
- `html_converter.py`: clean and convert existing HTML

### blocks/

Blocks generate WordPress Gutenberg block strings.

- `paragraph.py`: paragraph block
- `heading.py`: heading block
- `code.py`: code block
- `list_block.py`: list or HTML list block

### dictionaries/

Dictionaries define conversion rules.

- `markdown_dict.py`: Markdown symbols and rules
- `text_dict.py`: plain text rules
- `html_dict.py`: HTML tag handling rules

## WordPress Output Policy

Generate WordPress Gutenberg-compatible HTML.

Use block comments such as:

```html
<!-- wp:paragraph -->
<p>本文</p>
<!-- /wp:paragraph -->
```

For headings, use Gutenberg heading blocks.

For generated tables, use one Custom HTML block with a scrollable wrapper and inline cell styles from `dictionaries/replace_dict/replace_tables.json`. Preserve imported HTML table attributes and styles.

Markdown `@@@` callouts are Custom HTML blocks. Keep fenced code inside a callout
as escaped `pre`/`code` HTML while preserving indentation, tabs, and blank lines.
Treat `@@@END` inside a code fence as literal code.
For unfenced callout text, preserve leading indentation with grouped, escaped HTML spans.

For lists, prefer simple and stable HTML output. If WordPress list blocks become unstable, use an HTML block.

Example:

```html
<!-- wp:html -->
<ul>
  <li>項目1</li>
  <li>項目2</li>
</ul>
<!-- /wp:html -->
```

## Coding Policy

- Keep the code beginner-friendly.
- Prefer simple functions over complex classes.
- Add type hints where useful.
- Avoid unnecessary abstractions.
- Do not rewrite unrelated files.
- Do not make large refactors unless requested.
- Use only the Python standard library at first.
- Markdownの標準構文解析には、現在採用済みの `markdown-it-py` を使用します。実行用依存は `requirements.txt` に固定します。
- Add pandas only if there is a clear benefit.

## Safety Policy

### Cloud development workflow

- After authorized changes in the cloud workspace, commit them, push a feature
  branch to `Flopbrane/wordpress-block-converter`, and create a pull request.
- This workflow is authorized by the user; do not ask again for routine push and
  pull request creation within the requested scope.
- Leave merging to the user. Include focused test results and unverified items
  in the pull request description.

### WC pull request structure

- Use `main` as the Base of every WC pull request. Each new branch contains only
  the changes for one WC item; never use a WC work branch as the merge target.
- Preserve existing branches and commits. Do not rewrite history, force-push,
  or merge a pull request without the user's instruction.
- Keep `SCRIPT_STEPS.md` and `脆弱性対策.md` untracked, following `.gitignore`.
- Test each WC independently and check that the proposed merge order combines
  cleanly before handing the queue to the user.

Before changing behavior, explain what will change.

When adding code, keep changes small and testable.

Do not delete files unless explicitly requested.

## Test Policy

For `module_cleaner.py`, keep deletion limited to allowlisted individual files
verified against installation snapshots. Keep drafts, outputs, models, dictionaries,
logs, and installation records. Reject links/reparse points (including ancestors),
hard links, and changed files. Do not restore recursive directory deletion.
Use temporary folders for cleaner tests; never use the user's actual data.

When possible, add small sample tests or manual test examples.

Use simple sample files such as:

- `sample.md`
- `sample.txt`
- `sample.html`

Confirm that output can be opened and pasted into WordPress.

## Current Development Goal

First build a minimal working version:

1. Convert plain text paragraphs.
2. Convert Markdown headings and paragraphs.
3. Convert simple HTML paragraphs.
4. Save WordPress-compatible HTML.
5. Add list and code block support after the basic version works.

```text
PowerShellで作るなら、`D:\PC\Python` にいる状態でこれです。
```

```powershell
notepad .\wp_converter\AGENTS.md
```

開いたメモ帳に上の内容を貼り付けて保存すればOKです。

先生としては、最初は --「平文 `.txt` → WordPress段落HTML」だけを完成--させるのがおすすめです。そこが通れば、MarkdownとHTMLは後からかなり楽に足せます。
