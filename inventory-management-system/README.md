# Inventory Management System

A production-grade **full-stack inventory management system** with product tracking, stock movements, low-stock alerts, category management, and a real dashboard UI.

## What It Does

A complete inventory management platform for small-to-medium businesses:
- **Track products** with SKU, price, cost, stock, reorder levels, and supplier info
- **Record stock movements** — inbound (restock) and outbound (sale/damage) with reasons
- **Auto-generate low-stock alerts** when stock drops below reorder level
- **Manage categories** to organize products
- **Dashboard** with total products, stock units, inventory value, and low-stock count
- **Recent movements log** showing all stock changes

## Architecture

```
inventory-management-system/
├── backend/
│   ├── app.py              # Flask app with all routes + seed data
│   ├── models/
│   │   └── database.py     # SQLite schema (categories, products, movements, alerts)
│   └── requirements.txt
├── frontend/
│   ├── templates/
│   │   └── dashboard.html  # Full dashboard UI
│   ├── static/
│   │   ├── style.css       # Production CSS
│   │   └── app.js          # Frontend logic (add product, movement, alerts)
│   └── assets/
├── tests/
└── README.md
```

## Tech Stack
- **Backend:** Python 3.10+, Flask, SQLite (WAL mode, foreign keys enabled)
- **Frontend:** HTML5, CSS3, vanilla JavaScript
- **Database:** SQLite with proper schema, indexes, and foreign key constraints

## Quick Start

```bash
cd inventory-management-system/backend
pip install flask flask-cors
python app.py
```

Open http://localhost:5000

The system auto-seeds sample data on first run (Electronics category with 2 products).

## Database Schema

### categories
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| name | TEXT | Category name (unique) |
| description | TEXT | Optional description |

### products
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| name | TEXT | Product name |
| sku | TEXT | Stock Keeping Unit (unique) |
| category_id | INTEGER | Foreign key → categories |
| price | REAL | Selling price |
| cost | REAL | Unit cost |
| stock | INTEGER | Current stock quantity |
| reorder_level | INTEGER | Threshold for low-stock alert |
| supplier | TEXT | Supplier name |

### movements
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| product_id | INTEGER | Foreign key → products |
| type | TEXT | 'inbound' or 'outbound' |
| quantity | INTEGER | Number of units |
| reason | TEXT | Reason for movement |

### low_stock_alerts
| Column | Type | Description |
|--------|------|-------------|
| id | INTEGER | Primary key |
| product_id | INTEGER | Foreign key → products |
| message | TEXT | Alert description |
| acknowledged | INTEGER | 0 = active, 1 = acknowledged |

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/` | Dashboard UI |
| GET/POST | `/api/products` | List / create products |
| GET/PUT/DELETE | `/api/products/<id>` | Product detail / update / delete |
| GET/POST | `/api/categories` | List / create categories |
| POST | `/api/movements` | Record stock movement (auto-updates stock + alerts) |
| GET/POST | `/api/alerts` | List / acknowledge low-stock alerts |

## Features

### Stock Movement
- Record inbound (add stock) or outbound (remove stock) movements
- Automatically updates product stock
- Checks for sufficient stock on outbound
- Auto-generates low-stock alert when stock drops below reorder level
- Prevents duplicate alerts for the same product

### Low-Stock Alerting
- Automatic alert generation when stock ≤ reorder_level
- Alerts displayed prominently on dashboard
- Acknowledge alerts to clear them
- Alert persists until acknowledged

### Dashboard
- **Stats cards:** Total products, total stock units, inventory value, low-stock count
- **Low-stock alerts table:** Products needing reorder, highlighted in red
- **Recent movements:** Log of all stock changes with type, quantity, reason, and timestamp

## Example: Record a Stock Movement

```bash
curl -X POST http://localhost:5000/api/movements \
  -H "Content-Type: application/json" \
  -d '{
    "product_id": 1,
    "type": "inbound",
    "quantity": 50,
    "reason": "Restock from supplier"
  }'
```

Response:
```json
{"ok": true, "new_stock": 95}
```

## Ideal For
- Small business inventory management
- Warehouse stock tracking
- Full-stack CRUD application demonstration
- Senior-level full-stack development
