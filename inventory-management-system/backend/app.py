"""
Inventory Management System — Full-Stack Backend API
A production-grade inventory management system with product tracking,
stock movements, low-stock alerts, and category management.

Architecture:
    backend/app.py           — Flask app with all routes
    backend/models/database.py — SQLite schema and connection

Run: python app.py  →  http://localhost:5000
"""

import os
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS

from models.database import get_conn, init_db, now

app = Flask(__name__, template_folder="../frontend/templates", static_folder="../frontend/static")
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "inventory-dev-secret")
CORS(app)

# --- Dashboard ---
@app.route("/")
def dashboard():
    conn = get_conn()
    stats = get_dashboard_stats(conn)
    low_stock = get_low_stock_items(conn)
    recent_movements = get_recent_movements(conn)
    categories = conn.execute("SELECT * FROM categories ORDER BY name").fetchall()
    conn.close()
    return render_template("dashboard.html", stats=stats, low_stock=low_stock,
                           movements=recent_movements, categories=categories)

def get_dashboard_stats(conn):
    total_products = conn.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    total_stock = conn.execute("SELECT COALESCE(SUM(stock),0) FROM products").fetchone()[0]
    total_value = conn.execute("SELECT COALESCE(SUM(stock * price),0) FROM products").fetchone()[0]
    low_count = conn.execute("SELECT COUNT(*) FROM products WHERE stock <= reorder_level").fetchone()[0]
    return {
        "total_products": total_products,
        "total_stock": total_stock,
        "total_value": round(total_value, 2),
        "low_stock_count": low_count
    }

def get_low_stock_items(conn):
    return conn.execute(
        "SELECT p.*, c.name as category_name FROM products p "
        "LEFT JOIN categories c ON p.category_id = c.id "
        "WHERE p.stock <= p.reorder_level ORDER BY p.stock ASC"
    ).fetchall()

def get_recent_movements(conn, limit=20):
    return conn.execute(
        "SELECT m.*, p.name as product_name FROM movements m "
        "JOIN products p ON m.product_id = p.id "
        "ORDER BY m.created_at DESC LIMIT ?"
    , (limit,)).fetchall()

# --- API Routes ---
@app.route("/api/products", methods=["GET", "POST"])
def products():
    conn = get_conn()
    if request.method == "GET":
        rows = conn.execute(
            "SELECT p.*, c.name as category_name FROM products p "
            "LEFT JOIN categories c ON p.category_id = c.id ORDER BY p.name"
        ).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])

    data = request.get_json()
    try:
        cursor = conn.execute(
            "INSERT INTO products (name, sku, category_id, price, cost, stock, reorder_level, supplier, description, created_at) "
            "VALUES (?,?,?,?,?,?,?,?,?,?)",
            (data["name"], data["sku"], data.get("category_id"),
             data["price"], data.get("cost", 0), data.get("stock", 0),
             data.get("reorder_level", 10), data.get("supplier", ""),
             data.get("description", ""), now())
        )
        conn.commit()
        conn.close()
        return jsonify({"id": cursor.lastrowid}), 201
    except sqlite3.IntegrityError:
        conn.close()
        return jsonify({"error": "SKU already exists"}), 409

@app.route("/api/products/<int:pid>", methods=["GET", "PUT", "DELETE"])
def product_detail(pid):
    conn = get_conn()
    if request.method == "GET":
        row = conn.execute(
            "SELECT p.*, c.name as category_name FROM products p "
            "LEFT JOIN categories c ON p.category_id = c.id WHERE p.id=?", (pid,)
        ).fetchone()
        conn.close()
        return jsonify(dict(row) if row else {"error": "Not found"}), 404 if not row else 200

    if request.method == "DELETE":
        conn.execute("DELETE FROM products WHERE id=?", (pid,))
        conn.commit()
        conn.close()
        return jsonify({"ok": True})

    data = request.get_json()
    updates = []
    vals = []
    for field in ["name", "price", "cost", "stock", "reorder_level", "supplier", "description"]:
        if field in data:
            updates.append(f"{field}=?")
            vals.append(data[field])
    updates.append("updated_at=?")
    vals.append(now())
    vals.append(pid)
    conn.execute(f"UPDATE products SET {', '.join(updates)} WHERE id=?", vals)
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

@app.route("/api/categories", methods=["GET", "POST"])
def categories():
    conn = get_conn()
    if request.method == "GET":
        rows = conn.execute(
            "SELECT c.*, COUNT(p.id) as product_count FROM categories c "
            "LEFT JOIN products p ON c.id = p.category_id GROUP BY c.id ORDER BY c.name"
        ).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])

    data = request.get_json()
    cursor = conn.execute(
        "INSERT INTO categories (name, description, created_at) VALUES (?,?,?)",
        (data["name"], data.get("description", ""), now())
    )
    conn.commit()
    conn.close()
    return jsonify({"id": cursor.lastrowid}), 201

@app.route("/api/movements", methods=["POST"])
def movements():
    """Record a stock movement (inbound or outbound)."""
    conn = get_conn()
    data = request.get_json()

    product = conn.execute("SELECT * FROM products WHERE id=?", (data["product_id"],)).fetchone()
    if not product:
        conn.close()
        return jsonify({"error": "Product not found"}), 404

    if data["type"] == "outbound" and product["stock"] < data["quantity"]:
        conn.close()
        return jsonify({"error": "Insufficient stock"}), 400

    new_stock = product["stock"] + data["quantity"] if data["type"] == "inbound" else product["stock"] - data["quantity"]
    conn.execute("UPDATE products SET stock=?, updated_at=? WHERE id=?", (new_stock, now(), data["product_id"]))

    conn.execute(
        "INSERT INTO movements (product_id, type, quantity, reason, created_at) VALUES (?,?,?,?,?)",
        (data["product_id"], data["type"], data["quantity"], data.get("reason", ""), now())
    )

    # Check for low stock
    if new_stock <= product["reorder_level"]:
        alert_exists = conn.execute(
            "SELECT 1 FROM low_stock_alerts WHERE product_id=? AND acknowledged=0", (data["product_id"],)
        ).fetchone()
        if not alert_exists:
            conn.execute(
                "INSERT INTO low_stock_alerts (product_id, message, created_at) VALUES (?,?,?)",
                (data["product_id"], f"Low stock: {product['name']} is at {new_stock} units (reorder level: {product['reorder_level']})", now())
            )

    conn.commit()
    conn.close()
    return jsonify({"ok": True, "new_stock": new_stock})

@app.route("/api/alerts", methods=["GET", "POST"])
def alerts():
    conn = get_conn()
    if request.method == "GET":
        rows = conn.execute(
            "SELECT a.*, p.name as product_name, p.sku, p.stock, p.reorder_level "
            "FROM low_stock_alerts a JOIN products p ON a.product_id = p.id "
            "ORDER BY a.acknowledged, a.created_at DESC"
        ).fetchall()
        conn.close()
        return jsonify([dict(r) for r in rows])

    # Acknowledge alert
    alert_id = request.json.get("alert_id")
    conn.execute("UPDATE low_stock_alerts SET acknowledged=1 WHERE id=?", (alert_id,))
    conn.commit()
    conn.close()
    return jsonify({"ok": True})

if __name__ == "__main__":
    init_db()
    # Seed sample data
    conn = get_conn()
    if conn.execute("SELECT COUNT(*) FROM categories").fetchone()[0] == 0:
        cat = conn.execute("INSERT INTO categories (name, description, created_at) VALUES (?,?,?)",
                           ("Electronics", "Electronic devices and components", now()))
        conn.execute("INSERT INTO categories (name, description, created_at) VALUES (?,?,?)",
                     ("Apparel", "Clothing and accessories", now()))
        conn.execute("INSERT INTO products (name, sku, category_id, price, cost, stock, reorder_level, supplier, description, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     ("Wireless Mouse", "ELEC-WM001", cat.lastrowid, 499.00, 250.00, 45, 15, "TechSupply Co", "Ergonomic wireless mouse with USB receiver", now()))
        conn.execute("INSERT INTO products (name, sku, category_id, price, cost, stock, reorder_level, supplier, description, created_at) VALUES (?,?,?,?,?,?,?,?,?,?)",
                     ("Bluetooth Headphones", "ELEC-BH002", cat.lastrowid, 1999.00, 950.00, 8, 12, "AudioMax", "Over-ear Bluetooth headphones with 30h battery", now()))
        conn.commit()
        print("Seeded sample data (Electronics category, 2 products)")
    conn.close()

    print("=" * 60)
    print("INVENTORY MANAGEMENT SYSTEM")
    print("=" * 60)
    print("Dashboard: http://localhost:5000")
    print("API:       http://localhost:5000/api/products")
    print("=" * 60)
    app.run(host="0.0.0.0", port=5000, debug=True)
