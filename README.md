# Attendance Margin Calculator

A clean, responsive web application that helps students calculate their exact **attendance percentage**, **safe bunk margin** (how many classes they can skip), and **recovery classes needed** to stay above their minimum attendance target.

Built with **Python + Flask** and a responsive **HTML / CSS / Vanilla JavaScript** frontend, using exact rational arithmetic (`fractions.Fraction`) so boundary percentages like `75.00%` never suffer floating-point rounding bugs.

## Features

- **Quick Attendance Calculator**
  - Instant percentage gauge ring with color-coded status badges (*Safe Buffer*, *On Track*, *Right on Edge*, *Needs Catch-Up*, *Below Target*, *Unreachable*).
  - Exact **Safe to Skip (Bunk Margin)** and **Must Attend (Recovery)** calculations.
  - One-click target presets (`65%`, `70%`, `75%`, `80%`, `85%`, `90%`) or custom target (`1%`–`100%`).
  - Handles edge cases gracefully: `0` conducted classes, exact boundary percentages, and mathematically unreachable `100%` targets.
- **Interactive What-If Simulator**
  - Slider to preview your projected attendance if you attend or miss the next `1`–`20` classes.
- **Multi-Subject Semester Tracker**
  - Add, remove, and track multiple subjects with live per-subject margin badges and progress bars.
  - One-click **`+1 P`** (present) and **`+1 A`** (absent) quick logging.
  - Overall semester attendance dashboard (*overall %*, *total classes*, *subjects meeting target*, *subjects at risk*).
  - **Load Sample Semester** button for instant exploration, **CSV Export**, and automatic browser persistence via `localStorage`.
- **Responsive UI, Dark/Light Theme & Validation**
  - Mobile-friendly layout with persistent theme toggle.
  - Client- and server-side input validation with clear inline error messages and security headers.

## Math Behind the Calculator

Given classes attended ($A$), total classes conducted ($N$), and target ratio ($T = \text{target} / 100$):

- **Safe Bunk Margin** (when $A / N \ge T$ and $T < 1$):
  $$x = \left\lfloor \frac{A - T \cdot N}{T} \right\rfloor$$
- **Recovery Needed** (when $A / N < T$ and $T < 1$):
  $$y = \left\lceil \frac{T \cdot N - A}{1 - T} \right\rceil$$

## Project Structure

```text
web-application-development/
├── app.py                  # Flask server, API routes, .env loader, error handlers
├── calculator.py           # Exact rational margin engine & validation logic
├── requirements.txt        # Python dependencies
├── .env.example            # Environment variable placeholders
├── .gitignore              # Git ignore rules
├── templates/
│   └── index.html          # Responsive single-page UI
├── static/
│   ├── css/
│   │   └── styles.css      # Light/dark design system & layout styles
│   └── js/
│       └── app.js          # Calculator, simulator, tracker, CSV export, storage
└── tests/
    └── test_app.py         # Unit & API integration tests
```

## Local Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/ashwini26cse/web-application-development.git
   cd web-application-development
   ```

2. **Create and activate a virtual environment (recommended)**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # macOS / Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment variables (optional)**
   ```bash
   cp .env.example .env
   ```

5. **Run the application**
   ```bash
   python app.py
   ```
   Open [http://127.0.0.1:5000](http://127.0.0.1:5000) in your browser.

## Environment Variables

| Variable | Default | Description |
| --- | --- | --- |
| `HOST` | `127.0.0.1` | Host interface for Flask |
| `PORT` | `5000` | Port to listen on |
| `FLASK_DEBUG` | `false` | Enable Flask debug mode (`true` / `false`) |
| `FLASK_SECRET_KEY` | `dev-local-change-me` | Secret key for Flask sessions |
| `DEFAULT_TARGET_PERCENT` | `75` | Default target attendance percentage (`1`–`100`) |

> Never commit your `.env` file or hardcode secret keys in source code.

## API Endpoints

- `GET /api/health` — Returns server status and default target.
- `GET /api/presets` — Returns sample semester subjects for quick testing.
- `POST /api/calculate` — Validates `{ subject, attended, total, target }` and returns exact margin, recovery classes, status, advice, and what-if projections.
- `POST /api/summary` — Validates `{ subjects: [...] }` and returns aggregated semester metrics plus per-subject results.

## Running Tests

```bash
python -m unittest discover -s tests -v
```

## License

MIT License
