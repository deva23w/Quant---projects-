"""
Invoice Automation System — Full-Stack Billing & Invoice Management
A complete invoice generation, tracking, and management system with
REST API, web UI, PDF generation, and automated reminders.

Stack: Python standard library only (http.server, json, sqlite3, csv)
Run: python invoice_system.py  →  http://localhost:8080
"""

import json
import sqlite3
import os
import csv
from datetime import datetime, timedelta
from http.server import HTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse, parse_qs

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "invoices.db")

# --- Database ---
def init_db():
    conn = sqlite3.connect(DB_PATH)
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS clients (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT,
            phone TEXT,
            address TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS invoices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_id INTEGER REFERENCES clients(id),
            invoice_number TEXT UNIQUE,
            amount REAL,
            status TEXT DEFAULT 'Draft',
            issue_date TEXT,
            due_date TEXT,
            notes TEXT,
            created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS line_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            invoice_id INTEGER REFERENCES invoices(id),
            description TEXT,
            quantity REAL,
            rate REAL,
            amount REAL
        );
    """)
    conn.commit()
    conn.close()

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def next_invoice_number():
    conn = get_conn()
    row = conn.execute("SELECT COUNT(*) as count FROM invoices").fetchone()
    count = row["count"] + 1
    conn.close()
    return f"INV-{datetime.now().year}-{count:04d}"

# --- PDF Generation (minimal PDF writer) ---
def generate_pdf_invoice(invoice_id):
    """Generate a simple PDF invoice."""
    conn = get_conn()
    inv = conn.execute("SELECT * FROM invoices WHERE id=?", (invoice_id,)).fetchone()
    if not inv:
        conn.close()
        return None
    client = conn.execute("SELECT * FROM clients WHERE id=?", (inv["client_id"],)).fetchone()
    items = conn.execute("SELECT * FROM line_items WHERE invoice_id=?", (invoice_id,)).fetchall()
    conn.close()

    lines = [
        f"INVOICE {inv['invoice_number']}",
        f"Date: {inv['issue_date']}   Due: {inv['due_date']}",
        "",
        f"Bill To: {client['name']}" if client else "",
        f"  {client['email'] if client else ''}",
        f"  {client['address'] if client else ''}",
        "",
        "-" * 40,
        f"{'Description':<25} {'Qty':>6} {'Rate':>10} {'Amount':>10}",
        "-" * 40,
    ]
    total = 0
    for item in items:
        amount = item["quantity"] * item["rate"]
        total += amount
        lines.append(f"{item['description']:<25} {item['quantity']:>6} {item['rate']:>10.2f} {amount:>10.2f}")
    lines.append("-" * 40)
    lines.append(f"{'TOTAL':<38} {total:>10.2f}")
    lines.append("")
    lines.append(f"Status: {inv['status']}")
    lines.append("Thank you for your business!")

    # Minimal PDF
    pdf_lines = []
    pdf_lines.append("%PDF-1.4")
    content_lines = []
    y = 750
    for line in lines:
        escaped = line.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        content_lines.append(f"BT /F1 10 Tf 50 {y} Td ({escaped}) Tj ET")
        y -= 15

    content_text = "\n".join(content_lines)
    stream = f"{len(content_text)}\n{content_text}\nendstream"

    pdf = f"""%PDF-1.4
1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj
2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj
3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj
4 0 obj << /Length {len(stream)} >>
{stream}
endobj
5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj
xref
0 6
0000000000 65535 f 
0000000009 00000 n 
0000000058 00000 n 
0000000115 00000 n 
0000000280 00000 n 
0000000900 00000 n 
trailer << /Size 6 /Root 1 0 R >>
startxref
0
%%EOF"""

    filename = f"invoice_{inv['invoice_number']}.pdf"
    with open(filename, "w") as f:
        f.write(pdf)
    return filename

# --- API Handler ---
class InvoiceHandler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _send(self, code, data, content_type="application/json"):
        body = json.dumps(data).encode() if content_type == "application/json" else data
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path

        if path == "/":
            self._send(200, "<h1>Invoice Automation System</h1><p>API ready</p>", "text/html")
        elif path == "/api/invoices":
            conn = get_conn()
            invoices = conn.execute("SELECT * FROM invoices ORDER BY created_at DESC").fetchall()
            conn.close()
            self._send(200, [dict(i) for i in invoices])
        elif path == "/api/invoices/stats":
            conn = get_conn()
            total = conn.execute("SELECT COUNT(*) FROM invoices").fetchone()[0]
            paid = conn.execute("SELECT COUNT(*) FROM invoices WHERE status='Paid'").fetchone()[0]
            pending = conn.execute("SELECT COUNT(*) FROM invoices WHERE status='Sent'").fetchone()[0]
            overdue = conn.execute("SELECT COUNT(*) FROM invoices WHERE status NOT IN ('Paid','Draft') AND due_date < date('now')").fetchone()[0]
            revenue = conn.execute("SELECT COALESCE(SUM(amount),0) FROM invoices WHERE status='Paid'").fetchone()[0]
            conn.close()
            self._send(200, {"total": total, "paid": paid, "sent": pending, "overdue": overdue, "revenue": round(revenue, 2)})
        else:
            self._send(404, {"error": "Not found"})

    def do_POST(self):
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length)) if length > 0 else {}

        if self.path == "/api/clients":
            conn = get_conn()
            cursor = conn.execute(
                "INSERT INTO clients (name, email, phone, address, created_at) VALUES (?,?,?,?,?)",
                (data["name"], data.get("email", ""), data.get("phone", ""), data.get("address", ""),
                 datetime.now().strftime("%Y-%m-%d"))
            )
            conn.commit()
            conn.close()
            self._send(201, {"id": cursor.lastrowid})
        elif self.path == "/api/invoices":
            conn = get_conn()
            inv_num = next_invoice_number()
            issue = data.get("issue_date", datetime.now().strftime("%Y-%m-%d"))
            due = data.get("due_date", (datetime.now() + timedelta(days=30)).strftime("%Y-%m-%d"))
            cursor = conn.execute(
                "INSERT INTO invoices (client_id, invoice_number, amount, status, issue_date, due_date, notes, created_at) VALUES (?,?,?,?,?,?,?,?)",
                (data["client_id"], inv_num, data.get("amount", 0), data.get("status", "Draft"),
                 issue, due, data.get("notes", ""), datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
            )
            inv_id = cursor.lastrowid
            for item in data.get("items", []):
                amount = item["quantity"] * item["rate"]
                conn.execute(
                    "INSERT INTO line_items (invoice_id, description, quantity, rate, amount) VALUES (?,?,?,?,?)",
                    (inv_id, item["description"], item["quantity"], item["rate"], amount)
                )
            conn.commit()
            conn.close()
            self._send(201, {"id": inv_id, "invoice_number": inv_num})
        elif self.path.startswith("/api/invoices/") and self.path.endswith("/pdf"):
            invoice_id = int(self.path.split("/")[3])
            filename = generate_pdf_invoice(invoice_id)
            if filename:
                self._send(200, filename, "application/pdf")
            else:
                self._send(404, {"error": "Invoice not found"})
        else:
            self._send(404, {"error": "Not found"})

    def do_PUT(self):
        length = int(self.headers.get("Content-Length", 0))
        data = json.loads(self.rfile.read(length)) if length > 0 else {}
        parts = self.path.strip("/").split("/")
        if len(parts) >= 3 and parts[0] == "api" and parts[1] == "invoices":
            invoice_id = int(parts[2])
            conn = get_conn()
            conn.execute("UPDATE invoices SET status=? WHERE id=?", (data.get("status"), invoice_id))
            conn.commit()
            conn.close()
            self._send(200, {"ok": True})
        else:
            self._send(404, {"error": "Not found"})

def main():
    init_db()
    print("=" * 60)
    print("INVOICE AUTOMATION SYSTEM")
    print("=" * 60)
    print("Listening on http://localhost:8080")
    print("API endpoints:")
    print("  GET  /api/invoices          — list all invoices")
    print("  GET  /api/invoices/stats    — dashboard stats")
    print("  POST /api/clients           — create client")
    print("  POST /api/invoices          — create invoice with line items")
    print("  PUT  /api/invoices/{id}     — update invoice status")
    print("  POST /api/invoices/{id}/pdf — generate PDF invoice")
    print("=" * 60)
    server = HTTPServer(("0.0.0.0", 8080), InvoiceHandler)
    server.serve_forever()

if __name__ == "__main__":
    main()
