# WordPress Block Converter

Convert plain text, Markdown, and simple HTML files into WordPress Gutenberg-compatible HTML blocks.

This project is designed as a small beginner-friendly Python tool for preparing article drafts before pasting them into the WordPress block editor.

This tool is designed for users who prefer preparing stable WordPress block HTML outside the visual editor and pasting it into the code editor.

## Features

- Convert plain text paragraphs into WordPress paragraph blocks
- Convert marked plain text `.prewp_txt`, `.wp_txt`, and `.wptxt` files into headings, paragraphs, lists, quotes, code, tables, and images
- Convert Markdown headings, paragraphs, lists, quotes, code blocks, tables, separators, images, and shortcodes
- Convert simple HTML headings, paragraphs, lists, quotes, code blocks, tables, images, links, and shortcodes
- Convert CSV/SSV/TSV/PSV separated-value files into table blocks
- Convert JSON structure data into headings, paragraphs, lists, tables, and FAQ sections
- Convert YouTube, YouTube Shorts, TikTok, Vimeo, and other supported service URLs into WordPress embed blocks
- Convert direct media/file URLs into `image`, `video`, `audio`, or `file` blocks
- Keep common inline formatting such as links, bold, and italic text
- Insert a 24px spacer between plain text paragraphs
- Choose files with a simple GUI
- Run from the command line when needed
- Check converted WordPress block HTML with `wp_html_lint`
- Uses only the Python standard library

## Supported Input Files

| Format           | Extensions                                |
| ---------------- | ----------------------------------------- |
| Plain text       | `.txt`                                    |
| Marked plain text | `.prewp_txt`, `.wp_txt`, `.wptxt`       |
| Markdown         | `.md`, `.markdown`                        |
| Document to Markdown | `.rtf`, `.doc`, `.docx`                |
| HTML             | `.html`, `.htm`                           |
| Separated values | `.csv`, `.ssv`, `.tsv`, `.psv`, `.pipesv` |
| JSON             | `.json`                                   |

RTF and DOCX files open in the editor as Markdown. Save the editable copy as `.md` before converting it to WordPress HTML; the original document is kept. Legacy `.doc` requires a separately installed LibreOffice. When it cannot be found, a dialog offers to open the official download page; users may instead resave the document as DOCX. LibreOffice is not bundled with wp-conv. PDF input is deferred. Images and complex document layouts may not carry over, so review the Markdown before saving.

## Editing Plain Text as Markdown

When converted directly, an ordinary `.txt` file remains simple plain text whose blank lines become paragraph breaks. To add headings, lists, quotes, code blocks, tables, links, or images, open the file in `text_editor` and use its context menu to insert standard Markdown syntax. The normal workflow keeps the original `.txt` file and saves the edited draft as `.md`.

The Markdown context menu also includes page links and anchored heading/paragraph templates. Use the same ID in `#section` and `{#section}`.

Files ending in `.txt`, `.md`, or `.markdown` show `Markdown` as the editing format. Their context menu inserts headings, lists, quotes, bold text, inline/fenced code, links, images, tables, and separators.

When `Save as WordPress HTML` is selected, the editor first asks where to save the Markdown source. Only after that save succeeds does it ask for the `.wp_html` destination, read the saved Markdown back, and convert it. Cancelling the Markdown save also cancels the WordPress conversion.

Existing `.prewp_txt`, `.wp_txt`, and `.wptxt` drafts remain supported as a legacy format. Opening one of these files keeps the original marker menu, linter, and converter. New ordinary drafts should use Markdown.

## Version Support

| Version | Support | Status |
| ------- | ------- | ------ |
| Ver.1.0 | Basic plain text, Markdown, and HTML conversion | Supported |
| Ver.1.1 | Embed URLs, image/video/audio/file URLs, and three conversion modes | Supported |
| Ver.1.2 | Convert CSV / SSV / TSV / PSV into table blocks | Supported |
| Ver.1.3 | Generate headings, paragraphs, lists, tables, and FAQ sections from JSON | Supported |
| Ver.1.4 | Markdown custom layout syntax for image rows, media-text sections, CTA, FAQ, and card layouts | In progress |
| Ver.1.5 | wp_html_lint for block comments, heading levels, tables, links, and images | Supported |
| Ver.1.6 | WP-TXT syntax for stable conversion from lightly marked plain text into headings, lists, quotes, code, tables, and images | Supported |

## Supported WordPress Blocks

| Content              | WordPress block        |
| -------------------- | ---------------------- |
| Paragraph            | `core/paragraph`       |
| Heading              | `core/heading`         |
| List                 | `core/html` (`ul`/`ol`) |
| Code                 | `core/code`            |
| Quote                | `core/quote`           |
| Spacer               | `core/spacer`          |
| Separator            | `core/separator`       |
| Table                | `core/html` (`table`)   |
| Custom HTML          | `core/html`            |
| Image                | `core/image`           |
| Video file           | `core/video`           |
| Audio file           | `core/audio`           |
| Download file        | `core/file`            |
| Shortcode            | `core/shortcode`       |
| External service URL | `core/embed`           |

## Conversion Details

### Plain Text

- Blank lines split paragraphs.
- Line breaks inside a paragraph become `<br><br>`.
- A 24px spacer block is inserted between paragraphs.

### Marked Plain Text

Marked plain text is a lightly marked text format for writing WordPress articles more predictably than plain `.txt`. Use `.prewp_txt` for new files; `.wp_txt` and `.wptxt` remain supported.

The English markers below are recommended for new English-language drafts. Existing Japanese markers are still supported for backward compatibility.

| Syntax | Output |
|---|---|
| `[Heading:Heading text]` | h2 heading |
| `[Subheading:Subheading text]` | h3 heading |
| Blank line | Paragraph break |
| `- Item` or `* Item` | Unordered list |
| `1. Item` | Ordered list |
| `> Quote` | Quote |
| `---` | Separator |
| `[Spacer:50]` | 50px spacer |
| `[Link:Label|https://example.com/]` | Link |
| `[Image:https://example.com/image.jpg|Alt text]` | Image |
| `[Audio:https://example.com/audio.mp3]` | Audio block |
| `[Video:https://example.com/video.mp4]` | Video block |
| `[File:https://example.com/file.pdf]` | File block |
| `[Code]` to `[/Code]` | Code block |
| `[EmphasisCode]` to `[/EmphasisCode]` | Emphasized code block |
| `[List]` to `[/List]` | Explicit unordered list |
| `[OrderedList]` to `[/OrderedList]` | Explicit ordered list |
| `[Table]` to `[/Table]` | Table |
| `[HTML]` to `[/HTML]` | Raw HTML block |
| `[Box]` to `[/Box]` | Boxed content |
| `[Notice]` to `[/Notice]` | Notice box |
| `[Supplement]` to `[/Supplement]` | Supplement box |
| `[Steps]` to `[/Steps]` | Ordered steps |
| `[ImageRow:24px]` to `[/ImageRow]` | Row of images with a gap |

Example:

```text
[Heading:About WordPress]

WordPress is a system for creating websites and blogs.

[Subheading:What it can do]

- Write articles
- Insert images
- Create tables

See [Link:Official site|https://example.com/] for details.

[Image:https://example.com/image.jpg|Example image]

[Audio:https://example.com/audio.mp3]

[Video:https://example.com/video.mp4]

[File:https://example.com/manual.pdf]

[Code]
<p>This is a paragraph.</p>
[/Code]

[EmphasisCode]
functions.php
[/EmphasisCode]

[List]
Item 1
Item 2
Item 3
[/List]

[Table]
Item|Description
h2|Large section
[/Table]
```

### Markdown

Supported Markdown-style input includes:

- Headings: `#`, `##`, up to `######`
- Paragraphs
- Unordered lists: `-`, `*`, `+`
- Ordered lists: `1.` or `1)`
- Code fences: triple backticks
- Inline code: single backticks, such as `` `text` ``, become `<code>text</code>`
- Quotes: `> quote`
- Tables: `| column | column |`
- Images: `![alt](https://example.com/image.jpg)`
- Links: `[label](https://example.com/)`
- Page jumps: pair `[Go to section](#section)` with `## Section {#section}` or `Body text {#section}`. The link uses `href="#section"`; the target uses `id="section"`.
- Bold and italic: `**bold**`, `*italic*`
- Separators: `---`, `***`, `___`
- Spacer marker: `[spacer]` or `[spacer:60]`
- WordPress shortcodes: `[shortcode ...]`
- Standalone URLs for embeds, media, and files

Backtick syntax is treated as Markdown only. It is converted only for `.md` and `.markdown` files: single-backtick text becomes inline `<code>`, and triple-backtick fences become WordPress `wp:code` blocks. In `.txt`, `.html`, `.htm`, and other formats, backticks are preserved as ordinary text.

#### Table of contents and additional Markdown syntax

Place `[wpconv-toc]` on its own line before the article headings. The converter creates links and unique heading IDs automatically; copied heading lists do not need manual search and replace. Use actual `#` heading markers in the source, not escaped `\#`.

`[word]{#point}` marks an exact word as a page-jump target, while `[go](#point)` links to it. The paragraph is kept in Custom HTML to preserve the target position. Reference links, link titles, URLs containing parentheses, nested lists, table column alignment, `~~~` code fences, and `~~strikethrough~~` are supported. Use an explicit `:::html` ... `:::` region for raw HTML. A relative image path is converted, but the image must also exist at the destination WordPress URL.

#### Markdown Custom Layout Syntax

Ver.1.4 treats content from `:::name` to `:::` as one layout instruction.

Current or planned layout names include:

- `:::image_text_left`: image on the left, text on the right
- `:::image_text_right`: image on the right, text on the left
- `:::image_row_3_gap`: three images with spacing
- `:::image_row_3_no_gap`: three images without spacing
- `:::float_image_left`: left-aligned floating image
- `:::float_image_right`: right-aligned floating image
- `:::cta`: CTA heading, text, and button
- `:::faq`: FAQ
- `:::cards`: card-style layout

Example:

```markdown
:::image_text_left
image: https://example.com/service.jpg
alt: Service image
title: Our Service
text: Add service description text here.
width: 40
:::
```

Example with floating image:

```markdown
:::float_image_left
image: https://example.com/sample.jpg
alt: Sample image
width: 240
:::
```

### HTML

Supported simple HTML input includes:

- `<p>`, `<h1>` to `<h6>`
- `<ul>`, `<ol>`, `<li>`
- `<blockquote>`
- `<pre>`, `<code>`
- `<table>`, `<tr>`, `<th>`, `<td>`
- `<img>`
- `<a>`
- `<strong>`, `<b>`, `<em>`, `<i>`

Tables generated from Markdown, JSON, separated values, and PRE-WP text use `wp:html` around a width-constrained `div`, `figure`, and `table`. The table and each cell have inline CSS for width, borders, padding, and background colors. Markdown column alignment is applied as `text-align` on each cell. Inline formatting, links, empty cells, and HTML escaping are retained; short Markdown rows are padded with empty cells. A `.md` file containing only a table is treated as Markdown, so its separator row controls alignment.

Newly generated tables use content-based width and wrap cell text once they reach the article width; table horizontal scrolling is disabled. Header cells are bold and centered horizontally and vertically; body cells are left-aligned and vertically centered. Cell padding is 5px vertically and 10px horizontally. Explicit Markdown column alignment overrides the horizontal defaults. Imported HTML table styles are preserved.

Markdown parsing uses `markdown-it-py 4.3.0` for standard headings, paragraphs, lists, tables, code fences, links, and inline formatting. wp-conv still handles `@@@` frames, `:::` layouts, spacers, table styling, anchors, and Gutenberg output. The syntax dictionaries remain available to the linter and to wp-conv-specific rules. For source execution, install `requirements.txt` into the Python environment; development tools in `requestments_dev.txt` include those runtime dependencies.

HTML tables use `wp:html` regardless of decoration. Existing figure/table structure, classes, styles, captions, cell markup, and links are retained. Existing `wp:table` comments are removed, and an existing `wp:html` block is not wrapped twice. Lists and styled frames also use Custom HTML.

When an existing WordPress HTML document is loaded, old `wp:list`, `wp:table`, and styled `wp:group` frames are migrated to Custom HTML. Other blocks are left intact. Malformed blocks and frames containing dynamic child blocks are left unchanged for review.

The editable HTML table outline and cell styles are stored in `dictionaries/replace_dict/replace_tables.json`. Row and cell data are generated safely by Python. The PyInstaller specification includes this UTF-8 dictionary in distributed builds. These styles apply only to newly generated tables; imported HTML tables keep their original markup and styles. The earlier `has-fixed-layout` output is no longer generated for row data.

### Editing conversion dictionaries with Regex-Pad

Open the JSON under `dictionaries/standard_dict/` for input rules and marker definitions, or under `dictionaries/replace_dict/` for generated HTML and CSS. In a distribution, edit the copies beside the EXE. Save as UTF-8 and run a sample conversion. Keep the existing JSON keys and the template placeholders such as `{content}`. The file guide lists typical edits and explains how to carry over customizations from the old dictionary paths. [Dictionary file guide](dictionaries/file_guide.md)

### EXE build and bundled dictionaries

Run the PyInstaller build from the project folder:

```powershell
.\build.ps1
```

To select the build interpreter explicitly:

```powershell
.\build.ps1 -PythonPath D:\Dev\venvs\venv_wp_conv312\Scripts\python.exe
```

The build script locates a Python installation with PyInstaller through `WP_CONVERTER_PYTHON`, the project `.venv`, the standard `venv_wp_conv312`, or the normal `python` command. It bundles the dictionary directory tree and `correct_data.json` under `_internal`. Editable conversion dictionaries and `correct_data.json` are also placed beside the EXE.

Before building, JSON syntax is validated. After building, the script checks the EXE and every required data file, validates the bundled JSON, and compares SHA-256 hashes with the source files. An existing portable `correct_data.json` beside the EXE is preserved across rebuilds.

Distribute the complete `dist\wp-converter\` folder, not only `wp-converter.exe`.

Files ending in `.html` or `.htm` are always treated as source HTML, even when the first line is an existing `<!-- wp:... -->` comment. Existing Gutenberg comments are removed and the HTML elements are converted again into paragraph, heading, list, table, and other WordPress blocks. For complete HTML documents, only the contents of `<body>` are used. Files ending in `.wp_html` remain treated as already converted WordPress block HTML and are preserved when block comments are present. If source HTML contains no element supported by the native converters, it is still returned inside one `wp:html` block rather than as raw unwrapped HTML or an empty result.
- `<hr>`

`<b>` is converted to `<strong>`, and `<i>` is converted to `<em>` in the output.

Backticks in `.html` and `.htm` files are preserved as ordinary text. The converter must not rewrite backticks inside HTML content, especially inside `script`, `style`, `pre`, or `code` elements.

### Separated Values

CSV, TSV, SSV, and PSV files are converted into Custom HTML table blocks.

- `.csv`: comma-separated
- `.tsv`: tab-separated
- `.ssv`: space-separated or semicolon-separated
- `.psv`, `.pipesv`: pipe-separated

The delimiter is also detected from the file contents when possible. The first row is used as the header row.

### JSON

JSON structure data is converted into basic WordPress blocks.

- `title`, `heading`: heading
- `text`, `body`, `description`: paragraph
- `sections`, `blocks`, `content`: sections
- `items`, `list`: list
- `table`, `rows`: table
- `faq`, `faqs`: FAQ

This can be used to draft company pages, service pages, FAQ sections, and product lists from one JSON file.

### URL Handling

Standalone URLs are handled by type:

| URL type                                                                                                                | Output block     |
| ----------------------------------------------------------------------------------------------------------------------- | ---------------- |
| YouTube / YouTube Shorts / TikTok / Vimeo / Instagram / X / Twitter / Dailymotion / Twitch / TED / Spotify / SoundCloud | `core/embed`     |
| `.jpg`, `.jpeg`, `.png`, `.gif`, `.webp`, `.svg`, `.avif`                                                               | `core/image`     |
| `.mp4`, `.webm`, `.mov`, `.m4v`                                                                                         | `core/video`     |
| `.mp3`, `.wav`, `.ogg`, `.m4a`                                                                                          | `core/audio`     |
| `.pdf`, `.zip`, Office files                                                                                            | `core/file`      |
| Other URLs inside text                                                                                                  | normal HTML link |

## Requirements

- Python 3.10 or later

No external packages are required.

## Usage

Normal mode preserves trusted HTML and is not a sanitizer. Middle/office and High-Security/hi-security validate final HTML after style rewriting. See [WC-05](security/WC-05.md) for URL policy, entry points and remaining verification.

### GUI Mode

Run:

```powershell
python .\main.py --gui
```

Then choose:

1. Select one or more source files with Ctrl or Shift.
2. Choose the destination file. Check "全てのファイルをこのフォルダに保存する" to save the remaining selected files in the same folder with their default names. Existing names receive a numeric suffix such as `_2` to avoid overwrites.
3. After each conversion, choose "フォルダを開く", "次のファイルを変換する", or "終了". The next-file button advances through the selection; after the last file, it opens the file picker again.

Without the checkbox, the save destination is requested for each file. Text and document inputs still open the editor; closing it advances to the next selected file.

If no command-line paths are provided, GUI mode is opened automatically:

```powershell
python .\main.py
```

### Command Line Mode

```powershell
python .\main.py .\sample.md .\sample_wordpress.html
```

To open the helper editor for a plain text draft:

```powershell
python .\main.py .\sample.txt --edit-text
```

### Conversion Modes

Use `--mode` to switch output rules.

| Mode | Purpose |
| ---- | ------- |
| `normal` | Standard conversion. Keeps the existing HTML, Markdown, and embed behavior. |
| `middle` | Office WordPress output. It normalizes h1 to h2 for article bodies, writes heading levels explicitly, and removes dangerous HTML. |
| `high-security` | High-restriction output. It avoids CSS, dangerous tags, and dangerous attributes for safer saving in WordPress. |

```powershell
python .\main.py .\sample.md .\sample_wordpress.html --mode middle
```

For compatibility, the old `office` mode works the same as `middle`, and the old `hi-security` mode works the same as `high-security`.

In `middle`, `high-security`, `office`, and `hi-security` modes, `\\` with whitespace on both sides is treated as an explicit in-paragraph line break and converted to `<br><br>`. Backslashes attached to text, such as Windows paths like `C:\Users\...`, are left unchanged to avoid breaking paths.

For office WordPress output, paragraphs and headings use their core blocks. Tables, lists, and frames use `<!-- wp:html -->`. Security modes retain the Custom HTML boundary for sanitized tables and lists while removing unsafe tags and inline styles.

### WP HTML / CSS lint

You can check converted WordPress block HTML files and downloaded CSS files.

Recommended: move to the project folder in PowerShell before running the linter.

```powershell
cd D:\PC\Python\wp_converter
python .\lint.py .\sample_wordpress.html
```

To check a `.wp_html` file:

```powershell
python .\lint.py .\your_article.wp_html
```

CSS files are detected automatically by the `.css` extension:

```powershell
python .\lint.py .\style.css
```

If you need to force the mode, use `--input-type`.

```powershell
python .\lint.py .\style.txt --input-type css
python .\lint.py .\your_article.html --input-type wp-html
```

Use `--mode` when checking output for office WordPress or high-security environments. The default lint mode is `normal`.

```powershell
python .\lint.py .\your_article.wp_html --mode middle
python .\lint.py .\your_article.wp_html --mode high-security
python .\lint.py .\your_article.wp_html --mode normal
```

`normal` runs the standard structural checks. `middle`, `office`, `high-security`, and `hi-security` also warn about blocks and classes that may be hidden, disabled, or unstable in restricted WordPress environments.

If you prefer `python -m`, run it from the parent folder.

```powershell
cd D:\PC\Python
python -m wp_converter.lint .\wp_converter\your_article.wp_html
```

If your current folder is `D:\PC\Python\wp_converter\dictionaries` or another subfolder, move back to `D:\PC\Python\wp_converter` first.

For WordPress HTML, it checks:

- Matching `<!-- wp:paragraph -->` and `<!-- /wp:paragraph -->`
- Core block name typos such as `<!-- wp:paragaph -->`
- `<p>` and `</p>` inside paragraph blocks
- Heading block `level` matching the HTML heading tag from `<h2>` to `<h5>`
- `<figure class="wp-block-table">` and `<table>` inside table blocks
- HTML tag typos such as `<strnog>` and `<spna>` in both plain HTML and WordPress block HTML
- `href` on `<a>` tags
- `rel="noopener"` when `target="_blank"` is used
- `src` and `alt` on `<img>` tags
- Empty paragraph blocks. `<p></p>` and similar blocks are reported as `paragraph ブロックが空です。`.
- Blank lines inside `<p>` in paragraph blocks. These can make Gutenberg move the content to a Custom HTML block.
- Nested HTML tag mistakes such as `<p><strong>text</p>`
- Unclosed HTML tags inside core blocks, such as `<strong>` left open inside `wp:paragraph`
- Dangerous HTML such as `script`, `iframe`, `style`, `onclick`, and `javascript:`
- In non-normal modes, unstable core blocks such as `core/embed`, `core/html`, `core/shortcode`, `core/video`, `core/audio`, `core/file`, `core/gallery`, `core/media-text`, `core/columns`, `core/buttons`, and `core/spacer`
- In non-normal modes, classes found in the CSS audit as hidden or unstable, such as `hidden-post`, `samearea-otheroffice`, `blog-officelist`, `modal`, `swiper`, `visually-hidden`, `screen-reader`, and `sr-only`
- In non-normal modes, inline CSS that restricts display or interaction, such as `display:none`, `visibility:hidden`, `opacity:0`, `pointer-events:none`, `user-select:none`, and `overflow:hidden`
- In non-normal modes, styled `div` frame articles that should be kept as one `wp:html` block. This includes decoration and layout styles such as `border`, `padding`, `background-color`, `max-width`, `border-radius`, `display`, `grid-*`, and `flex-*`.

Temporary office WordPress warning:

- When HTML input contains a styled frame `div`, the converter keeps the whole parent `div` and its children as one Custom HTML block.
- It does not split the inner `p`, `ul`, `ol`, or nested `div` into separate Gutenberg blocks.
- If Gutenberg block comments such as `wp:paragraph` or `wp:list` are found inside a protected frame, only those comments are removed so that the `wp:html` block contains ordinary HTML only.
- Existing `wp:html` input is not wrapped in another `wp:html` block.
- All converted tables use `wp:html`, including plain tables and tables with cell-level or row-level colors, backgrounds, borders, or padding.
- For imported legacy `wp:table` blocks, WP HTML lint still checks `hasFixedLayout` against the `has-fixed-layout` class and warns about row/cell `style`. Newly generated `wp:html` tables are outside that legacy check.
- After saving in office WordPress, keep the saved HTML as a real regression sample if more restrictions appear.

For CSS files, it checks:

- Display-disabling rules such as `display:none`, `visibility:hidden`, `content-visibility:hidden`, `opacity:0`, `width:0`, and `height:0`
- Interaction restrictions such as `pointer-events:none`, `user-select:none`, disabled cursors, and hidden scrollbars
- Layout rules that often break in WordPress or mobile views, such as `overflow:hidden`, `clip`, `clip-path`, `position:fixed`, and very large `z-index`
- External dependencies such as `@import` and `url(https://...)`
- CSS brace problems, including a missing `}`, an extra `}`, and an unclosed `/* ... */` comment, because these can disable later rules

When issues are found, it prints the line number, severity, problem, and fix hint.
Syntax breakage that can corrupt WordPress saves is reported as an error. Restricted-environment display risk is reported as a warning.

In `text_editor`, use `Tools > lintチェック` to highlight issue lines. Hover over a highlighted line to see the warning and fix hint. Markdown editing checks unclosed code fences, links or images missing a closing parenthesis, headings missing the space after `#`, and unpaired inline-code backticks. Legacy PRE-WP files keep their marker linter. Files ending in `.css` are checked with the CSS linter. Files ending in `.wp_html`, `.html`, or `.htm`, and text containing `<!-- wp:`, are checked with the WordPress HTML linter.

To run the real-world lint tester built from an actual article sample:

```powershell
python -m pytest tests/test_wp_html_lint_real_world_tester.py
```

## Example

Input Markdown:

```markdown
# Video Test

This is a paragraph.

https://www.youtube.com/watch?v=dQw4w9WgXcQ
```

Output:

```html
<!-- wp:heading {"level":1} -->
<h1>Video Test</h1>
<!-- /wp:heading -->

<!-- wp:paragraph -->
<p>This is a paragraph.</p>
<!-- /wp:paragraph -->

<!-- wp:embed {"url":"https://www.youtube.com/watch?v=dQw4w9WgXcQ","type":"video","providerNameSlug":"youtube","responsive":true,"className":"wp-embed-aspect-16-9 wp-has-aspect-ratio"} -->
<figure class="wp-block-embed is-type-video is-provider-youtube wp-block-embed-youtube wp-embed-aspect-16-9 wp-has-aspect-ratio">
<div class="wp-block-embed__wrapper">
https://www.youtube.com/watch?v=dQw4w9WgXcQ
</div>
</figure>
<!-- /wp:embed -->
```

## Project Structure

Conversion saves reject source/destination aliases and linked targets. Writes use a temporary sibling file followed by replacement; invalid or oversized dictionaries are reported. See [WC-06](security/WC-06.md) for limits and remaining verification.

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

## Development Policy

The project keeps each responsibility small:

- `main.py` handles file selection, command-line arguments, and saving
- `storage.py` reads source files and writes converted files
- `file_checker.py` checks supported extensions and selects converters
- `gui_maker.py` handles GUI windows and file selection
- `lint.py` checks WordPress block HTML and CSS for common issues
- `converters/` converts each input format
- `blocks/` creates WordPress block HTML
- `dictionaries/` stores conversion rules and patterns

The current goal is a minimal, stable converter rather than a full Markdown or HTML parser.

## Notes

This tool generates HTML intended for the WordPress block editor. For complex HTML, custom themes, or plugin-specific blocks, manual checking in WordPress is recommended.

## License

No license has been selected yet.

## `@@@` role markers in Markdown drafts

External diagram libraries are disabled by default; Mermaid, maps and STL retain source text. To opt in for trusted drafts, set `visual_security.allow_external_scripts` to `true` in `dictionaries/replace_dict/replace_blocks.json`. See [WC-04](security/WC-04.md) for limits and unverified behavior.

Indentation spans inside callouts use `display:inline-block`.
Generated `@@@` callout frames and PRE-WP box/notice/supplement frames also use `display:inline-block`.

Edit the `.md` or `.markdown` draft in Regex-Pad, then convert it with wp-conv. Each marker must occupy its own line. `@@@` inserts a 25px spacer. `@@@TOC` is disabled; use Regex-Pad's table of contents builder. The paired markers `@@@IMPORTANT`, `@@@INFO`, `@@@ADVICE`, `@@@CAUTION`, `@@@WARNING`, and `@@@BOX` end at `@@@END` and create colored Custom HTML callouts. Body text can contain paragraphs, bold text, links, inline code, and fenced code (backticks or tildes). Fenced code inside a callout becomes `<pre><code>`, keeping indentation, tabs, blank lines and a validated language class. In unfenced callout text, lines beginning with spaces or tabs are grouped by indentation width and displayed using `span` with `padding-left`; a leading `&#x20;` or `&#32;` also counts as one space. Unindented text retains paragraph behavior. Use a fence when exact code whitespace matters. An unmatched, nested, empty, or unknown marker, an unclosed fence, or an invalid language name stops conversion with a line number. Markers inside code fences or `:::html` are left untouched. Do not also run the older Regex-Pad `@@@` replacement macro on the same draft.

Standalone `@@@` and other supported wp-conv single-line directives work without blank lines before or after them. The converter isolates each directive before Markdown parsing.

Markdown code fences now use a gray `<div>` frame and escaped `<pre><code>` text inside a Custom HTML block. The frame uses an 18px bold monospace font, a gray background and border, and horizontal scrolling; indentation, tabs, blank lines, and literal SQL `--` remain code. Fences inside an `@@@` callout, a list, or a quote receive the same inner code frame within their existing Custom HTML block. Indented code blocks and standalone one-line inline-code blocks retain their previous output. A closing fence followed by a semicolon is not a valid closing line; the Markdown linter warns at that line. Put the semicolon on the preceding SQL line and write the closing fence alone.

## Cleaner safety (2026-12-31)

`module_cleaner.py` removes only individual files under explicitly allowed runtime,
module, and cache directories, corroborated by before/after installation snapshots.
Drafts, outputs, models, dictionaries, logs, records, and directories are retained.
Links, reparse points (including ancestors), hard links, and files whose size or
modification time changed after installation are excluded.

Run `python module_cleaner.py --dry-run --app-root "portable-app-folder"` first.
Replace `--dry-run` with `--clean` to review the list and type `DELETE`.
`--yes` skips the prompt but keeps validation. Incomplete legacy records are refused;
do not fabricate missing records to enable deletion.

The installer records integer `mtime_ns` values and the cleaner compares them
without rounding. Same-size edits within one second are retained when the file
timestamp differs. Missing precision in either the post-install record or diff
keeps that file; never infer old timestamps from the current file or display text.

This reduces accidental deletion; writable local manifests are not proof against
an attacker who can alter all records. A narrow check/unlink race remains.
Native Windows junction behavior and packaged EXEs have not been tested.

## Initial folder for Open (config.json)

Close the app, then add or update `"default_open_folder": "D:/oka-lab"` in `config.json` beside the EXE. Preserve all other settings. Use `/` or escaped backslashes in JSON. Restart the app to apply the setting. This affects Open dialogs, including wp-conv's built-in editor; Save As and startup document restoration retain their existing behavior.

An omitted or empty value, a missing directory, or a file path keeps the dialog's normal default. Relative paths are resolved against the config file's folder. Source runs read the project-root config; frozen apps read beside the executable. `config.example.json` documents the key. wp-conv does not create or overwrite this file. After building, check the config beside the EXE you actually start: release builds may regenerate standard settings. Merge the key into an existing Regex-Pad config rather than replacing its other settings.

Build scripts bundle and verify `config.example.json`, then place standard `config.json` beside the EXE when no previous config exists. An existing config is backed up under `dist/config-backups/` and preserved byte for byte across a rebuild. A developer's project-root config is not used as the distribution default. The running application does not create or overwrite config files.
