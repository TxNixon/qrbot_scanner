# QRbot — Barcode Receiver

I built this to receive barcode/QR scan data from the QRbot app on iPhone. The iPhone scans a barcode, the data hits this server, and shows up on the dashboard in real time.

Login is OTP-based via WhatsApp — no passwords to remember. Each company gets its own dashboard and scan token.

## Built with

- **Python 3** — pure stdlib, no framework
- **SQLite3** — keeps it simple
- **Tailwind CSS v4** — built locally
- **WAHA** — self-hosted WhatsApp API, used to send OTPs
- **PM2 + Nginx** — runs on a VPS

## Getting started

### 1. Clone the repo

```bash
git clone <repo-url> /opt/qrbot
cd /opt/qrbot
pip install python-dotenv
npm install
```

### 2. Set up your `.env`

```bash
cp .env.example .env
nano .env
```

Fill in the values, especially `WAHA_URL` and `WAHA_API_KEY`.

### 3. Build the CSS

```bash
npx tailwindcss -i tailwind.input.css -o static/tailwind.css
```

### 4. Run it

```bash
python index.py
# or with PM2 to keep it running in the background:
pm2 start index.py --name qrbot --interpreter python3
pm2 save
```

Runs on port **5000**.

### 5. Nginx (optional)

```nginx
server {
    server_name scan.example.com;
    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

## Environment variables

| Variable               | Description                          |
| ---------------------- | ------------------------------------ |
| `QRBOT_TOKEN`          | Internal server token                |
| `WAHA_URL`             | Your WAHA instance URL               |
| `WAHA_API_KEY`         | WAHA API key                         |
| `WAHA_DEFAULT_SESSION` | Active WhatsApp session name in WAHA |

## Project structure

```
index.py          # entry point
handler.py        # HTTP routing
auth.py           # session + OTP logic
config.py         # env vars & constants
database.py       # SQLite operations
waha.py           # sends WhatsApp messages via WAHA
templates/        # HTML templates
static/           # CSS & JS
```

## Routes

| Path                   | What it does                              |
| ---------------------- | ----------------------------------------- |
| `/`                    | Scan dashboard (login required)           |
| `/login`               | Login via WhatsApp OTP                    |
| `/setup`               | Create a new account                      |
| `/admin`               | Admin panel                               |
| `/scan?token=X&user=Y` | Scan receiver endpoint for the iPhone app |
| `/export`              | Download scans as CSV                     |

## Sysadmin

Only one account can add new companies from the admin panel. Set the email in `config.py`:

```python
SYSADMIN_EMAIL = "admin@example.com"
```

## Phone number format

Both local (`081234...`) and international (`6281234...`) formats are accepted. Local Indonesian numbers (starting with `0`) are automatically converted to the international format before being sent to WAHA.
