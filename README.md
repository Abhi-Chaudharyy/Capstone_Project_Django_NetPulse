# NetPulse – Django Fundamentals & Admin

Independent Django implementation of the NetPulse device-monitoring scenario
(Django ORM + SQLite + Admin + server-rendered templates). No FastAPI, React, DRF or Docker.

## Project structure

```
manage.py
netpulse_django/        # Project: settings, root URLs, WSGI/ASGI
devices/                # App: Device model, admin, views, templates, seed command, tests
  models.py  admin.py  views.py  urls.py  tests.py
  templates/devices/    base.html, dashboard.html, device_list.html
  static/devices/       style.css
  management/commands/seed_devices.py
```

**Project vs app:** the *project* (`netpulse_django`) is the site-wide configuration
(settings, root URLconf). An *app* (`devices`) is a reusable unit of functionality
(models, views, templates) that is registered in `INSTALLED_APPS`.

## Setup

Windows PowerShell:
```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```
Linux/macOS:
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Migrations

```bash
python manage.py check
python manage.py makemigrations
python manage.py migrate
python manage.py makemigrations --check --dry-run   # should report "No changes detected"
python manage.py showmigrations devices
```

## Admin

Create your own superuser interactively (never commit credentials):
```bash
python manage.py createsuperuser
python manage.py runserver 127.0.0.1:8085
```
Open http://127.0.0.1:8085/admin/ → **Devices** supports Add / Change / Delete,
search by device ID, name, IP, filters by type and status, ordered by device ID.

## Routes

| URL         | Purpose                                          |
|-------------|--------------------------------------------------|
| `/`         | Overview dashboard (total / online / offline / locations) |
| `/devices/` | Inventory with search (`q`) and `device_type` / `status` filters |
| `/admin/`   | Django Admin (Add Device links to `admin:devices_device_add`) |

## Seed data

```bash
python manage.py seed_devices   # first run:  Created: 15
python manage.py seed_devices   # second run: Created: 0, Already existing: 15
```
Uses `get_or_create(device_id=..., defaults=...)`; existing records are never updated or deleted.
Seed set: 5 Router, 5 Switch, 5 Server; locations Chennai, Bengaluru, Hyderabad, Coimbatore, Mumbai;
11 Online, 4 Offline.

**Expected dashboard on a fresh DB:** 15 total, 11 online, 4 offline, 5 locations.
If you added records manually, totals will be higher – all counts are computed from the database.

## Django ORM (try in `python manage.py shell`)

```python
from devices.models import Device
Device.objects.all()                                  # SELECT * FROM devices_device
Device.objects.count()                                # SELECT COUNT(*) ...
Device.objects.filter(status="Online")                # ... WHERE status = 'Online'
Device.objects.filter(device_type="Router")           # ... WHERE device_type = 'Router'
Device.objects.filter(location="Chennai")             # ... WHERE location = 'Chennai'
Device.objects.filter(device_name__icontains="core")  # ... WHERE device_name LIKE '%core%'
print(Device.objects.filter(status="Online").query)   # view generated SQL
```
QuerySets are lazy: SQL runs only when results are iterated, counted or printed.

## MTV request flow

```
Browser → URL (netpulse_django/urls.py → devices/urls.py)
        → View (devices/views.py)
        → Model / ORM (Device.objects...)
        → SQLite (db.sqlite3)
        → Template (devices/templates/devices/*.html)
        → HTML response → Browser
```

## Tests

```bash
python manage.py test
```
Covers model defaults/uniqueness/`__str__`, admin registration, dashboard counts, inventory,
search, filters, empty states, seed idempotency and preservation of existing records.
Tests use an isolated test database; real data is not touched.

## Screenshot checklist

- [ ] Django Admin → Devices list with Add/Change controls
- [ ] Dashboard showing 15 / 11 / 4 / 5 (fresh DB after seeding)
- [ ] Inventory search result (e.g. `Chennai`) and status/type filter results
- [ ] Add Device button opening the Admin add form
- [ ] First and second `seed_devices` output
- [ ] Passing `python manage.py test` output

## Limitations

- Development server and SQLite only; `DEBUG=True` and the generated `SECRET_KEY` are for local use.
- Create/edit/delete is done through Django Admin; the public pages are read-only.
