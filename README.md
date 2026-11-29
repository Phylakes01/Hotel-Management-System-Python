# Hotel Management System (Python Desktop Application)

A desktop Hotel Management System built with **Python**, **CustomTkinter**, and **MySQL** for front-desk operations, room and reservation management, guest checkout with VAT receipt generation, reporting, and role-based user administration.

## Overview

`Hotel-Management-System-Python` provides a graphical desktop interface (`main.py`) backed by a MySQL database (`hotel_db.sql`). It supports `admin` and `staff` accounts, persistent local login sessions, Gmail SMTP notifications and OTP-based password resets, housekeeping status tracking (`Cleaning Required`), and CSV/receipt exports.

## Features

- **Authentication & Session Management (`auth_ui.py`, `session_manager.py`)**
  - Login via username or email, with automatic session restoration (`session.json`) across app restarts.
  - Role-based account registration (`staff` and `admin` roles, with an admin registration key check).
  - Forgot Password flow using 6-digit email OTP verification via Gmail SMTP, plus welcome and password-reset confirmation emails.
  - Built-in Email Configuration screen (`email_config.json`) to set and test Gmail SMTP credentials.
- **Front Desk & Booking Operations (`dashboard_ui.py`, `database.py`)**
  - Direct walk-in check-in, advance reservations, and reservation-to-check-in conversion or cancellation.
  - Automatic cancellation of expired reservations past their `expected_checkin` date (`check_and_cancel_expired_reservations`).
  - Timezone-aware check-in/check-out tracking in `Asia/Manila` (`pytz`).
  - Guest check-out with stay duration calculation, 12% VAT breakdown, automated room transition to `Cleaning Required`, and housekeeping mark-as-clean workflow.
- **Rooms, Users & Receipts (`dashboard_ui.py`)**
  - Room inventory CRUD and search (Standard, Deluxe, Budget room types, pricing, and status tracking).
  - User management with role filtering, search, profile updates, and password management.
  - Receipt viewer with print/PDF export and full receipt archive (`receipts` table).
- **History, Analytics & Preferences (`dashboard_ui.py`, `hotel_db.sql`)**
  - Booking history with search, date-range filtering, and CSV export.
  - Revenue and occupancy reporting backed by SQL views (`customer_statistics`, `daily_occupancy`, `monthly_earnings`, `room_revenue`) and CSV export.
  - User preferences for Light/Dark/System appearance themes and default dashboard view.

## Tech Stack

- **Language:** Python 3
- **GUI Framework:** `customtkinter==5.2.2`, `tkinter`, `CTkTable==1.1`, `tkcalendar==1.6.1`, `pillow==11.3.0`
- **Database:** MySQL / MariaDB via `mysql-connector-python==9.5.0`
- **Utilities & Data:** `pytz==2025.2`, `pandas==2.3.0`, `numpy==2.3.1`, `python-dateutil==2.9.0.post0`, `smtplib` (standard library)

## Project Structure

```text
Hotel-Management-System-Python/
├── main.py                     # Application entry point and session bootstrap
├── auth_ui.py                  # Login, registration, OTP password reset, and email setup UI
├── dashboard_ui.py             # Main dashboard, front desk, rooms, users, receipts, and reports UI
├── database.py                 # MySQL connection and CRUD / checkout / analytics queries
├── session_manager.py          # Local session persistence helper
├── setup_email.py              # CLI helper printing Gmail App Password setup instructions
├── hotel_db.sql                # MySQL schema, triggers, stored procedures, views, and sample data
├── email_config.example.json   # Template for Gmail SMTP configuration
├── requirements.txt            # Python dependencies
└── .gitignore                  # Excludes local credentials, session files, and cache artifacts
```

## Database Setup

1. Ensure **MySQL** or **MariaDB** (e.g., via XAMPP or MySQL Server) is installed and running locally.
2. Create a database named `hotel_db`:
   ```sql
   CREATE DATABASE hotel_db;
   ```
3. Import `hotel_db.sql` into `hotel_db` using phpMyAdmin or the MySQL CLI:
   ```bash
   mysql -u root -p hotel_db < hotel_db.sql
   ```
4. Verify or update `DB_CONFIG` in `database.py` to match your local MySQL credentials:
   ```python
   DB_CONFIG = {
       'host': 'localhost',
       'user': 'root',
       'password': '',
       'database': 'hotel_db'
   }
   ```
5. *(Note)* Sample seed data in `hotel_db.sql` includes a demo `admin` account (`username: admin`). Update or replace demo credentials before any non-local deployment.

## Email Configuration (Optional — for OTP Password Reset & Notifications)

1. Copy the example configuration file:
   ```bash
   cp email_config.example.json email_config.json
   ```
   *(On PowerShell: `Copy-Item email_config.example.json email_config.json`)*
2. Edit `email_config.json` with your Gmail address and a 16-character **Google App Password** (requires 2-Step Verification enabled on your Google Account):
   ```json
   {
       "email": "your-email@example.com",
       "password": "YOUR_APP_PASSWORD",
       "enabled": true
   }
   ```
   Alternatively, run `python setup_email.py` for step-by-step instructions or configure it directly inside the app via **Configure Email Settings** on the login screen.

## Running the App

1. *(Recommended)* Create and activate a virtual environment:
   ```bash
   python -m venv .venv
   # Windows PowerShell:
   .venv\Scripts\Activate.ps1
   # macOS / Linux:
   source .venv/bin/activate
   ```
2. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Launch the application:
   ```bash
   python main.py
   ```
