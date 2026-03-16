
import os
import shutil
import send2trash
from datetime import datetime
from pathlib import Path
from mcp.server.fastmcp import FastMCP
mcp = FastMCP("File Manager")
ALLOWED_BASE = Path(r"C:\Users\mpraw\OneDrive\Documents")
def is_safe_path(path: Path) -> bool:
    
    try:
        path.resolve().relative_to(ALLOWED_BASE.resolve())
        return True
    except ValueError:
        return False


def safe_path(raw_path: str) -> Path:
    
    p = Path(raw_path)

    if not p.is_absolute():
        p = ALLOWED_BASE / p

    if not is_safe_path(p):
        raise PermissionError(
            f"❌ Access denied. Only paths inside '{ALLOWED_BASE}' are allowed."
        )
    return p


@mcp.tool()
def list_files(folder_path: str = "") -> str:
    
    try:
        folder = safe_path(folder_path) if folder_path else ALLOWED_BASE

        if not folder.exists():
            return f"❌ Folder not found: {folder}"
        if not folder.is_dir():
            return f"❌ '{folder}' is not a folder."

        items = sorted(folder.iterdir())
        if not items:
            return f"📂 Folder is empty: {folder}"

        lines = [f"📂 Contents of: {folder}\n"]
        for item in items:
            icon = "📁" if item.is_dir() else "📄"
            size = ""
            if item.is_file():
                size = f"  ({item.stat().st_size:,} bytes)"
            lines.append(f"  {icon} {item.name}{size}")

        return "\n".join(lines)

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error listing files: {e}"


@mcp.tool()
def search_files(folder_path: str, keyword: str) -> str:
    
    try:
        folder = safe_path(folder_path)

        if not folder.exists():
            return f"❌ Folder not found: {folder}"

        results = [
            p for p in folder.rglob("*")
            if keyword.lower() in p.name.lower() and p.is_file()
        ]

        if not results:
            return f"🔍 No files found matching '{keyword}' in {folder}"

        lines = [f"🔍 Found {len(results)} file(s) matching '{keyword}':\n"]
        for r in results:
            lines.append(f"  📄 {r}")
        return "\n".join(lines)

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error searching files: {e}"


@mcp.tool()
def search_by_extension(folder_path: str, extension: str) -> str:

    try:
        folder = safe_path(folder_path)
        ext = extension.lstrip(".").lower()

        results = list(folder.rglob(f"*.{ext}"))

        if not results:
            return f"🔍 No .{ext} files found in {folder}"

        lines = [f"🔍 Found {len(results)} .{ext} file(s):\n"]
        for r in results:
            size = r.stat().st_size
            lines.append(f"  📄 {r}  ({size:,} bytes)")
        return "\n".join(lines)

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error searching by extension: {e}"


@mcp.tool()
def get_file_info(file_path: str) -> str:
   
    try:
        p = safe_path(file_path)

        if not p.exists():
            return f"❌ File not found: {p}"

        stat = p.stat()
        created  = datetime.fromtimestamp(stat.st_ctime).strftime("%Y-%m-%d %H:%M:%S")
        modified = datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M:%S")

        return (
            f"📄 File Info: {p.name}\n"
            f"  📍 Path     : {p}\n"
            f"  📦 Size     : {stat.st_size:,} bytes\n"
            f"  🗂️  Type     : {p.suffix or 'No extension'}\n"
            f"  🕒 Created  : {created}\n"
            f"  ✏️  Modified : {modified}\n"
            f"  📁 Is Folder: {p.is_dir()}"
        )

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error getting file info: {e}"


# ──────────────────────────────────────────────
# Tool 5: Read File
# ──────────────────────────────────────────────

@mcp.tool()
def read_file(file_path: str, max_chars: int = 5000) -> str:

    try:
        p = safe_path(file_path)

        if not p.exists():
            return f"❌ File not found: {p}"
        if not p.is_file():
            return f"❌ '{p}' is not a file."

        # Guard: skip binary/non-text files
        binary_extensions = {".exe", ".dll", ".zip", ".png", ".jpg", ".mp4", ".pdf"}
        if p.suffix.lower() in binary_extensions:
            return f"⚠️ Cannot read binary file: {p.suffix} files are not plain text."

        content = p.read_text(encoding="utf-8", errors="replace")

        if len(content) > max_chars:
            return content[:max_chars] + f"\n\n... [Truncated. File has {len(content):,} chars total]"

        return f"📄 Contents of {p.name}:\n\n{content}"

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error reading file: {e}"



@mcp.tool()
def write_file(file_path: str, content: str, overwrite: bool = False) -> str:
   
    try:
        p = safe_path(file_path)

        if p.exists() and not overwrite:
            return (
                f"⚠️ File already exists: {p}\n"
                f"Set overwrite=True to replace it."
            )

        # Create parent directories if they don't exist
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")

        return f"✅ File saved: {p}  ({len(content):,} characters written)"

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error writing file: {e}"


# ──────────────────────────────────────────────
# Tool 7: Delete File (moves to Recycle Bin)
# ──────────────────────────────────────────────

@mcp.tool()
def delete_file(file_path: str, permanent: bool = False) -> str:
   
    try:
        p = safe_path(file_path)

        if not p.exists():
            return f"❌ File not found: {p}"
        if p.is_dir():
            return f"⚠️ '{p.name}' is a folder. Use delete_folder tool instead."

        if permanent:
            p.unlink()
            return f"🗑️ Permanently deleted: {p}"
        else:
            send2trash.send2trash(str(p))
            return f"♻️ Moved to Recycle Bin: {p.name}  (you can restore it from Recycle Bin)"

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error deleting file: {e}"


# ──────────────────────────────────────────────
# Tool 8: Rename File
# ──────────────────────────────────────────────

@mcp.tool()
def rename_file(file_path: str, new_name: str) -> str:
   
    try:
        p = safe_path(file_path)

        if not p.exists():
            return f"❌ File not found: {p}"

        new_path = p.parent / new_name

        if new_path.exists():
            return f"⚠️ A file named '{new_name}' already exists in {p.parent}"

        p.rename(new_path)
        return f"✅ Renamed: '{p.name}' → '{new_name}'"

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error renaming file: {e}"


# ──────────────────────────────────────────────
# Tool 9: Move File
# ──────────────────────────────────────────────

@mcp.tool()
def move_file(source_path: str, destination_path: str) -> str:
 
    try:
        src  = safe_path(source_path)
        dest = safe_path(destination_path)

        if not src.exists():
            return f"❌ Source not found: {src}"

        # If destination is a folder, move file into it
        if dest.is_dir():
            dest = dest / src.name

        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dest))
        return f"✅ Moved: '{src.name}' → {dest}"

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error moving file: {e}"


# ──────────────────────────────────────────────
# Tool 10: Copy File
# ──────────────────────────────────────────────

@mcp.tool()
def copy_file(source_path: str, destination_path: str) -> str:
   
    try:
        src  = safe_path(source_path)
        dest = safe_path(destination_path)

        if not src.exists():
            return f"❌ Source not found: {src}"
        if src.is_dir():
            return "⚠️ Copying entire folders is not supported. Please copy individual files."

        if dest.is_dir():
            dest = dest / src.name

        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(str(src), str(dest))
        return f"✅ Copied: '{src.name}' → {dest}"

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error copying file: {e}"


# ──────────────────────────────────────────────
# Tool 11: Create Folder
# ──────────────────────────────────────────────

@mcp.tool()
def create_folder(folder_path: str) -> str:

    try:
        p = safe_path(folder_path)

        if p.exists():
            return f"⚠️ Folder already exists: {p}"

        p.mkdir(parents=True, exist_ok=True)
        return f"✅ Folder created: {p}"

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error creating folder: {e}"


# ──────────────────────────────────────────────
# Tool 12: Get Recent Files
# ──────────────────────────────────────────────

@mcp.tool()
def get_recent_files(folder_path: str = "", count: int = 10) -> str:

    try:
        folder = safe_path(folder_path) if folder_path else ALLOWED_BASE

        if not folder.exists():
            return f"❌ Folder not found: {folder}"

        files = [p for p in folder.rglob("*") if p.is_file()]

        if not files:
            return "📂 No files found."

        # Sort by modification time, newest first
        files.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        recent = files[:count]

        lines = [f"🕒 {len(recent)} Most Recent Files in {folder}:\n"]
        for f in recent:
            modified = datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d %H:%M")
            lines.append(f"  📄 {f.name}  [{modified}]")
            lines.append(f"     {f.parent}")
        return "\n".join(lines)

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error getting recent files: {e}"


# ──────────────────────────────────────────────
# Tool 13: Directory Tree
# ──────────────────────────────────────────────

@mcp.tool()
def get_directory_tree(folder_path: str = "", depth: int = 2) -> str:
   
    try:
        folder = safe_path(folder_path) if folder_path else ALLOWED_BASE
        depth  = min(depth, 4)  # Cap depth to avoid huge output

        if not folder.exists():
            return f"❌ Folder not found: {folder}"

        lines = [f"📂 {folder.name}"]

        def walk(path: Path, current_depth: int, prefix: str):
            if current_depth > depth:
                return
            items = sorted(path.iterdir())
            for i, item in enumerate(items):
                connector = "└── " if i == len(items) - 1 else "├── "
                icon = "📁" if item.is_dir() else "📄"
                lines.append(f"{prefix}{connector}{icon} {item.name}")
                if item.is_dir():
                    extension = "    " if i == len(items) - 1 else "│   "
                    walk(item, current_depth + 1, prefix + extension)

        walk(folder, 1, "")
        return "\n".join(lines)

    except PermissionError as e:
        return str(e)
    except Exception as e:
        return f"❌ Error building tree: {e}"



if __name__ == "__main__":
    print("🚀 File Manager MCP Server starting...")
    print(f"📂 Allowed base path: {ALLOWED_BASE}")
    print("✅ Server ready. Connect via Cursor MCP settings.\n")
    mcp.run()