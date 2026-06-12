import os
import sqlite3
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta

from flask import Flask, render_template, request, redirect, url_for, flash
from apscheduler.schedulers.background import BackgroundScheduler

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-zmien-przed-wdrozeniem')

EMAIL_USER = os.environ.get('EMAIL_USER', '')
EMAIL_PASSWORD = os.environ.get('EMAIL_PASSWORD', '')
CLINIC_PHONE = os.environ.get('CLINIC_PHONE', '+48 000 000 000')
DATABASE = 'appointments.db'


# ---------------------------------------------------------------------------
# Database
# ---------------------------------------------------------------------------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS appointments (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                patient_name    TEXT    NOT NULL,
                phone           TEXT    NOT NULL,
                email           TEXT    NOT NULL,
                appointment_dt  TEXT    NOT NULL,
                reminder_sent   INTEGER NOT NULL DEFAULT 0,
                created_at      TEXT    NOT NULL DEFAULT (datetime('now', 'localtime'))
            )
        ''')
        conn.commit()


# ---------------------------------------------------------------------------
# Email / scheduler
# ---------------------------------------------------------------------------

def send_email(to_addr, patient_name, appointment_dt):
    if not EMAIL_USER or not EMAIL_PASSWORD:
        print(f"[WARN] Brak konfiguracji email – pomijam przypomnienie dla {patient_name}")
        return False

    hour = appointment_dt.strftime('%H:%M')
    body = (
        f"Dzień dobry {patient_name},\n\n"
        f"przypominamy o wizycie jutro o {hour} "
        f"w Gabinecie Stomatologicznym XYZ.\n\n"
        f"W razie odwołania prosimy o kontakt: {CLINIC_PHONE}\n\n"
        f"Pozdrawiamy,\nGabinet Stomatologiczny XYZ"
    )

    msg = MIMEMultipart()
    msg['From'] = EMAIL_USER
    msg['To'] = to_addr
    msg['Subject'] = "Przypomnienie o wizycie – Gabinet Stomatologiczny XYZ"
    msg.attach(MIMEText(body, 'plain', 'utf-8'))

    try:
        with smtplib.SMTP('smtp.gmail.com', 587) as smtp:
            smtp.ehlo()
            smtp.starttls()
            smtp.login(EMAIL_USER, EMAIL_PASSWORD)
            smtp.sendmail(EMAIL_USER, to_addr, msg.as_bytes())
        return True
    except Exception as exc:
        print(f"[ERROR] Nie udało się wysłać emaila do {to_addr}: {exc}")
        return False


def check_reminders():
    """Runs every 10 minutes; sends reminders for appointments ~24 h away."""
    now = datetime.now()
    window_start = now + timedelta(hours=23, minutes=50)
    window_end = now + timedelta(hours=24, minutes=10)

    with get_db() as conn:
        pending = conn.execute(
            '''SELECT * FROM appointments
               WHERE reminder_sent = 0
                 AND appointment_dt BETWEEN ? AND ?''',
            (window_start.isoformat(), window_end.isoformat()),
        ).fetchall()

        for apt in pending:
            dt = datetime.fromisoformat(apt['appointment_dt'])
            if send_email(apt['email'], apt['patient_name'], dt):
                conn.execute(
                    'UPDATE appointments SET reminder_sent = 1 WHERE id = ?',
                    (apt['id'],),
                )
                conn.commit()
                print(f"[OK] Wysłano przypomnienie: {apt['patient_name']} ({apt['email']})")


# ---------------------------------------------------------------------------
# Template filter
# ---------------------------------------------------------------------------

@app.template_filter('fmt_dt')
def fmt_dt(value):
    try:
        return datetime.fromisoformat(value).strftime('%d.%m.%Y %H:%M')
    except Exception:
        return value


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------

@app.route('/')
def index():
    with get_db() as conn:
        appointments = conn.execute(
            'SELECT * FROM appointments ORDER BY appointment_dt ASC'
        ).fetchall()
    return render_template('index.html', appointments=appointments)


@app.route('/dodaj', methods=['GET', 'POST'])
def add():
    if request.method == 'POST':
        name = request.form.get('patient_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        apt_dt = request.form.get('appointment_dt', '').strip()

        if not all([name, phone, email, apt_dt]):
            flash('Wszystkie pola są wymagane.', 'error')
            return render_template('add.html')

        with get_db() as conn:
            conn.execute(
                'INSERT INTO appointments (patient_name, phone, email, appointment_dt) '
                'VALUES (?, ?, ?, ?)',
                (name, phone, email, apt_dt),
            )
            conn.commit()

        flash(f'Wizyta dla {name} została dodana.', 'success')
        return redirect(url_for('index'))

    return render_template('add.html')


@app.route('/usun/<int:apt_id>', methods=['POST'])
def delete(apt_id):
    with get_db() as conn:
        conn.execute('DELETE FROM appointments WHERE id = ?', (apt_id,))
        conn.commit()
    flash('Wizyta została usunięta.', 'success')
    return redirect(url_for('index'))


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == '__main__':
    init_db()

    scheduler = BackgroundScheduler()
    scheduler.add_job(check_reminders, 'interval', minutes=10)
    scheduler.start()

    try:
        app.run(debug=True, use_reloader=False)
    finally:
        scheduler.shutdown()
