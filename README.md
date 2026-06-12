# Projekt-numero-uno

Aplikacja webowa do wysyłania przypomnień o wizytach stomatologicznych.

## Wymagania

- Python 3.9+
- Konto Gmail z włączonymi [Hasłami aplikacji](https://myaccount.google.com/apppasswords)

## Uruchomienie

```bash
pip install -r requirements.txt
cp .env.example .env
# Uzupełnij .env swoimi danymi
python app.py
```

Aplikacja dostępna pod `http://localhost:5000`.

## Funkcje

- Panel recepcji do dodawania wizyt (imię, telefon, e-mail, data)
- Automatyczne przypomnienia e-mail na 24 h przed wizytą
- Lista wizyt ze statusem **Oczekuje** / **Przypomniano**
