"""Database query tool — executes SQL queries safely."""

from app.models.database import get_conn

# Blocked SQL patterns for safety
BLOCKED_PATTERNS = [
    "DROP ", "DELETE ", "UPDATE ", "INSERT ", "ALTER ", "CREATE ",
    "TRUNCATE ", "GRANT ", "REVOKE ", "ATTACH ", "PRAGMA "
]

def execute_query(query: str) -> str:
    """Execute a read-only SQL query."""
    query_upper = query.upper().strip()

    # Block destructive operations
    for pattern in BLOCKED_PATTERNS:
        if pattern in query_upper:
            return f"Error: Operation '{pattern.strip()}' is blocked. Only read-only queries (SELECT) are allowed."

    if not query_upper.startswith("SELECT"):
        return "Error: Only SELECT queries are allowed."

    try:
        conn = get_conn()
        cursor = conn.execute(query)
        rows = cursor.fetchall()

        if not rows:
            return "Query executed successfully. No results returned."

        # Format results
        result = f"Query returned {len(rows)} rows:\n\n"
        # Get column names
        cols = [d[0] for d in cursor.description]
        result += " | ".join(cols) + "\n"
        result += "-" * 60 + "\n"

        for row in rows[:50]:  # Limit to 50 rows
            result += " | ".join(str(val) for val in row) + "\n"

        conn.close()
        return result

    except Exception as e:
        return f"Query error: {str(e)}"
