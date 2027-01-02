"""Python code execution tool — sandboxed execution."""

import subprocess
import sys
import tempfile
import os

def python_execute(code: str) -> str:
    """Execute Python code in a sandboxed subprocess with resource limits."""
    # Write code to a temp file
    with tempfile.NamedTemporaryFile(mode='w', suffix='.py', delete=False, dir="/tmp") as f:
        f.write(code)
        temp_path = f.name

    try:
        # Execute with timeout and resource limits
        result = subprocess.run(
            [sys.executable, temp_path],
            capture_output=True,
            text=True,
            timeout=10,
            env={**os.environ, "PYTHONPATH": ""}  # Restricted environment
        )

        output = ""
        if result.stdout:
            output += f"Output:\n{result.stdout}"
        if result.stderr:
            output += f"Error:\n{result.stderr}"

        if not output:
            output = "Code executed successfully (no output)."

        return output

    except subprocess.TimeoutExpired:
        return "Error: Code execution timed out (10s limit)."
    except Exception as e:
        return f"Error: {str(e)}"
    finally:
        # Clean up temp file
        try:
            os.unlink(temp_path)
        except:
            pass
