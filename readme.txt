wp-converter portable package
=============================

Generated Markdown/CSV/JSON tables use a width-constrained Custom HTML table with wrapping cells and inline styling. Imported HTML table styles are preserved.
Generated tables size to their content. Headers are bold and centered, body cells are left-aligned; both are vertically centered with 5px vertical and 10px horizontal padding. Explicit column alignment takes precedence.
Markdown syntax is parsed by bundled markdown-it-py; the EXE does not require a separate Python package installation.

Purpose:
wp-converter converts plain text, Markdown, and HTML into WordPress Gutenberg-compatible HTML.
Legacy .doc files require a separately installed LibreOffice. If it is missing, the editor offers the official download page. LibreOffice is not bundled.
Existing WordPress list, table, and styled group frames are migrated to Custom HTML. Malformed blocks and frames with dynamic child blocks remain unchanged for review.
In Markdown, fenced code inside an @@@INFO or other @@@ callout keeps its indentation
and is emitted as escaped pre/code HTML. Close the fence before @@@END.
Unfenced callout lines with leading spaces or tabs use grouped HTML spans for indentation.

How to start:
Run wp-converter.exe in this folder.

GUI usage:
Select multiple source files with Ctrl or Shift. The save dialog's
"全てのファイルをこのフォルダに保存する" checkbox saves the remaining selected files
in the same folder using default names. Existing names receive numeric suffixes.
The completion dialog can open the folder, convert the next file, or exit.

Portable runtime policy:
This package is designed to keep runtime files inside this application folder when possible.
Python modules should be installed into runtime/venv by module_installer.py.
Caches and temporary files should be placed under cache/, data/, logs/, and install_records/.

Cleaner:
Use module_cleaner.exe before deleting this folder.

Recommended removal order:
1. Close wp-converter.exe.
2. Run module_cleaner.exe --scan.
3. Run module_cleaner.exe --dry-run.
4. If the listed candidates are safe, run module_cleaner.exe --clean.
5. Delete the whole wp-converter folder manually.

Do not delete:
- Existing Python installations outside this folder.
- Existing virtual environments outside this folder.
- Shared AI models or shared caches outside this folder.

License:
See LICENSE.txt.
