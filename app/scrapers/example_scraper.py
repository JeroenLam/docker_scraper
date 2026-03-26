"""
Example scraper that demonstrates the BaseScraper interface.
"""

import sys

sys.path.insert(0, "/app")

from base_scraper import BaseScraper
from typing import Dict, Any
import requests
from datetime import datetime


class ExampleScraper(BaseScraper):
    """
    Example scraper that fetches data from a public API.
    This scraper demonstrates how to implement a custom scraper.
    """

    def __init__(
        self,
        output_path: str = "/app/output",
        url: str = "https://jsonplaceholder.typicode.com/posts/1",
        **kwargs,
    ):
        """
        Initialize the example scraper.

        Args:
            output_path: Directory where output will be saved
            url: URL to fetch data from
        """
        super().__init__(output_path=output_path, **kwargs)
        self.url = url

    def get_config_schema(self) -> Dict[str, Any]:
        """Define configurable parameters for this scraper."""
        return {
            "url": {
                "type": "string",
                "default": "https://jsonplaceholder.typicode.com/posts/1",
                "description": "URL to fetch data from",
            }
        }

    def run(self) -> bool:
        """
        Execute the scraper.

        Returns:
            True if successful, False otherwise
        """
        try:
            response = requests.get(self.url, timeout=10)
            response.raise_for_status()

            data = {
                "timestamp": datetime.now().isoformat(),
                "url": self.url,
                "status_code": response.status_code,
                "data": response.json(),
            }

            self.save_output(data, f"{self.name}_output.json")
            return True
        except Exception as e:
            self.last_error = str(e)
            return False
