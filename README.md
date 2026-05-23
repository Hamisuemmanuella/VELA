# VELA | Luxury Digital Banking Ecosystem

VELA is a premium fintech application designed for the ambitious modern professional. Built with a focus on emotional intelligence, luxury aesthetics, and robust security.

## Tech Stack
- **Backend:** Python Flask
- **Database:** Oracle Database XE (via `oracledb`)
- **Frontend:** HTML5, CSS3 (Vanilla), JavaScript (ES6+)
- **Security:** Bcrypt hashing, parameterized queries, session management

## Prerequisites
1. **Oracle Database XE** installed and running.
2. **Python 3.10+** installed.
3. Access to `sqlplus` or Oracle SQL Developer.

## Setup Instructions

### 1. Database Configuration
Update `config.py` with your Oracle credentials:
```python
ORACLE_USER = 'SYSTEM'
ORACLE_PASSWORD = 'YourPasswordHere'
ORACLE_DSN = 'localhost:1521/xe'
```

### 2. Initialize Schema
Run the provided `schema.sql` in your Oracle environment:
```bash
sqlplus SYSTEM/YourPassword@localhost:1521/xe @schema.sql
```
*Alternatively, uncomment `init_db()` in `app.py` for the first run.*

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Run the Application
```bash
python app.py
```
Visit `http://127.0.0.1:5000` in your browser.

## Core Features
- **Luxury Dashboard:** Glassmorphism UI with real-time balance and transaction history.
- **Wealth Architect:** AI-driven financial insights.
- **Pink Tax Tracker:** Monitoring gender-based pricing disparities.
- **Savings Circle:** Goal-oriented wealth building.
- **Admin Oversight:** Global monitoring and analytics.

## Folder Structure
- `/static`: CSS, JS, and 3D Assets (Logo, Hero Card, Wallet).
- `/templates`: HTML views (MVC pattern).
- `/models`: Database schema and logic.
- `app.py`: Main application entry point.

---
*VELA - Financial Elegance.*
