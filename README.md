# InstaHMS Data Exporter

A desktop automation tool for exporting claim-related documents from InstaHMS using a guided GUI workflow.

## Features

- Import claim IDs from CSV/Excel
- Export documents per claim
- Create organized folders per claim
- Track successful and failed exports
- Generate logs and summary output
- GUI-based workflow for non-technical users

## Important Notice

This tool is intended for authorized internal use only.  
Do not upload real patient data, credentials, cookies, downloaded reports, or sensitive screenshots to this repository.

## Requirements

- Python 3.10+
- Playwright
- pandas
- openpyxl

## Installation

```bash
pip install -r requirements.txt
playwright install chromium