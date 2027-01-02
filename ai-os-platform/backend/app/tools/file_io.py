"""File I/O tools — read and write files with path validation."""

import os

# Allowed directories for file operations
ALLOWED_DIRS = ["/home/user", "/tmp"]

def _validate_path(path: str) -> tuple:
    """Validate that a file path is within allowed directories."""
    abs_path = os.path.abspath(path)
    for allowed in ALLOWED_DIRS:
        if abs_path.startswith(os.path.abspath(allowed)):
            return True, abs_path
    return False, abs_path

def file_read(path: str) -> str:
    """Read content from a file."""
    valid, abs_path = _validate_path(path)
    if not valid:
        return f"Error: Path not allowed. Must be within {ALLOWED_DIRS}"

    try:
        with open(abs_path, 'r', encoding='utf-8', errors='replace') as f:
            content = f.read()
        return content[:10000]  # Limit to 10KB
    except FileNotFoundError:
        return f"Error: File not found: {abs_path}"
    except Exception as e:
        return f"Error: {str(e)}"

def file_write(path: str, content: str) -> dict:
    """Write content to a file."""
    valid, abs_path = _validate_path(path)
    if not valid:
        return {"error": f"Path not allowed. Must be within {ALLOWED_DIRS}", "success": False}

    try:
        os.makedirs(os.path.dirname(abs_path), exist_ok=True)
        with open(abs_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return {"success": True, "path": abs_path, "size": len(content)}
    except Exception as e:
        return {"error": str(e), "success": False}
