"""
Scraper Orchestrator - Discovers, manages, and schedules scrapers.
"""

import importlib.util
import inspect
import json
from pathlib import Path
from typing import Dict, List, Any, Optional, Type
from datetime import datetime, timedelta
import threading
import time
from base_scraper import BaseScraper


class ScraperOrchestrator:
    """
    Orchestrator that discovers and manages scrapers.
    Handles loading scrapers from the /app/scrapers folder and scheduling their execution.
    """

    def __init__(
        self,
        scrapers_dir: str = "/app/scrapers",
        config_file: str = "/app/config/scrapers_config.json",
    ):
        """
        Initialize the orchestrator.

        Args:
            scrapers_dir: Directory containing scraper modules
            config_file: Path to configuration file for scraper schedules
        """
        self.scrapers_dir = Path(scrapers_dir)
        self.config_file = Path(config_file)
        self.config_file.parent.mkdir(parents=True, exist_ok=True)

        self.scrapers: Dict[str, Type[BaseScraper]] = {}
        self.scraper_instances: Dict[str, BaseScraper] = {}
        self.schedules: Dict[str, Dict[str, Any]] = {}
        self.running_threads: Dict[str, threading.Thread] = {}
        self.stop_flags: Dict[str, threading.Event] = {}

        self._load_config()

    def discover_scrapers(self) -> Dict[str, Type[BaseScraper]]:
        """
        Discover all scrapers in the scrapers directory.

        Returns:
            Dictionary mapping scraper names to scraper classes
        """
        self.scrapers = {}

        if not self.scrapers_dir.exists():
            self.scrapers_dir.mkdir(parents=True, exist_ok=True)
            return self.scrapers

        for py_file in self.scrapers_dir.glob("*.py"):
            if py_file.name.startswith("_"):
                continue

            try:
                spec = importlib.util.spec_from_file_location(py_file.stem, py_file)
                if spec and spec.loader:
                    module = importlib.util.module_from_spec(spec)
                    spec.loader.exec_module(module)

                    # Find all BaseScraper subclasses in the module
                    for name, obj in inspect.getmembers(module):
                        if (
                            inspect.isclass(obj)
                            and issubclass(obj, BaseScraper)
                            and obj is not BaseScraper
                        ):
                            self.scrapers[obj.__name__] = obj
            except Exception as e:
                error_msg = f"Error loading scraper from {py_file.name}: {type(e).__name__}: {e}"
                print(error_msg)

        return self.scrapers

    def get_scraper_info(self, scraper_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a specific scraper.

        Args:
            scraper_name: Name of the scraper

        Returns:
            Dictionary with scraper metadata or None if not found
        """
        if scraper_name not in self.scrapers:
            return None

        scraper_class = self.scrapers[scraper_name]
        instance = scraper_class()

        return {
            "name": scraper_name,
            "description": instance.description,
            "config_schema": instance.get_config_schema(),
            "last_run": instance.last_run.isoformat() if instance.last_run else None,
            "last_error": instance.last_error,
        }

    def list_scrapers(self) -> List[Dict[str, Any]]:
        """
        List all discovered scrapers with their information.

        Returns:
            List of scraper information dictionaries
        """
        return [
            info
            for info in [
                self.get_scraper_info(name) for name in sorted(self.scrapers.keys())
            ]
            if info is not None
        ]

    def set_schedule(
        self,
        scraper_name: str,
        interval_minutes: int,
        config: Optional[Dict[str, Any]] = None,
    ) -> bool:
        """
        Set the schedule for a scraper.

        Args:
            scraper_name: Name of the scraper
            interval_minutes: How often to run the scraper (in minutes)
            config: Optional configuration parameters for the scraper

        Returns:
            True if successful, False otherwise
        """
        if scraper_name not in self.scrapers:
            return False

        self.schedules[scraper_name] = {
            "interval_minutes": interval_minutes,
            "config": config or {},
            "enabled": True,
            "last_run": None,
            "next_run": datetime.now().isoformat(),
        }

        self._save_config()
        return True

    def get_schedule(self, scraper_name: str) -> Optional[Dict[str, Any]]:
        """
        Get the schedule for a scraper.

        Args:
            scraper_name: Name of the scraper

        Returns:
            Schedule dictionary or None if not scheduled
        """
        return self.schedules.get(scraper_name)

    def list_schedules(self) -> Dict[str, Dict[str, Any]]:
        """
        List all scraper schedules.

        Returns:
            Dictionary mapping scraper names to their schedules
        """
        return self.schedules.copy()

    def run_scraper(
        self, scraper_name: str, config: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Run a scraper immediately.

        Args:
            scraper_name: Name of the scraper
            config: Optional configuration parameters

        Returns:
            Execution result dictionary
        """
        if scraper_name not in self.scrapers:
            return {"success": False, "error": f"Scraper '{scraper_name}' not found"}

        try:
            scraper_class = self.scrapers[scraper_name]
            instance = scraper_class(**(config or {}))
            result = instance.execute()

            # Update schedule if exists
            if scraper_name in self.schedules:
                self.schedules[scraper_name]["last_run"] = datetime.now().isoformat()
                self.schedules[scraper_name]["next_run"] = (
                    datetime.now()
                    + timedelta(
                        minutes=self.schedules[scraper_name]["interval_minutes"]
                    )
                ).isoformat()
                self._save_config()

            return result
        except Exception as e:
            return {"success": False, "error": str(e)}

    def start_scheduler(self):
        """Start the background scheduler thread."""
        scheduler_thread = threading.Thread(target=self._scheduler_loop, daemon=True)
        scheduler_thread.start()

    def _scheduler_loop(self):
        """Background loop that executes scheduled scrapers."""
        while True:
            try:
                now = datetime.now()

                for scraper_name, schedule in self.schedules.items():
                    if not schedule.get("enabled", True):
                        continue

                    next_run = datetime.fromisoformat(
                        schedule.get("next_run", now.isoformat())
                    )

                    if now >= next_run:
                        self.run_scraper(scraper_name, schedule.get("config"))

                time.sleep(60)  # Check every minute
            except Exception as e:
                print(f"Error in scheduler loop: {e}")
                time.sleep(60)

    def _load_config(self):
        """Load configuration from file."""
        if self.config_file.exists():
            try:
                with open(self.config_file, "r") as f:
                    config = json.load(f)
                    self.schedules = config.get("schedules", {})
            except Exception as e:
                print(f"Error loading config: {e}")

    def _save_config(self):
        """Save configuration to file."""
        try:
            config = {"schedules": self.schedules}
            with open(self.config_file, "w") as f:
                json.dump(config, f, indent=2, default=str)
        except Exception as e:
            print(f"Error saving config: {e}")
