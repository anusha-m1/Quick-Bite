# Quick Bite — Restaurant QR Ordering

A single-restaurant Django app for table QR ordering, menu management, a kitchen ticket screen, and counter-payment tracking. Customers do not create accounts and do not pay online. Staff use individual Django accounts.

## Features

- Mobile menu with category, search, and price filters; menu availability and dietary labels.
- Unique QR link per dining table. Scanning binds the browser session to that table; table number is not customer-entered.
- Cart and checkout; phone is optional and not format-validated. Takeaway is offered only when the customer has not scanned a table QR.
- Order and item price snapshots, with a visible confirmation reference.
- Staff-only kitchen queue with table, item quantities, daily order count, status changes, and WebSocket live refresh (with periodic page refresh fallback).
- Django Admin for categories, dishes, dining tables, orders, and marking counter payments paid. Menu staff creator/editor tracking.
- Manager sales summary: paid, served orders for the last 30 days with daily totals and popular items.
- Django ORM supports SQLite locally and MySQL or PostgreSQL when `DATABASE_URL` is set.

## Start locally (Windows / VS Code)

Open this project folder in VS Code, then run these in its PowerShell terminal:

```powershell
py -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe manage.py migrate
.\.venv\Scripts\python.exe manage.py seed_menu
.\.venv\Scripts\python.exe manage.py createsuperuser
.\.venv\Scripts\python.exe manage.py runserver
```

Open `http://127.0.0.1:8000/`. Sign in at `/admin/`. In **Dining tables**, add table numbers such as `1`, `2`, `3`; saving creates a QR image. Set `PUBLIC_BASE_URL` to the address customers' phones can open before creating the QRs. For same-Wi-Fi phone testing, run the server with `0.0.0.0:8000`, allow it through Windows Firewall, and set `PUBLIC_BASE_URL` to your computer's LAN IP, such as `http://192.168.1.20:8000`. Re-save/regenerate the table QR codes after changing this URL. A deployed site must use its HTTPS public URL.

## End-to-end workflow

1. Add categories and menu items in Admin. Each menu edit records the staff account that made it.
2. Add a dining table. Download/view the generated QR image and place its print at that table.
3. The customer scans the QR, chooses dishes and quantities, enters their name, and places the order. No delivery address or online payment is requested.
4. A staff member signs in at `/admin/` and opens `/staff/kitchen/`. The ticket shows its table and dishes; new orders appear live.
5. Kitchen staff move tickets through Pending → Accepted → Preparing → Ready → Served. A waiter can then bring the food.
6. At the counter, staff mark the order's **Payment status** as **Paid** in Admin. `/staff/sales/` reports paid and served orders. `/staff/orders/` shows the order list and daily count.

## MySQL setup

Create a MySQL database and user with `utf8mb4`, install the project's `mysqlclient` requirement, then set `DATABASE_URL` in the shell/deployment environment, for example:

```text
mysql://quickbite_user:your-password@localhost:3306/quickbite
```

Then run `python manage.py migrate`. Keep database passwords and `DJANGO_SECRET_KEY` out of source control. Set `DJANGO_DEBUG=false`, `DJANGO_ALLOWED_HOSTS` to your domain, and `PUBLIC_BASE_URL` to your HTTPS site for production. Production WebSockets need Redis: set `REDIS_URL=redis://...`; the in-memory channel layer is only suitable for local/single-process development. Run an ASGI server such as Daphne or an ASGI-capable deployment service for WebSockets.

## Verify the build

```powershell
.\.venv\Scripts\python.exe manage.py check
.\.venv\Scripts\python.exe manage.py test store
```

Tests cover QR-to-table ordering, quantity totals and saved subtotals, takeaway, staff-only kitchen access, status changes, and sales page access.

## Main folders

```text
config/                 Django settings, URLs, ASGI and WSGI
store/models.py         Categories, dishes, tables, orders and order lines
store/views.py          Customer, kitchen and sales workflows
store/admin.py          Staff data management and QR generation
store/consumers.py      Authenticated kitchen WebSocket
store/migrations/       Database schema history
store/templates/store/  Customer and staff pages
assets/css/             Responsive project styling
media/                  Generated QR images and uploaded menu photos
```

This is a learning-ready single-restaurant foundation. Before a multi-location commercial launch, add per-restaurant data isolation, audit history for order status/payment changes, backup/restore drills, monitoring, and deployment secrets management.
