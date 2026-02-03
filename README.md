# Obsidian Note Clean-Up Utility
A Python utility to batch-process, sanitize, and organize Markdown notes in an Obsidian vault. This script consolidates scattered formatting tasks—like fixing YAML dates, moving inline metadata to frontmatter, and extracting "What I Learned" sections—into a single, interactive menu.

## Features

This script operates on a target directory of `.md` files and offers the following tools:

1.  **Sanitize & Polish:**
    * Removes "white trails" (excessive empty lines) from files.
    * Deletes specific unwanted metadata keys (configurable).
    * Removes empty keys or keys with `0` values to keep your YAML clean.
2.  **Fix Dates:**
    * Scans filenames in `YYYY-MM-DD.md` format.
    * Auto-populates `year`, `month`, `date`, and `weekday` in the YAML frontmatter if they are missing.
3.  **Move Inline Metadata:**
    * Scans note bodies for `key:: value` or `(key:: value)`.
    * Moves them to the YAML frontmatter.
    * **Smart Conversion:** If a key exists as an inline value (e.g., `wins: one`), adding a second value automatically converts the key into a list format to prevent data loss.
    * **Interactive Mode:** Asks you once per session if a new, unknown key should be formatted as a List or Inline value.
4.  **Extract Learnings:**
    * Finds `## til` or `## what i learned today` sections.
    * Moves the content to a master file (`extracted_learnings.md`) and removes it from the daily note to reduce clutter.

## Prerequisites

* **Python 3.x** installed on your machine.
* No external dependencies required (uses standard libraries: `os`, `re`, `glob`, `datetime`).

## Setup & Configuration

### 1. Placement
Place the script file (e.g., `tidy_notes.py`) in the **parent folder** of your notes.
* Example structure:
    ```text
    MyVault/
    ├── tidy_notes.py       <-- Place script here
    ├── note/               <-- Your target folder of md files
    │   ├── 2025-01-01.md
    │   └── ...
    ```

### 2. Customization (Crucial Step!)
Open the script in any text editor (Notepad, VS Code, TextEdit) and look for the **Configuration Section** at the top. Modify these variables to fit your vault:

```python
# ==========================================
# CONFIGURATION
# ==========================================

# The folder containing your markdown files.
# Use "./" if the script is INSIDE the folder, or "./Foldername" if outside.
TARGET_DIRECTORY = "./note"

# The file where extracted 'TIL' sections will be saved.
EXTRACT_OUTPUT_FILE = "extracted_learnings.md"

# Keys that should ALWAYS be bulleted lists in YAML.
# Example: person: \n - Alice
FIXED_LIST_KEYS = {'person', 'place', 'tags', 'wins', 'losses'}

# Keys that should ALWAYS be single line values.
# Example: music: lofi beats
FIXED_INLINE_KEYS = {'music', 'year', 'month', 'date', 'weekday'}

# Keys found in the body that you want to ignore (do not move to YAML).
KEYS_TO_IGNORE = {'headings'} 

# Keys to strictly DELETE if found (privacy or cleanup).
KEYS_TO_DELETE = {
    "journal", "youtube", "tiktok", "latitude", "longitude"
}
```

## How to Use
Open your terminal or command prompt.

Navigate to the folder containing the script.

Run the script:

```bash
python tidy_notes.py
```

You will see the Master Menu:

```Plaintext
==================================
MD NOTE MASTER UTILITY | Dir: ./note
==================================
1. Sanitize (Remove empty keys, whitespace trails, unwanted metadata)
2. Fix Dates (Add year/month/day/weekday to YAML)
3. Move Metadata to YAML (Convert key:: value -> YAML)
4. Extract 'TIL/Learned' (Move sections to master file)
9. Run ALL (Sequential)
0. Exit
Select Option 9 to run a full clean-up pass, or select individual options to test specific features.
```

## Safety & Backups
⚠️ WARNING: This script modifies your files in bulk.

Always backup your vault (or duplicate the target folder) before running this script for the first time.

The script attempts to handle edge cases (like existing YAML separators), but regex parsing on Markdown can vary depending on your specific writing style.

Logic Details
List vs. Inline Conflict: If you have key: value (inline) in your YAML, and the script tries to add a new value to that same key using the List setting, the script will automatically convert the existing inline value into a bullet point first, then append the new value.

Whitespace: After every edit, the script runs a "Post-Process" cleaner that ensures files don't end up with huge gaps of empty lines (collapsing 3+ newlines into 2).
