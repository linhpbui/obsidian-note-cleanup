import os
import glob
import re
import datetime

# ==========================================
# CONFIGURATION
# ==========================================
TARGET_DIRECTORY = "./test"
EXTRACT_OUTPUT_FILE = "extracted_learnings.md"

# YAML Formatting Rules
# 1. ALWAYS List format (e.g., key:\n - value)
FIXED_LIST_KEYS = {'person', 'place', 'tags', 'wins', 'losses'}

# 2. ALWAYS Inline format (e.g., key: value)
FIXED_INLINE_KEYS = {'music', 'year', 'month', 'date', 'weekday'}

# 3. Keys to IGNORE (Do not move to YAML, leave in body or delete)
KEYS_TO_IGNORE = {'headings'} 

# 4. Keys to DELETE if found empty or specific unwanted keys
KEYS_TO_DELETE = {
    "journal", "youtube", "tiktok", "ig", "reddit", "fb", 
    "latitude", "longitude", "altitude"
}

# Global cache to remember user choices during a batch run
# Format: {'key_name': 'list' OR 'inline'}
user_formatting_prefs = {}

# ==========================================
# HELPER FUNCTIONS
# ==========================================

def get_files():
    """Returns a list of .md files in the target directory."""
    pattern = os.path.join(TARGET_DIRECTORY, "*.md")
    return glob.glob(pattern)

def clean_whitespace(content):
    """
    Post-process: Collapse 3+ newlines into 2 (one empty line visually).
    Trims trailing whitespace from lines.
    """
    # 1. Trim trailing spaces on each line
    lines = [line.rstrip() for line in content.splitlines()]
    content = "\n".join(lines)
    
    # 2. Collapse excessive newlines
    content = re.sub(r'\n{3,}', '\n\n', content)
    
    # 3. Ensure single newline at end of file
    return content.strip() + "\n"

def parse_file(filepath):
    """
    Separates Frontmatter from Body.
    Returns: (frontmatter_list, body_string, has_frontmatter)
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        lines = f.readlines()

    if len(lines) > 0 and lines[0].strip() == "---":
        try:
            # Find the second '---'
            end_idx = next(i for i, line in enumerate(lines[1:], 1) if line.strip() == "---")
            frontmatter = lines[:end_idx+1]
            body = "".join(lines[end_idx+1:])
            return frontmatter, body, True
        except StopIteration:
            return [], "".join(lines), False
    else:
        return [], "".join(lines), False

def save_file(filepath, frontmatter, body):
    """Reconstructs and saves the file with whitespace cleaning."""
    # Ensure frontmatter is wrapped correctly
    if frontmatter:
        if frontmatter[0].strip() != "---": frontmatter.insert(0, "---\n")
        if frontmatter[-1].strip() != "---": frontmatter.append("---\n")
        
        raw_content = "".join(frontmatter) + "\n" + body
    else:
        raw_content = body

    final_content = clean_whitespace(raw_content)

    with open(filepath, 'w', encoding='utf-8') as f:
        f.write(final_content)

# ==========================================
# CORE OPERATIONS
# ==========================================

def op_sanitize_keys():
    """
    Removes empty keys, zero values, and specific unwanted metadata keys.
    """
    print("\n--- Running Sanitization ---")
    files = get_files()
    count = 0

    # Regex for "key: " (empty) or "key: 0"
    empty_pattern = re.compile(r"^\s*[\w\-\s]+:\s*$")
    zero_pattern = re.compile(r"^\s*[\w\-\s]+:\s*0\s*$")

    for fp in files:
        with open(fp, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        new_lines = []
        modified = False

        for line in lines:
            s_line = line.strip()
            
            # Check 1: Unwanted prefixes
            if any(s_line.startswith(k + ":") for k in KEYS_TO_DELETE):
                modified = True
                continue
            
            # Check 2: Empty keys (Excluding headings which might look empty)
            if empty_pattern.match(line) and "headings:" not in line:
                modified = True
                continue

            # Check 3: Zero values
            if zero_pattern.match(line):
                modified = True
                continue

            new_lines.append(line)

        if modified:
            # We treat the whole thing as body here for simple sanitization
            save_file(fp, [], "".join(new_lines))
            count += 1
            print(f"Sanitized: {os.path.basename(fp)}")

    print(f"Sanitization complete. Modified {count} files.")

def op_add_dates():
    """
    Ensures year, month, date, and weekday exist in YAML based on filename.
    Matches YYYY-MM-DD.md
    """
    print("\n--- Checking Dates ---")
    files = get_files()
    count = 0

    for fp in files:
        filename = os.path.basename(fp)
        match = re.match(r"^(\d{4})-(\d{2})-(\d{2})\.md$", filename)
        if not match:
            continue

        year, month, date = match.groups()
        dt_obj = datetime.date(int(year), int(month), int(date))
        weekday = dt_obj.strftime("%a")

        fm, body, has_fm = parse_file(fp)
        
        # If no frontmatter, create it
        if not has_fm:
            fm = ["---\n", "---\n"]

        # Check existing keys
        fm_str = "".join(fm)
        new_fm = fm[:-1] # Remove closing '---' temporarily

        added = False
        
        if f"year: {year}" not in fm_str:
            new_fm.append(f"year: {year}\n")
            added = True
        if f"month: {month}" not in fm_str:
            new_fm.append(f"month: {month}\n")
            added = True
        if f"date: {date}" not in fm_str:
            new_fm.append(f"date: {date}\n")
            added = True
        if "weekday:" not in fm_str:
            new_fm.append(f"weekday: {weekday}\n")
            added = True

        new_fm.append("---\n") # Add closing back

        if added:
            save_file(fp, new_fm, body)
            count += 1
            print(f"Added dates to: {filename}")

    print(f"Date check complete. Updated {count} files.")

def op_move_metadata():
    """
    Scans body for `key:: value` or `(key:: value)`.
    Moves them to YAML.
    Handles user preference for List vs Inline.
    Auto-converts existing inline keys to lists if a second value is added.
    """
    print("\n--- Moving Metadata to YAML ---")
    files = get_files()
    
    inline_regex = re.compile(r"^\s*([a-zA-Z0-9\-\_]+)::\s*(.*)")
    paren_regex = re.compile(r"\(([a-zA-Z0-9\-\_]+)::\s*([^)]+)\)")

    for fp in files:
        fm, body, has_fm = parse_file(fp)
        if not has_fm:
            fm = ["---\n", "---\n"]
        
        # 1. Extract Parenthetical Metadata
        found_paren = paren_regex.findall(body)
        if found_paren:
            body = paren_regex.sub(r"\2", body)

        # 2. Extract Line-Start Metadata
        lines = body.splitlines(keepends=True)
        new_body_lines = []
        extracted_data = []

        for line in lines:
            match = inline_regex.match(line)
            if match:
                k, v = match.group(1), match.group(2)
                if k not in KEYS_TO_IGNORE:
                    extracted_data.append((k, v.strip()))
                else:
                    new_body_lines.append(line)
            else:
                new_body_lines.append(line)
        
        extracted_data.extend([(k, v.strip()) for k, v in found_paren])

        if not extracted_data:
            continue

        # 3. Process Extraction into Frontmatter
        for key, value in extracted_data:
            key = key.lower()
            
            # --- Determine Format Preference ---
            fmt_type = "inline"
            if key in FIXED_LIST_KEYS:
                fmt_type = "list"
            elif key in FIXED_INLINE_KEYS:
                fmt_type = "inline"
            elif key in user_formatting_prefs:
                fmt_type = user_formatting_prefs[key]
            else:
                print(f"\n[?] Found new key: '{key}' (Value: {value}) in {os.path.basename(fp)}")
                choice = input("    Should this be a List or Inline? (l/i): ").lower()
                fmt_type = "list" if choice.startswith('l') else "inline"
                user_formatting_prefs[key] = fmt_type

            # --- Insert Logic ---
            key_regex = re.compile(r"^" + re.escape(key) + r":", re.IGNORECASE)
            key_found_idx = -1
            
            # Find existing key index
            for i, line in enumerate(fm):
                if key_regex.match(line):
                    key_found_idx = i
                    break
            
            if fmt_type == "list":
                if key_found_idx != -1:
                    # Key exists. Check if it is currently inline.
                    current_line = fm[key_found_idx]
                    parts = current_line.split(":", 1)
                    existing_val = parts[1].strip()

                    # CONVERSION LOGIC: If inline value exists, convert to bullet first
                    if existing_val:
                        fm[key_found_idx] = f"{key}:\n" # Wipe the inline value
                        fm.insert(key_found_idx + 1, f"- {existing_val}\n")
                    
                    # Now append the NEW value (avoiding duplicates)
                    already_exists = False
                    j = key_found_idx + 1
                    while j < len(fm) and fm[j].strip().startswith("-"):
                        if value in fm[j]:
                            already_exists = True
                        j += 1
                    
                    if not already_exists:
                        fm.insert(j, f"- {value}\n")

                else:
                    # Key does not exist, create new block at bottom
                    insert_idx = len(fm) - 1
                    fm.insert(insert_idx, f"{key}:\n")
                    fm.insert(insert_idx + 1, f"- {value}\n")
            
            else: # Inline Preference
                if key_found_idx != -1:
                    # Overwrite existing inline
                    fm[key_found_idx] = f"{key}: {value}\n"
                else:
                    insert_idx = len(fm) - 1
                    fm.insert(insert_idx, f"{key}: {value}\n")

        save_file(fp, fm, "".join(new_body_lines))
        print(f"Moved metadata in: {os.path.basename(fp)}")


def op_extract_learned():
    """
    Extracts '## til' or '## what i learned today' sections.
    Moves content to EXTRACT_OUTPUT_FILE.
    Removes section from original file.
    """
    print(f"\n--- Extracting Learnings to {EXTRACT_OUTPUT_FILE} ---")
    files = get_files()
    
    # Matches ## til OR ## what i learned today
    # Captures content until next header (#) or end of string
    header_regex = re.compile(
        r'(?i)^##\s+(til|what i learned today)\s*\n(.*?)(?=\n#|\Z)', 
        re.MULTILINE | re.DOTALL
    )

    extracted_entries = []
    
    for fp in files:
        with open(fp, 'r', encoding='utf-8') as f:
            content = f.read()
            
        match = header_regex.search(content)
        if match:
            raw_content = match.group(2).strip()
            if not raw_content:
                continue

            # Prepare entry for master file
            file_link = os.path.splitext(os.path.basename(fp))[0]
            entry = f"## [[{file_link}]]\n{raw_content}\n"
            extracted_entries.append(entry)

            # Remove from original file
            # Replace the whole match with empty string
            new_content = content[:match.start()] + content[match.end():]
            
            # Use our save helper to clean whitespace
            # We need to split fm/body manually here since we worked on full string
            if new_content.startswith("---"):
                try:
                    end_idx = new_content.index("---\n", 4)
                    fm_lines = [l + "\n" for l in new_content[:end_idx+4].splitlines()]
                    body_str = new_content[end_idx+4:]
                    save_file(fp, fm_lines, body_str)
                except:
                     save_file(fp, [], new_content)
            else:
                save_file(fp, [], new_content)
                
            print(f"Extracted from: {file_link}")

    if extracted_entries:
        mode = 'a' if os.path.exists(EXTRACT_OUTPUT_FILE) else 'w'
        with open(EXTRACT_OUTPUT_FILE, mode, encoding='utf-8') as f:
            f.write("\n".join(extracted_entries) + "\n")
        print("Extraction saved.")
    else:
        print("No sections found to extract.")


# ==========================================
# MASTER MENU
# ==========================================

def main():
    while True:
        print("\n==================================")
        print(f"MD NOTE MASTER UTILITY | Dir: {TARGET_DIRECTORY}")
        print("==================================")
        print("1. Sanitize (Remove empty keys, whitespace trails, unwanted metadata)")
        print("2. Fix Dates (Add year/month/day/weekday to YAML)")
        print("3. Move Metadata to YAML (Convert key:: value -> YAML)")
        print("4. Extract 'TIL/Learned' (Move sections to master file)")
        print("9. Run ALL (Sequential)")
        print("0. Exit")
        
        choice = input("\nSelect Option: ")

        if choice == '1':
            op_sanitize_keys()
        elif choice == '2':
            op_add_dates()
        elif choice == '3':
            op_move_metadata()
        elif choice == '4':
            op_extract_learned()
        elif choice == '9':
            op_sanitize_keys()
            op_add_dates()
            op_move_metadata()
            op_extract_learned()
            op_sanitize_keys() # Final polish
        elif choice == '0':
            print("Exiting.")
            break
        else:
            print("Invalid option.")

if __name__ == "__main__":
    if not os.path.exists(TARGET_DIRECTORY):
        print(f"Error: Directory '{TARGET_DIRECTORY}' not found.")
    else:
        main()