# Scraper Orchestrator

A flexible, extensible scraper orchestration system built with Python and Docker. Easily add new scrapers and manage their execution schedules through a web UI.

## Features

- 🔧 **Flexible Scraper Framework**: Base class for easy scraper implementation
- 🎯 **Auto-Discovery**: Automatically discovers scrapers in the `/app/scrapers` folder
- 🌐 **Web UI**: Beautiful dashboard to manage scrapers and configure schedules
- ⏰ **Scheduling**: Set custom intervals for scraper execution (like cron jobs)
- 🐳 **Docker Ready**: Complete Docker and docker-compose setup
- 📊 **Configuration Management**: Persist scraper configurations and schedules
- 🚀 **Easy Extension**: Add new scrapers by simply creating new Python files

## Project Structure

```
docker_scraper/
├── app/
│   ├── base_scraper.py          # Base class for all scrapers
│   ├── orchestrator.py          # Orchestrator that manages scrapers
│   ├── web_ui.py                # Flask web application
│   ├── requirements.txt          # Python dependencies
│   ├── templates/
│   │   └── index.html           # Web UI dashboard
│   ├── scrapers/                # Folder for scraper implementations
│   │   ├── __init__.py
│   │   ├── example_scraper.py   # Example scraper
│   │   └── weather_scraper.py   # Weather scraper example
│   ├── output/                  # Scraper output files (created at runtime)
│   └── config/                  # Configuration files (created at runtime)
├── Dockerfile                   # Docker image definition
├── docker-compose.yaml          # Docker Compose configuration
└── README.md                    # This file
```

## Quick Start

### Using Docker Compose (Recommended)

1. **Clone or navigate to the project directory**:
   ```bash
   cd docker_scraper
   ```

2. **Build and start the container**:
   ```bash
   docker-compose up -d
   ```

3. **Access the web UI**:
   Open your browser and navigate to `http://localhost:5000`

4. **Stop the container**:
   ```bash
   docker-compose down
   ```

### Local Development (Without Docker)

1. **Install Python 3.11+**

2. **Install dependencies**:
   ```bash
   pip install -r app/requirements.txt
   ```

3. **Run the application**:
   ```bash
   cd app
   python web_ui.py
   ```

4. **Access the web UI**:
   Open your browser and navigate to `http://localhost:5000`

## Creating a New Scraper

### Step 1: Create a Scraper File

Create a new Python file in the `app/scrapers/` directory. For example, `app/scrapers/my_scraper.py`:

```python
import sys
sys.path.insert(0, '/app')

from base_scraper import BaseScraper
from typing import Dict, Any
import requests
from datetime import datetime


class MyScraper(BaseScraper):
    """
    My custom scraper that fetches data from an API.
    """
    
    def __init__(self, output_path: str = "/app/output", api_url: str = "https://api.example.com", **kwargs):
        """
        Initialize the scraper.
        
        Args:
            output_path: Directory where output will be saved
            api_url: URL of the API to scrape
        """
        super().__init__(output_path=output_path, **kwargs)
        self.api_url = api_url
    
    def get_config_schema(self) -> Dict[str, Any]:
        """Define configurable parameters for this scraper."""
        return {
            "api_url": {
                "type": "string",
                "default": "https://api.example.com",
                "description": "URL of the API to scrape"
            }
        }
    
    def run(self) -> bool:
        """
        Execute the scraper.
        
        Returns:
            True if successful, False otherwise
        """
        try:
            response = requests.get(self.api_url, timeout=10)
            response.raise_for_status()
            
            data = {
                "timestamp": datetime.now().isoformat(),
                "url": self.api_url,
                "status_code": response.status_code,
                "data": response.json()
            }
            
            self.save_output(data, f"{self.name}_output.json")
            return True
        except Exception as e:
            self.last_error = str(e)
            return False
```

### Step 2: Refresh Scrapers

1. Go to the web UI at `http://localhost:5000`
2. Click the "🔄 Refresh Scrapers" button
3. Your new scraper should appear in the dashboard

### Step 3: Configure and Schedule

1. Set the interval (in minutes) for how often the scraper should run
2. Configure any custom parameters defined in `get_config_schema()`
3. Click "💾 Save" to persist the configuration
4. Click "▶ Run Now" to test the scraper immediately

## BaseScraper Class Reference

### Methods to Override

#### `run() -> bool` (Required)
Execute the scraper logic. Return `True` if successful, `False` otherwise.

```python
def run(self) -> bool:
    # Your scraping logic here
    return True
```

#### `get_config_schema() -> Dict[str, Any]` (Optional)
Define configurable parameters for your scraper.

```python
def get_config_schema(self) -> Dict[str, Any]:
    return {
        "param_name": {
            "type": "string",
            "default": "default_value",
            "description": "Parameter description"
        }
    }
```

### Available Methods

#### `save_output(data: Any, filename: Optional[str] = None) -> Path`
Save scraper output to a JSON file.

```python
self.save_output({"key": "value"}, "output.json")
```

#### `execute() -> Dict[str, Any]`
Execute the scraper and track execution metadata. Called automatically by the orchestrator.

### Available Properties

- `self.name`: The class name of the scraper
- `self.description`: The docstring of the scraper class
- `self.output_path`: Directory where output files are saved
- `self.config`: Dictionary of configuration parameters
- `self.last_run`: Datetime of the last execution
- `self.last_error`: Error message from the last failed execution

## Web UI Features

### Dashboard
- View all discovered scrapers
- See last run time and any errors
- Configure scraper parameters
- Set execution intervals

### Actions
- **Run Now**: Execute a scraper immediately
- **Save**: Persist configuration and schedule
- **Refresh Scrapers**: Discover new scrapers in the folder

## Configuration Files

### Scraper Configuration (`/app/config/scrapers_config.json`)

The orchestrator automatically saves scraper schedules and configurations:

```json
{
  "schedules": {
    "ExampleScraper": {
      "interval_minutes": 60,
      "config": {
        "url": "https://api.example.com"
      },
      "enabled": true,
      "last_run": "2024-01-15T10:30:00",
      "next_run": "2024-01-15T11:30:00"
    }
  }
}
```

## Output Files

Scraper output is saved to `/app/output/` as JSON files with timestamps:

```
output/
├── ExampleScraper_2024-01-15T10:30:00.123456.json
├── WeatherScraper_2024-01-15T10:35:00.654321.json
└── MyScraper_output.json
```

## Docker Volumes

The docker-compose setup mounts three volumes:

1. **`./app/scrapers:/app/scrapers`**: Scraper source files (for development)
2. **`./output:/app/output`**: Scraper output files
3. **`./config:/app/config`**: Configuration and schedules

This allows you to:
- Add new scrapers without rebuilding the image
- Access scraper output from the host machine
- Persist configurations across container restarts

## Environment Variables

- `FLASK_ENV`: Set to `production` by default
- `PYTHONUNBUFFERED`: Set to `1` to see logs in real-time

## Troubleshooting

For detailed troubleshooting information, see [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md).

### Quick Fixes

**Scrapers Not Appearing:**
1. Ensure scraper files are in `/app/scrapers/`
2. Verify the scraper class inherits from `BaseScraper`
3. Click "🔄 Refresh Scrapers" in the web UI
4. Check container logs: `docker compose logs scraper-orchestrator`

**Scraper Execution Fails:**
1. Check the error message in the web UI (now shows which scraper failed)
2. View container logs: `docker compose logs scraper-orchestrator`
3. Test the scraper locally to debug

**Configuration Not Persisting:**
1. Ensure the `/app/config` volume is mounted
2. Check file permissions in the config directory
3. Verify the container has write access

**"Failed to load scrapers: Response.json: Body has already been consumed":**
- This error occurs when the response body is read twice in JavaScript
- The fix has been applied in the current version
- See [`TROUBLESHOOTING.md`](TROUBLESHOOTING.md) for detailed explanation

## API Endpoints

### GET `/api/scrapers`
Get list of all discovered scrapers.

### GET `/api/scrapers/<scraper_name>`
Get information about a specific scraper.

### GET `/api/schedules`
Get all scraper schedules.

### GET `/api/schedules/<scraper_name>`
Get schedule for a specific scraper.

### POST `/api/schedules/<scraper_name>`
Set or update schedule for a scraper.

```json
{
  "interval_minutes": 60,
  "config": {
    "param1": "value1"
  }
}
```

### POST `/api/scrapers/<scraper_name>/run`
Run a scraper immediately.

```json
{
  "config": {
    "param1": "value1"
  }
}
```

### POST `/api/refresh`
Refresh the list of discovered scrapers.

## Performance Considerations

- The scheduler checks for due scrapers every 60 seconds
- Scraper execution runs in the main thread (blocking)
- For long-running scrapers, consider implementing async execution
- Output files are stored as JSON; consider archiving old files

## Security Notes

- The web UI is accessible without authentication
- Consider adding authentication for production use
- Validate all user inputs in custom scrapers
- Be cautious with sensitive data in configurations

## License

This project is provided as-is for educational and development purposes.

## Support

For issues or questions:
1. Check the troubleshooting section
2. Review container logs
3. Verify scraper implementation against the examples
