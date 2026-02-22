# NYC Congestion Pricing Audit 2025

[![Python 3.9+](https://img.shields.io/badge/python-3.9+-blue.svg)](https://www.python.org/downloads/)
[![DuckDB](https://img.shields.io/badge/DuckDB-Fast%20Analytics-orange.svg)](https://duckdb.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red.svg)](https://streamlit.io/)

A comprehensive Big Data pipeline and interactive dashboard designed to audit the economic and traffic impact of the Manhattan Congestion Relief Zone Toll, implemented January 5, 2025. This project analyzes over 100 million taxi trip records to evaluate policy effectiveness regarding revenue, fairness, and system integrity.

## Project Overview
In early 2025, New York City implemented a landmark congestion pricing scheme for Manhattan South of 60th St. This project provides a technical audit of that policy, focusing on:
1. **Traffic Flow and Revenue**: Assessing whether traffic speeds increased and if surcharge revenue targets were achieved.
2. **Economic Fairness**: Analyzing whether surcharges are impacting driver gratuities (tip crowding-out effect).
3. **System Integrity**: Detecting "Ghost Trips" (GPS anomalies) and "Leakage" (boundary-evasion effects).

## Technical Stack
- **Engine**: DuckDB (High-performance SQL OLAP engine for Parquet processing).
- **Frontend**: Streamlit (Interactive data visualization and analysis).
- **APIs**: Open-Meteo (Historical weather data retrieval).
- **Data Source**: NYC TLC Open Data (Official Trip Record Data).
- **Architecture**: Modular Python ETL pipeline.

## System Architecture
The project utilizes a modular ETL pattern for scalability and maintainability:
- `src/ingestion.py`: Automated retrieval of multi-year TLC Parquet data.
- `src/cleaning.py`: Implementation of the Ghost Trip Filter (anomaly detection).
- `src/missing_data.py`: Trend-based imputation for data gap periods.
- `src/analytics.py`: Advanced geospatial and economic SQL aggregations.
- `src/weather.py`: Weather API integration and demand elasticity modeling.

## Installation and Execution

### 1. Repository Setup
```bash
git clone https://github.com/your-username/NYC-Congestion-Pricing-Audit.git
cd NYC-Congestion-Pricing-Audit
```

### 2. Environment Configuration
It is recommended to utilize a virtual environment:
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Dependency Installation
```powershell
pip install -r requirements.txt
```

### 4. Pipeline Execution
Execute the full ETL and analytics suite to download, clean, and process the raw data:
```powershell
python pipeline.py
```

### 5. Dashboard Launch
Initialize the interactive audit interface:
```powershell
streamlit run streamlit_app.py
```

## Dashboard Features
- **Geospatial Audit**: Interactive PyDeck visualization of the Border Effect and surcharge compliance.
- **Traffic Analysis**: Comparative velocity heatmaps for Q1 2024 (Baseline) and Q1 2025 (Audit Period).
- **Economic Impact**: Correlation analysis of Surcharge Revenue vs. Driver Tip Percentages.
- **Weather Sensitivity**: Statistical analysis of precipitation effects on taxi demand (Rain Elasticity).

## Deliverables
The pipeline generates an Executive Audit Report (`audit_report.md`) including:
- Estimated 2025 Surcharge Revenue.
- Rain Elasticity Coefficients.
- Vendor System Integrity Audit Log.
- Data-driven Policy Recommendations.

---
*Created for the 2025 NYC Congestion Pricing Audit Technical Assessment.*
