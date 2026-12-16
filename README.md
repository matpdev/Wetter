# Wetter

A simple CLI script that fetches current weather data for a list of cities from [Open-Meteo](https://open-meteo.com/), saves it to CSV, prints a summary, generates a temperature chart, and can serve the results in a local web page.

## Requirements

- Python 3.9+ (uses `zoneinfo`, available in the standard library)
- Internet access to reach the Open-Meteo API

## Setup

1. (Optional but recommended) Create and activate a virtual environment:

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # On Windows: .venv\Scripts\activate
   ```

2. Install the dependencies:

   ```bash
   pip install -r requirements.txt
   ```

## Usage

Run commands from the project root:

```bash
python main.py help
```

### Fetch weather data

Fetches current weather for the default cities (or the ones you pass), prints a summary, and writes `weather_data.csv`:

```bash
python main.py fetch
python main.py fetch --cities "Tokyo,London"
python main.py fetch --cities "Rio de Janeiro,New York"
```

Cities not in the built-in list are resolved automatically through the Open-Meteo geocoding API.

### Generate a temperature chart

Reads `weather_data.csv` if it exists (or fetches fresh data if you pass `--cities`), and writes `temperature_chart.png`:

```bash
python main.py plot
python main.py plot --cities "Berlin,Paris,Sydney"
```

### Start the local web server

Serves a page with the weather table, the temperature chart, and a CSV download link at `http://127.0.0.1:5000`:

```bash
python main.py serve
```

Endpoints:

- `/` — table, chart image, and download link
- `/chart.png` — temperature chart image
- `/weather_data.csv` — current CSV data

## Configuration

You can optionally set `API_URL` in a `.env` file in the project root (or as an environment variable) to override the default Open-Meteo forecast endpoint:

```env
API_URL=https://api.open-meteo.com/v1/forecast
```

## Output files

- `weather_data.csv` — weather data for the fetched cities
- `temperature_chart.png` — temperature bar chart (created by `plot`)
