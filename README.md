# Business Lead Scraper

A robust tool to scrape business leads from Google Maps, specifically targeting businesses without a website but with high engagement (ratings).

## Features
- **Configurable**: Easily change sector and region via `config.json`.
- **Filtering**: Automatically identifies businesses missing a website.
- **Enrichment**: Performs secondary searches to find potential contact emails and owner names.
- **Automated Results**: Saves leads to a clean `leads.csv` file.

## Prerequisites
- **Python 3.x**: Ensure Python is installed and added to your PATH.
- **Node.js**: Required by Playwright (usually handled automatically).

## Installation

1. Clone or download this project to your local machine.
2. Open a terminal in the project directory.
3. Install the required Python packages:
   ```bash
   pip install -r requirements.txt
   ```
4. Install the Playwright browser binaries:
   ```bash
   python -m playwright install chromium
   ```
5. **AI Setup**: Create a `.env` file in the root directory and add your Gemini API key:
   ```env
   GEMINI_API_KEY=your_actual_key_here
   ```

## Usage

### 1. Configuration
Edit the `config.json` file in the root directory to set your target parameters (Sector, Region).

### 2. Execution
#### Windows
Double-click the `run_scraper.bat` file. This will:
1. Scrape leads from Google Maps.
2. Filter for businesses without websites.
3. **AI Enrichment**: Generate personalized cold emails and image prompts for each lead using Gemini.

#### Others
Run the scripts sequentially:
```bash
python scraper.py
python enricher.py
```

## Output
- **leads.csv**: Initial raw results from Google Maps.
- **enriched_leads.csv**: Final output with added `Email_Draft` and `Nano_Banana_Prompt` columns.

## Troubleshooting
- **No Leads Found**: Try increasing the `limit` in `config.json` or broadening the `region`.
- **Timeouts**: Ensure you have a stable internet connection. Google Maps sometimes changes its layout; if the scraper stops working, the CSS selectors might need updating.

---
Developed for high-efficiency lead generation.
