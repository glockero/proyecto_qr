# Asistencia Bingo - Proyecto QR

## Project Overview
This project is a web-based assistance system designed for staff in a bingo hall. It allows employees (waiters, technicians, promoters) to scan a QR code located on a slot machine using their mobile devices. The system decodes the QR code data and allows the user to request a specific type of assistance: GASTRONOMÍA, TÉCNICA, or PROMOCIÓN. 

Requests are stored locally in a SQLite database and an alert is dispatched to designated Telegram groups via a Bot. The web interface also provides a dashboard to monitor and update the status of incoming requests.

## Technologies
- **Backend:** Python 3, Flask, SQLite3, `requests` (for Telegram API).
- **Frontend:** HTML5, CSS3 (Bootstrap 5 via CDN), Vanilla JavaScript, Bootstrap Icons.
- **QR Scanner:** `html5-qrcode` library.
- **Security:** `pyOpenSSL` for ad-hoc HTTPS certificates (enables mobile camera access on local networks).

## Architecture
- `app.py`: The core application file containing all Flask routes, database initialization, business logic, and Telegram message dispatching. It spins up the server on port 5000 using an ad-hoc SSL context.
- `config.py`: Centralized configuration file holding Telegram Bot Tokens and Chat IDs for the different assistance groups. Can toggle Telegram features on or off.
- `sala_bingo.sqlite`: Automatically generated SQLite database containing the `solicitudes_asistencia` table.
- `templates/`: Contains Jinja2 HTML templates (`base.html`, `index.html` for scanning, and `solicitudes.html` for the dashboard).
- `static/`: Contains custom styling (`css/styles.css`) and client-side logic (`js/scanner.js` for camera and API requests, `js/solicitudes.js` for updating request statuses).

## Building and Running
To run this project locally, ensure you have the required Python packages installed. 

**1. Install Dependencies:**
```bash
python -m pip install flask requests pyOpenSSL
```

**2. Run the Server:**
```bash
python app.py
```

**3. Accessing the Application:**
- **From PC:** Open `https://127.0.0.1:5000`
- **From Mobile (Same WiFi):** Open `https://<YOUR_PC_IP>:5000`. You will need to accept the "Not Secure" / "Connection is not private" warning to proceed. This ad-hoc HTTPS connection is mandatory for modern mobile browsers to allow access to the device camera.

## Development Conventions
- **Code Style:** Python code follows standard PEP 8 conventions. Flask routes return rendered templates for views, and JSON (`jsonify`) for API interactions (e.g., `/procesar_solicitud`, `/actualizar_estado`).
- **Database Management:** Connections are managed explicitly within each route block using `get_db_connection()`, returning `sqlite3.Row` objects. Ensure connections are closed properly using `finally` blocks or context managers.
- **Telegram Integration:** By default, it relies on polling/sending requests outwardly to the Telegram API. A webhook route `/telegram_webhook` is scaffolded but requires external exposure (like ngrok) to function properly from a local machine.
- **Frontend Practices:** The interface strictly relies on Vanilla JS (`fetch` API) for async operations, avoiding jQuery. The UI prioritizes a mobile-first experience using Bootstrap's grid and responsive utilities.
