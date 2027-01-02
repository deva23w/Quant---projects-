"""Calculator tool — safe math expression evaluation."""

import re

def calculate(expression: str) -> dict:
    """Perform mathematical calculations."""
    # Validate input — only allow safe math characters
    allowed = set("0123456789+-*/().,eE ")
    if not expression or not all(c in allowed for c in expression):
        return {"error": "Invalid characters in expression", "allowed": "0123456789+-*/().,eE"}

    try:
        result = eval(expression, {"__builtins__": {}}, {})
        if isinstance(result, (int, float)):
            return {"result": result, "expression": expression}
        return {"error": "Result is not a number", "result": str(result)}
    except SyntaxError:
        return {"error": "Invalid syntax in expression"}
    except ZeroDivisionError:
        return {"error": "Division by zero"}
    except Exception as e:
        return {"error": f"Calculation error: {str(e)}"}
