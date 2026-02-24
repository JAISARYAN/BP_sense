# BP Sense - Blood Pressure Monitoring Application

A beautiful, user-friendly web application for tracking and monitoring blood pressure readings with professional health reports.

## Features

- **User Authentication**: Secure registration and login system with password hashing
- **Blood Pressure Tracking**: Easy-to-use interface to log blood pressure readings with systolic, diastolic, and pulse measurements
- **Interactive Dashboard**: Beautiful dashboard with:
  - BP Trend charts showing systolic and diastolic trends
  - Key metrics display (Latest, Average, Status)
  - Color-coded BP status (Green/Orange/Red)
  - Reading history with timestamps
- **Medication Reminders**: Set and track medication reminders with browser notifications
- **Professional PDF Reports**: Generate beautiful 2-page weekly reports including:
  - Summary metrics and health status
  - Personalized health recommendations
  - Detailed readings table
  - BP category reference guide
- **Responsive Design**: Works seamlessly on desktop and mobile devices

## Tech Stack

- **Backend**: Flask (Python)
- **Database**: SQLite3
- **Frontend**: HTML, CSS, JavaScript
- **Charts**: Chart.js
- **PDF Generation**: ReportLab
- **Security**: SHA-256 password hashing

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/bp_sense.git
cd bp_sense
```

2. Install dependencies:
```bash
pip install flask reportlab matplotlib
```

3. Run the application:
```bash
python app.py
```

4. Open your browser and navigate to `http://127.0.0.1:5000`

## Default Credentials (Demo)

The app includes demo credentials for testing:
- Email: demo@example.com
- Password: demo123

## Project Structure

```
bp_sense/
├── app.py                 # Main Flask application
├── requirements.txt       # Python dependencies
├── templates/
│   ├── index.html        # Dashboard
│   ├── login.html        # Login page
│   └── register.html     # Registration page
├── static/
│   ├── style.css         # Styling
│   └── main.js           # Frontend logic
└── bpsense.db            # SQLite database (auto-created)
```

## Usage

1. Register a new account or login with demo credentials
2. Add blood pressure readings using the easy-to-use form
3. View your BP trends on the interactive chart
4. Set medication reminders with notifications
5. Download weekly health reports in PDF format

## Health Categories

- **Normal**: < 120/80 mmHg
- **Elevated**: 120-139 / 80-89 mmHg
- **High Stage 1**: 140-159 / 90-99 mmHg
- **High Stage 2**: ≥ 160 / ≥ 100 mmHg

## Features Coming Soon

- Email notifications
- Multi-user family support
- Doctor sharing features
- Data export options
- Advanced analytics

## License

MIT License

## Author

Created with ❤️ for health-conscious individuals

---

**Disclaimer**: This application is for personal health tracking only and should not replace professional medical advice. Always consult with a healthcare provider for medical concerns.
