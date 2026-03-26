"""
Base class for all scrapers.
All scrapers should inherit from this class and implement the run() method.
"""

from abc import ABC, abstractmethod
from pathlib import Path
from typing import Any, Dict, Optional
import json
from datetime import datetime


class BaseScraper(ABC):
    """
    Abstract base class for all scrapers.

    Scrapers should inherit from this class and implement the run() method.
    The __init__ method should accept configurable parameters that can be
    modified through the web UI.
    """

    def __init__(self, output_path: str = "/app/output", **kwargs):
        """
        Initialize the scraper.

        Args:
            output_path: Directory where scraper output will be saved
            **kwargs: Additional configuration parameters specific to the scraper
        """
        self.output_path = Path(output_path)
        self.output_path.mkdir(parents=True, exist_ok=True)
        self.config = kwargs
        self.last_run: Optional[datetime] = None
        self.last_error: Optional[str] = None

    @property
    def name(self) -> str:
        """Return the name of the scraper (class name)."""
        return self.__class__.__name__

    @property
    def description(self) -> str:
        """Return a description of the scraper. Override in subclass."""
        return self.__class__.__doc__ or "No description provided"

    def get_config_schema(self) -> Dict[str, Any]:
        """
        Return the configuration schema for this scraper.
        Override this method to define configurable parameters.

        Returns:
            Dictionary with parameter names as keys and their metadata as values.
            Example:
            {
                "url": {"type": "string", "default": "https://example.com"},
                "timeout": {"type": "integer", "default": 30}
            }
        """
        return {}

    def save_output(self, data: Any, filename: Optional[str] = None) -> Path:
        """
        Save scraper output to a file.

        Args:
            data: Data to save (will be JSON serialized)
            filename: Optional filename. If not provided, uses timestamp.

        Returns:
            Path to the saved file
        """
        if filename is None:
            filename = f"{self.name}_{datetime.now().isoformat()}.json"

        output_file = self.output_path / filename
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w") as f:
            json.dump(data, f, indent=2, default=str)

        return output_file

    @abstractmethod
    def run(self) -> bool:
        """
        Execute the scraper.

        Returns:
            True if successful, False otherwise
        """
        pass

    def execute(self) -> Dict[str, Any]:
        """
        Execute the scraper and track execution metadata.

        Returns:
            Dictionary with execution results
        """
        try:
            self.last_run = datetime.now()
            success = self.run()
            return {
                "success": success,
                "timestamp": self.last_run.isoformat(),
                "error": None,
            }
        except Exception as e:
            self.last_error = str(e)
            return {
                "success": False,
                "timestamp": datetime.now().isoformat(),
                "error": str(e),
            }
