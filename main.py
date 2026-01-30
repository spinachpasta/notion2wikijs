import os
import re
import shutil
import urllib.parse
from pathlib import Path

# ================= CONFIGURATION =================
SOURCE_DIR = './notion_export'  # Folder containing unzipped Notion export
OUTPUT_DIR = './wikijs_content' # Folder where cleaned files will go
# =================================================

def clean_name(name):
    # Removes the Notion ID (32 hex chars) from the end of filenames/folders.
    # Replaces spaces with hyphens.
    # Example: "Meeting Notes 1a2b3c... .md" -> "Meeting-Notes.md"

    # Pattern: space + 32 hex chars + optional extension
    match = re.match(r"^(.*?)(\s[a-f0-9]{32})?(\.[^.]+)?$", name)
    if match:
        base = match.group(1).strip()
        ext = match.group(3) if match.group(3) else ""
        # Replace spaces with hyphens
        base = base.replace(" ", "-")
        return f"{base}{ext}"
    return name

def build_path_map(src_root):
    # Walks the source directory to create a mapping of:
    # { original_relative_path : cleaned_relative_path }

    path_map = {}
    
    for root, dirs, files in os.walk(src_root):
        rel_root = os.path.relpath(root, src_root)
        
        # Calculate cleaned path for the current directory
        # We must split and clean every part of the path
        if rel_root == ".":
            clean_rel_root = "."
        else:
            parts = Path(rel_root).parts
            clean_parts = [clean_name(p) for p in parts]
            clean_rel_root = os.path.join(*clean_parts)

        # Map directories (for link resolution)
        path_map[rel_root] = clean_rel_root

        # Map files
        for filename in files:
            original_path = os.path.join(rel_root, filename)
            clean_filename = clean_name(filename)
            clean_path = os.path.join(clean_rel_root, clean_filename)
            path_map[original_path] = clean_path
            
    return path_map

def process_markdown_links(content, current_original_dir, path_map):
    # Finds Markdown links/images, resolves them using path_map, 
    # and replaces them with cleaned relative paths.
    
    def replace_link(match):
        text = match.group(1)
        target = match.group(2)
        
        # 1. Decode URL (Notion exports often use %20 for spaces)
        target_decoded = urllib.parse.unquote(target)
        
        # 2. Handle absolute links (http/https) - ignore them
        if target_decoded.startswith(('http://', 'https://', 'mailto:')):
            return match.group(0)

        # 3. Resolve relative path
        # Notion links are relative to the file.
        # We construct the full original path of the target.
        try:
            target_full_path = os.path.normpath(os.path.join(current_original_dir, target_decoded))
        except TypeError:
            return match.group(0)

        # 4. Lookup in map
        # We need to find the equivalent key in path_map.
        # Note: target_full_path might not be exact if Notion shortened it or OS separators differ,
        # but usually os.path.join handles separators.
        
        # If exact match fails, try looking up the map
        if target_full_path in path_map:
            cleaned_target_path = path_map[target_full_path]
        else:
            # If not found (e.g., link to a missing file), keep original
            print(f"Warning: Could not resolve link '{target}'")
            return match.group(0)

        # 5. Calculate new relative link
        # We know the NEW location of the current file matches 'current_original_dir' in the map
        cleaned_current_dir = path_map[current_original_dir]
        
        new_rel_link = os.path.relpath(cleaned_target_path, cleaned_current_dir)
        
        # Ensure forward slashes for Markdown standard
        new_rel_link = new_rel_link.replace('\\', '/')
        
        # URL Encode the result
        new_rel_link_encoded = urllib.parse.quote(new_rel_link)
        
        return f"[{text}]({new_rel_link_encoded})"

    # Regex for Markdown links: [text](url) and images ![text](url)
    # This regex handles standard links.
    return re.sub(r'\[([^\]]*)\]\(([^)]+)\)', replace_link, content)

def migrate():
    if not os.path.exists(SOURCE_DIR):
        print(f"Error: Source directory '{SOURCE_DIR}' not found.")
        return

    if os.path.exists(OUTPUT_DIR):
        shutil.rmtree(OUTPUT_DIR)
    os.makedirs(OUTPUT_DIR)

    print("Building path mapping...")
    path_map = build_path_map(SOURCE_DIR)
    
    print("Processing files...")
    for original_path, clean_path in path_map.items():
        # Skip if it's just the root dot
        if original_path == "." or clean_path == ".":
            continue

        src_file_abs = os.path.join(SOURCE_DIR, original_path)
        dst_file_abs = os.path.join(OUTPUT_DIR, clean_path)
        
        # Ensure destination directory exists
        os.makedirs(os.path.dirname(dst_file_abs), exist_ok=True)

        # If directory, nothing to copy (dirs created above), just continue
        if os.path.isdir(src_file_abs):
            continue

        # If Markdown file, process content
        if src_file_abs.lower().endswith('.md'):
            try:
                with open(src_file_abs, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                # Fix links
                original_dir = os.path.dirname(original_path)
                new_content = process_markdown_links(content, original_dir, path_map)
                
                with open(dst_file_abs, 'w', encoding='utf-8') as f:
                    f.write(new_content)
                    
            except Exception as e:
                print(f"Error processing {src_file_abs}: {e}")
        else:
            # Binary file (image, pdf, etc) - Copy as is
            shutil.copy2(src_file_abs, dst_file_abs)

    print(f"Migration complete! Cleaned files are in '{OUTPUT_DIR}'")

if __name__ == "__main__":
    migrate()