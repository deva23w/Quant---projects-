# Invoice Automation System

A full-stack invoice generation, tracking, and management system with PDF generation and dashboard stats.

## Features
- **Invoice Creation** — Create invoices with multiple line items, automatic invoice numbering
- **Client Management** — Store client details (name, email, phone, address)
- **PDF Generation** — Generate professional PDF invoices on the fly
- **Status Tracking** — Draft → Sent → Paid/Overdue workflow
- **Dashboard Stats** — Total invoices, paid count, pending, overdue, revenue tracking
- **REST API** — Full JSON API for all operations
- **Zero Dependencies** — Pure Python standard library (http.server, sqlite3, json)

## Stack
Python standard library only (http.server, sqlite3, json, csv)

## Quick Start
```bash
python invoice_system.py
# Open http://localhost:8080
```

## API Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/invoices` | List all invoices |
| GET | `/api/invoices/stats` | Dashboard summary (total, paid, overdue, revenue) |
| POST | `/api/clients` | Create a new client |
| POST | `/api/invoices` | Create invoice with line items |
| PUT | `/api/invoices/{id}` | Update invoice status |
| POST | `/api/invoices/{id}/pdf` | Generate PDF invoice |

## Example: Create Invoice via API
```bash
# First create a client
curl -X POST http://localhost:8080/api/clients \
  -H "Content-Type: application/json" \
  -d '{"name":"Acme Corp","email":"billing@acme.com","phone":"555-0100","address":"123 Business Rd"}'

# Then create an invoice
curl -X POST http://localhost:8080/api/invoices \
  -H "Content-Type: application/json" \
  -d '{"client_id":1,"amount":500.00,"items":[
    {"description":"Development Services","quantity":40,"rate":12.50},
    {"description":"Consulting","quantity":2,"rate":100.00}
  ]}'
```

## Ideal For
- Small business billing
- Freelancer invoicing
- Automated billing workflows
- Senior-level full-stack demonstration
