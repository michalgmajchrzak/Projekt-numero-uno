# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

Dental appointment reminder web app. A receptionist adds patient appointments via an admin panel; the app automatically emails patients 24 h before their visit.

**Stack:** Python · Flask · SQLite · APScheduler · Gmail SMTP · Bootstrap 5

## Setup & Running

```bash
pip install -r requirements.txt
cp .env.example .env   # fill in EMAIL_USER, EMAIL_PASSWORD, CLINIC_PHONE
python app.py
```

App runs at `http://localhost:5000`. SQLite database (`appointments.db`) is created automatically on first run.

## Environment Variables

| Variable | Purpose |
|---|---|
| `EMAIL_USER` | Gmail address used as sender |
| `EMAIL_PASSWORD` | Gmail **App Password** (not the account password) |
| `CLINIC_PHONE` | Phone number shown in reminder emails |
| `SECRET_KEY` | Flask session secret |

Gmail requires a dedicated App Password — generate one at `myaccount.google.com/apppasswords`.

## Architecture

Everything lives in `app.py` (single-file Flask app) plus `templates/`.

**Request flow:** Flask handles HTTP routes → reads/writes SQLite via `sqlite3` with `conn.row_factory = sqlite3.Row`.

**Reminder flow:** `BackgroundScheduler` (APScheduler 3.x) runs `check_reminders()` every 10 minutes. It queries for appointments where `reminder_sent = 0` and `appointment_dt` falls within a ±10-minute window around 24 h from now, sends the email via `smtplib` STARTTLS, then flips `reminder_sent = 1`.

**Key functions in `app.py`:**
- `init_db()` — creates the `appointments` table on startup
- `check_reminders()` — the scheduler job; window: `now+23:50` to `now+24:10`
- `send_email()` — SMTP send; returns `False` (and logs a warning) if env vars are missing
- `fmt_dt` — Jinja2 filter converting ISO datetime to `DD.MM.YYYY HH:MM`

**Routes:**
- `GET /` — appointment list (`index.html`)
- `GET|POST /dodaj` — add appointment form (`add.html`)
- `POST /usun/<id>` — delete appointment

## Important Notes

- `use_reloader=False` is required when running with APScheduler to prevent the scheduler from starting twice in Flask's debug mode.
- Datetimes are stored as ISO 8601 strings in SQLite (the `datetime-local` HTML input produces this format directly).
- The scheduler window (±10 min around 24 h) means if the server is offline for more than 20 consecutive minutes during that window, some reminders will be missed.
