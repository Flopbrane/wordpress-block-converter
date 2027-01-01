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

## Initial folder for Open (config.json)

Close the app, then add or update `"default_open_folder": "D:/oka-lab"` in `config.json` beside the EXE. Preserve all other settings. Use `/` or escaped backslashes in JSON. Restart the app to apply the setting. This affects Open dialogs, including wp-conv's built-in editor; Save As and startup document restoration retain their existing behavior.

An omitted or empty value, a missing directory, or a file path keeps the dialog's normal default. Relative paths are resolved against the config file's folder. Source runs read the project-root config; frozen apps read beside the executable. `config.example.json` documents the key. wp-conv does not create or overwrite this file. After building, check the config beside the EXE you actually start: release builds may regenerate standard settings. Merge the key into an existing Regex-Pad config rather than replacing its other settings.

Build scripts bundle and verify `config.example.json`, then place standard `config.json` beside the EXE when no previous config exists. An existing config is backed up under `dist/config-backups/` and preserved byte for byte across a rebuild. A developer's project-root config is not used as the distribution default. The running application does not create or overwrite config files.
