@echo off
cd /d "%~dp0"
echo Starting Business Lead Scraper...
python -u scraper.py
echo.
echo Starting AI Lead Enrichment...
python -u enricher.py
echo.
echo Process finished. Check enriched_leads.csv for results.
pause
