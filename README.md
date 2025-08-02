# Amazon Scraper

## Setup

1. Install uv: https://github.com/astral-sh/uv
   ```
   powershell -ExecutionPolicy ByPass -c "irm https://astral.sh/uv/install.ps1 | iex"
   ```

2. Install Playwright browsers:
   ```
   uv run playwright install chromium
   ```

## Usage

```
uv run amazon_scraper.py
```

Scrapes 50+ Amazon products and saves to CSV file.