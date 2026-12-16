import io
import os
import sys
from pathlib import Path
from urllib.parse import urlsplit, urlunsplit
from zoneinfo import available_timezones

import pandas as pd
import requests

"""A simple script to fetch and visualize weather data"""

"""Declares each constant variables"""
BASE_DIR = Path(__file__).resolve().parent
CSV_PATH = BASE_DIR / "weather_data.csv"
CHART_PATH = BASE_DIR / "temperature_chart.png"

DEFAULT_API_URL = "https://api.open-meteo.com/v1/forecast"
GEOCODING_URL = "https://geocoding-api.open-meteo.com/v1/search"

CITIES = [
    {"City": "New York", "Latitude": 40.7128, "Longitude": -74.0060},
    {"City": "Tokyo", "Latitude": 35.6895, "Longitude": 139.6917},
    {"City": "London", "Latitude": 51.5074, "Longitude": -0.1278},
    {"City": "Paris", "Latitude": 48.8566, "Longitude": 2.3522},
    {"City": "Berlin", "Latitude": 52.5200, "Longitude": 13.4050},
    {"City": "Sydney", "Latitude": -33.8688, "Longitude": 151.2093},
    {"City": "Mumbai", "Latitude": 19.0760, "Longitude": 72.8777},
    {"City": "Cape Town", "Latitude": -33.9249, "Longitude": 18.4241},
    {"City": "Moscow", "Latitude": 55.7558, "Longitude": 37.6173},
    {"City": "Rio de Janeiro", "Latitude": -22.9068, "Longitude": -43.1729},
]

"""Start dotenv"""
try:
    from dotenv import load_dotenv

    load_dotenv(BASE_DIR / ".env")
except ImportError:
    pass


def load_api_url():
    """Load the API URL, getting from environment"""
    raw = (os.getenv("API_URL") or DEFAULT_API_URL).strip()
    parts = urlsplit(raw)
    if parts.scheme and parts.netloc:
        path = parts.path or "/v1/forecast"
        return urlunsplit((parts.scheme, parts.netloc, path, "", ""))
    return DEFAULT_API_URL


class API:
    def __init__(self, url):
        self.url = url
        self.session = requests.Session()

    def get_current_weather(self, city):
        """Fetch the OpenMeteo Weather forecast route to get data from each city"""
        params = {
            "latitude": city["Latitude"],
            "longitude": city["Longitude"],
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "wind_speed_unit": "ms",
            "timezone": "auto",
        }
        response = self.session.get(self.url, params=params, timeout=15)
        response.raise_for_status()
        current = response.json().get("current") or {}

        required = ("temperature_2m", "relative_humidity_2m", "wind_speed_10m")
        missing = [field for field in required if field not in current]
        if missing:
            raise ValueError(f"Resposta sem os campos: {', '.join(missing)}")
        return {
            "City": city["City"],
            "Temperature (C)": current["temperature_2m"],
            "Humidity (%)": current["relative_humidity_2m"],
            "Wind Speed (m/s)": current["wind_speed_10m"],
            "Observed At": current.get("time", ""),
        }

    def geocode(self, name):
        """Fetch coordinates for a city name on Open-Meteo Geocoding API"""
        params = {"name": name, "count": 1, "language": "pt", "format": "json"}
        try:
            response = self.session.get(GEOCODING_URL, params=params, timeout=15)
            response.raise_for_status()
            results = response.json().get("results") or []
        except (requests.RequestException, ValueError):
            return None

        if not results:
            return None

        first = results[0]
        latitude = first.get("latitude")
        longitude = first.get("longitude")
        if latitude is None or longitude is None:
            return None
        return {"City": name, "Latitude": latitude, "Longitude": longitude}


def resolve_cities(names, api):
    """Resolve cities from arguments or use default"""
    if not names:
        return CITIES

    known = {city["City"].lower(): city for city in CITIES}
    resolved = []
    unknown = []

    for name in names:
        city = known.get(name.strip().lower())
        if city is None:
            city = api.geocode(name)
        if city is None:
            unknown.append(name)
        else:
            resolved.append(city)

    if unknown:
        available = ", ".join(city["City"] for city in CITIES)
        raise SystemExit(
            f"No {'city' if len(names) == 1 else 'cities'} finded: {','.join(unknown)}.\n"
            f"Preseted cities: {available}"
        )
    return resolved


def build_dataframe(rows):
    """Build a dataframe from the rows from the API"""
    df = pd.DataFrame(rows)

    df["Temperature (F)"] = df["Temperature (C)"] * 9 / 5 + 32
    df["Wind Speed (mph)"] = df["Wind Speed (m/s)"] * 2.23694

    df = df[
        [
            "City",
            "Temperature (C)",
            "Temperature (F)",
            "Humidity (%)",
            "Wind Speed (m/s)",
            "Wind Speed (mph)",
            "Observed At",
        ]
    ]

    df["Temperature (C)"] = df["Temperature (C)"].round(1)
    df["Temperature (F)"] = df["Temperature (F)"].round(1)
    df["Wind Speed (m/s)"] = df["Wind Speed (m/s)"].round(1)
    df["Wind Speed (mph)"] = df["Wind Speed (mph)"].round(1)
    df["Humidity (%)"] = df["Humidity (%)"].round().astype(int)

    return df.sort_values("Temperature (C)", ascending=False).reset_index(drop=True)


def print_summary(df):
    """Print summary of weather data dataframe"""
    print("\nActual Weather (ordered by temperature):")
    print(df.to_string(index=False))

    print("\nTop 3 hottest cities:")
    hottest = df.nlargest(3, "Temperature (C)")
    print(
        hottest[["City", "Temperature (C)", "Temperature (F)"]].to_string(index=False)
    )

    print("\nTop 3 low humidity cities:")
    driest = df.nsmallest(3, "Humidity (%)")
    print(driest[["City", "Humidity (%)"]].to_string(index=False))

    print(f"\nAverage temperature: {df['Temperature (C)'].mean():.1f} C")


def render_temperature_chart(df):
    """Render temperature chart with matplotlib and return figure"""
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise RuntimeError(
            "matplotlib installed. Try run: pip install matplotlib"
        ) from exc

    chart_df = df.sort_values("Temperature (C)")
    height = max(3.0, 0.45 * len(chart_df) + 1.5)
    fig, ax = plt.subplots(figsize=(10, height))
    bars = ax.barh(chart_df["City"], chart_df["Temperature (C)"], color="#4c78a8")

    for bar, value in zip(bars, chart_df["Temperature (C)"]):
        offset = 0.2 if value >= 0 else -0.2
        align = "left" if value >= 0 else "right"
        ax.text(
            bar.get_width() + offset,
            bar.get_y() + bar.get_height() / 2,
            f"{value:.1f} C",
            va="center",
            ha=align,
            fontsize=8,
        )

    ax.set_title("Actual temperature by city")
    ax.set_xlabel("Temperature (C)")
    ax.margins(x=0.15)
    fig.tight_layout()

    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", dpi=120)
    plt.close(fig)
    buffer.seek(0)
    return buffer


class CLI:
    def __init__(self, api):
        self.api = api

    def help(self):
        """Help command"""
        print(
            "Useo:\n"
            '  python main.py fetch [--cities "Tokyo,London"]  '
            "Search data, process and save in weather_data.csv\n"
            '  python main.py plot  [--cities "Tokyo,London"]  '
            "Generate temperature_chart.png (use the CSV if it exists)\n"
            "  python main.py serve                            "
            "Start server HTTP with table, plot and CSV exportable\n"
            "  python main.py help                             Show help\n"
            "\nWithout --cities, use default cities preseted.\n"
            "Cities out of list, is geocoded automatically."
        )

    def fetch(self, city_names=None):
        """Fetch data and save in CSV and print summary"""
        cities = resolve_cities(city_names, self.api)
        rows = []

        for city in cities:
            try:
                rows.append(self.api.get_current_weather(city))
                print(f"[ok] {city['City']}")
            except (requests.RequestException, ValueError) as exc:
                print(f"[erro] {city['City']}: {exc}", file=sys.stderr)

        if not rows:
            print("No data obtained from API.", file=sys.stderr)
            return None

        df = build_dataframe(rows)
        print_summary(df)
        df.to_csv(CSV_PATH, index=False, encoding="utf-8")
        print(f"\nCSV saved at: {CSV_PATH}")
        return df

    def get_dataframe(self, city_names=None):
        """Get dataframe for plotting"""
        if city_names or not CSV_PATH.exists():
            return self.fetch(city_names)
        return pd.read_csv(CSV_PATH)

    def plot(self, city_names=None):
        """Plot temperature chart for a set of cities."""
        df = self.get_dataframe(city_names)
        if df is None:
            return None
        try:
            buffer = render_temperature_chart(df)
        except RuntimeError as exc:
            print(exc, file=sys.stderr)
            return None

        CHART_PATH.write_bytes(buffer.getvalue())
        print(f"Plot saved at {CHART_PATH}")
        return df

    def serve(self):
        """Serve a local server for weather data and visualization"""
        if not CSV_PATH.exists() and self.fetch() is None:
            return

        try:
            from flask import Flask, Response, send_file
        except ImportError:
            print("Flask not installed. Try run: pip install flask")
            return

        app = Flask(__name__)

        @app.get("/")
        def index():
            """Index page with weather data"""
            df = pd.read_csv(CSV_PATH)
            table = df.to_html(index=False, border=0, escape=True)
            return f"""<!doctype html>
           <html lang="pt-br">
           <head><meta charset="utf-8"><title>Actual Weather</title></head>
           <body>
           <h1>Actual Weather by city</h1>
           {table}
           <p><img src="/chart.png" alt="Temperature Plot" style="max-width:100%"></p>
           <p><a href="/weather_data.csv">Download weather_data.csv</a></p>
           </body>
           </html>"""

        @app.get("/chart.png")
        def chart():
            """Temperature chart by city as PNG"""
            df = pd.read_csv(CSV_PATH)
            try:
                buffer = render_temperature_chart(df)
            except RuntimeError as exc:
                return Response(str(exc), status=503, mimetype="text/plain")
            return send_file(buffer, mimetype="image/png")

        @app.get("/weather_data.csv")
        def weather_csv():
            """Weather data as CSV to download"""
            return send_file(
                CSV_PATH,
                mimetype="text/csv",
                as_attachment=True,
                download_name="weather_data.csv",
            )

        print("Server started at http://127.0.0.1:5000")
        print("Endpoints: /, /chart.png, /weather_data.csv")
        app.run(host="127.0.0.1", port=5000)


def parse_city_option(args):
    """Parse cities option from CLI args"""
    raw_names = None
    for i, arg in enumerate(args):
        if arg == "--cities":
            if i + 1 >= len(args):
                raise SystemExit(
                    "Add cities after --cities. Example: --cities London,Paris"
                )
            raw_names = " ".join(args[i + 1 :])
            break
        if arg.startswith("--cities="):
            raw_names = arg.split("=", 1)[1]
            break
    if raw_names is None:
        return None

    names = [name.strip() for name in raw_names.split(",") if name.strip()]
    if not names:
        raise SystemExit("Add at least one city to --cities ")
    return names


def main(argv=None):
    """Main entry point for the application"""
    argv = sys.argv[1:] if argv is None else argv
    cli = CLI(API(load_api_url()))

    if not argv or argv[0] in {"help", "-h", "--help"}:
        cli.help()
        return 0
    command, rest = argv[0], argv[1:]

    if command == "fetch":
        city_names = parse_city_option(rest)
        return 0 if cli.fetch(city_names) is not None else 1

    if command == "plot":
        city_names = parse_city_option(rest)
        return 0 if cli.plot(city_names) is not None else 1

    if command == "serve":
        cli.serve()
        return 0

    print(f"Unknown Command: {command}")
    cli.help()
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
