# Notion to Wiki.js Converter

This script processes a Notion Markdown export to make it compatible with Wiki.js. It specifically addresses:
1.  **Filename Cleaning**: Removes the 32-character ID hash appended by Notion to filenames and folders (e.g., `Meeting Notes 8a2b... .md` -> `Meeting Notes.md`).
2.  **Link Resolution**: Updates internal Markdown links to match the cleaned filenames.
3.  **Path Consistency**: Ensures file paths are correctly mapped and encoded for Wiki.js.

## Setup

1.  **Prerequisites**: Python 3.x
2.  **Dependencies**: This script uses only the standard library.
3.  **Environment**: At the root of the repository, run:
    ```bash
    pipenv install
    ```

## Usage

1.  Export your Notion page/workspace as **Markdown & CSV**. Unzip the export.
2.  Place the unzipped contents into the `notion_export` directory in this project root.
3.  Run the script:
    ```bash
    pipenv run python main.py
    ```
    Or just:
    ```bash
    python main.py
    ```
4.  The cleaned content will be generated in the `wikijs_content` directory, ready to be pushed to your Wiki.js git storage or uploaded.

## Project Structure

- `main.py`: The core processing script.
- `notion_export/`: Place your raw Notion export here.
- `wikijs_content/`: The destination for cleaned files (auto-generated).
