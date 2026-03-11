# SEO Audit Dashboard

A professional, self-contained SEO audit tool built with Flask and BeautifulSoup4.
Enter any public URL to receive a detailed, scored report covering nine SEO categories.

## Screenshot description

**Homepage:** Dark-themed dashboard with a large hero section. A URL input bar sits
beside a live preview card showing an 87/100 SEO score ring and five animated
progress bars demonstrating the tool's output style.

**Report page:** Full audit results displayed as:
- A large SVG ring showing the overall score (0–100) and letter grade (A–F)
- A horizontal bar chart for all nine categories (colour-coded green / amber / red)
- A numbered list of prioritised, actionable recommendations
- Nine detail cards (one per category) showing specific findings, counts, and issues

## Features

| Category | Checks |
|---|---|
| Title Tag | Presence, length (50–60 chars ideal) |
| Meta Description | Presence, length (150–160 chars ideal) |
| Heading Structure | H1 count, H2–H6 presence |
| Image Optimisation | Missing alt attributes |
| Link Profile | Internal / external link counts |
| Page Speed | Server response time heuristic |
| Content Quality | Word count, reading time, keyword density |
| URL Structure | HTTPS, lowercase, hyphens, depth |
| Technical SEO | Canonical, viewport, Open Graph, robots.txt, lang attribute |

## Setup

### Prerequisites

- Python 3.9+
- pip

### Installation

```bash
# Clone / copy the project folder, then:
cd seo-audit-dashboard-skill

# Create and activate a virtual environment (recommended)
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Run the development server
python app.py
```

The app will be available at **http://localhost:5000**.

### Production

For production use, run behind a WSGI server:

```bash
pip install gunicorn
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

## Project structure

```
seo-audit-dashboard-skill/
├── app.py              # Flask routes and in-memory result store
├── seo_analyzer.py     # Core crawl-and-analyse logic
├── requirements.txt
├── .gitignore
├── README.md
├── templates/
│   ├── index.html      # Homepage with URL input form
│   └── report.html     # Detailed SEO report dashboard
└── static/
    ├── style.css       # Dark-theme, responsive CSS (flexbox/grid)
    └── script.js       # Bar/ring animations, form spinner
```

## Notes

- No database or external API keys required.
- Results are stored in-memory (up to 200 entries); they are lost on server restart.
- The tool respects `robots.txt` checking as a passive HTTP GET – it does not obey
  crawl-delay directives beyond the default 15 s request timeout.
