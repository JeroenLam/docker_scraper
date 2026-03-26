"""
Weather scraper example that fetches weather data.
"""

import sys

sys.path.insert(0, "/app")

from base_scraper import BaseScraper
from typing import Dict, Any
import requests
from datetime import datetime


class WeatherScraper(BaseScraper):
    """
    Scraper that fetches weather data from Open-Meteo API (no API key required).
    Demonstrates a more realistic scraper implementation.
    """

    def __init__(
        self,
        output_path: str = "/app/output",
        latitude: str = "52.52",
        longitude: str = "13.40",
        **kwargs,
    ):
        """
        Initialize the weather scraper.

        Args:
            output_path: Directory where output will be saved
            latitude: Latitude for weather data
            longitude: Longitude for weather data
        """
        super().__init__(output_path=output_path, **kwargs)
        self.latitude = latitude
        self.longitude = longitude

    def get_config_schema(self) -> Dict[str, Any]:
        """Define configurable parameters for this scraper."""
        return {
            "latitude": {
                "type": "string",
                "default": "52.52",
                "description": "Latitude coordinate",
            },
            "longitude": {
                "type": "string",
                "default": "13.40",
                "description": "Longitude coordinate",
            },
        }

    def run(self) -> bool:
        """
        Execute the weather scraper.

        Returns:
            True if successful, False otherwise
        """
        try:
            url = "https://api.open-meteo.com/v1/forecast"
            params = {
                "latitude": self.latitude,
                "longitude": self.longitude,
                "current": "temperature_2m,weather_code,wind_speed_10m",
            }

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()

            data = {
                "timestamp": datetime.now().isoformat(),
                "location": {"latitude": self.latitude, "longitude": self.longitude},
                "weather": response.json(),
            }

            self.save_output(data, f"{self.name}_output.json")
            return True
        except Exception as e:
            self.last_error = str(e)
            return False
