# main.py
from flask import Flask, render_template, request
import requests
import os
import re

app = Flask(__name__)

# Recommended: set your API key as an environment variable in production.
# For local/testing you can keep a literal string here, but don't commit to public repos.
API_KEY = os.getenv("OPENWEATHER_API_KEY", "121870a319a76e4e2aeac9d6dfe7dfa4")

# Simple sanity check for API key format (OpenWeather keys are hex-like)
def has_api_key():
    return bool(API_KEY and re.fullmatch(r"[0-9a-fA-F]{32,}", API_KEY))

@app.route("/")
def home():
    if not has_api_key():
        return render_template("index.html", error="API key not configured. Set OPENWEATHER_API_KEY.")
    return render_template("index.html")

@app.route("/get_weather", methods=["POST"])
def get_weather():
    if not has_api_key():
        return render_template("index.html", error="API key not configured. Set OPENWEATHER_API_KEY.")

    city = request.form.get("city", "").strip()

    # Validate the input city name: letters, spaces, hyphens, and apostrophes allowed
    if not city or not validate_city_name(city):
        return render_template("index.html", error="Please enter a valid city name!")

    # Use HTTPS (port 443) to avoid common outbound port-80 blocking issues
    base_url = "https://api.openweathermap.org/data/2.5/weather"
    params = {
        "q": city,
        "appid": API_KEY,
        "units": "metric"  # For temperature in Celsius
    }

    try:
        # short timeout to avoid hanging the Flask dev server
        response = requests.get(base_url, params=params, timeout=10)
    except requests.exceptions.Timeout:
        return render_template("index.html", error="Request timed out. Check your network and try again.")
    except requests.exceptions.ConnectionError:
        return render_template("index.html", error="Network error: Unable to connect to OpenWeatherMap.")
    except requests.exceptions.RequestException as e:
        # Generic catch-all for Requests exceptions
        return render_template("index.html", error=f"Network error: {e}")

    # Handle HTTP responses
    if response.status_code == 200:
        try:
            data = response.json()
            weather = {
                "city": data.get("name", city),
                "description": data["weather"][0]["description"],
                "temperature": data["main"]["temp"],
                "humidity": data["main"]["humidity"],
                "wind_speed": data["wind"]["speed"],
                # Use https for icon URL too
                "icon": f"https://openweathermap.org/img/wn/{data['weather'][0]['icon']}@2x.png"
            }
            return render_template("index.html", weather=weather)
        except (KeyError, ValueError):
            return render_template("index.html", error="Unexpected response format from weather service.")
    elif response.status_code == 401:
        return render_template("index.html", error="Invalid API key for OpenWeatherMap. Check your key.")
    elif response.status_code == 404:
        return render_template("index.html", error="City not found! Please check the name.")
    elif response.status_code == 429:
        return render_template("index.html", error="API rate limit exceeded. Try again later.")
    else:
        return render_template("index.html", error=f"OpenWeather error: {response.status_code}.")

def validate_city_name(city):
    """
    Validates the city name input.
    Allows alphabetic characters, spaces, hyphens, and apostrophes.
    Requires at least 2 characters (letters).
    """
    # strip surrounding spaces, then allow letters, spaces, hyphens, apostrophes
    city = city.strip()
    if len(city) < 2:
        return False
    return bool(re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ' -]+", city))

if __name__ == "__main__":
    # For development only. In production use a proper WSGI server.
    app.run(debug=True)
