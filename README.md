# Management-accounting-analysis-statistics-and-reports-system-MAASRS-

## BI System: DuckDB + Polars + Dash + Metabase/Superset

This project implements a modern BI system architecture combining:
- **DuckDB**: Fast analytical database for local/embedded analytics
- **Polars**: High-performance DataFrame library for data processing
- **Dash**: Interactive Python-based dashboards
- **Metabase/Apache Superset**: Drag-and-drop report builders connected to DuckDB

## Project Structure

```
/workspace
├── data/                    # Input Excel files and DuckDB database
│   ├── analytics.db        # DuckDB database with cleaned data and KPIs
│   └── sample_sales.xlsx   # Sample sales data
├── reports/                 # Generated reports and exports
├── dash_app/                # Custom Dash application
│   └── app.py              # Main Dash application
├── etl_pipeline/           # ETL scripts
│   ├── load_excel.py       # Excel loading with Polars
│   ├── clean_data.py       # Data cleaning functions
│   ├── calculate_kpis.py   # Pre-calculate complex KPIs
│   └── streamlit_app.py    # Streamlit web interface
├── metabase_config/        # Metabase configuration guide
├── superset_config/        # Apache Superset configuration guide
├── docker-compose.yml      # Docker setup for Metabase/Superset
└── requirements.txt        # Python dependencies
```

## Quick Start

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Run ETL Pipeline

```bash
# Generate sample data and load into DuckDB
python etl_pipeline/load_excel.py --sample

# Clean the data
python etl_pipeline/clean_data.py --validate

# Calculate KPIs
python etl_pipeline/calculate_kpis.py
```

### 3. Launch Dash App

```bash
python dash_app/app.py
# Open http://127.0.0.1:8050 in your browser
```

### 4. Or Launch Streamlit App (Simpler Alternative)

```bash
streamlit run etl_pipeline/streamlit_app.py
# Open http://localhost:8501 in your browser
```

### 5. Start Metabase or Superset for Drag-and-Drop Reports

```bash
# For Metabase
docker-compose up metabase
# Open http://localhost:3000

# For Superset (uncomment in docker-compose.yml first)
docker-compose up superset
# Open http://localhost:8088
```

## Architecture

1. **Data Loading**: Excel files are loaded using Polars for maximum performance
2. **Data Cleaning**: Automated cleaning pipelines handle missing values, duplicates, and data type conversions
3. **KPI Calculation**: Complex KPIs are pre-calculated and stored in DuckDB:
   - Daily/Monthly revenue trends
   - Product performance metrics
   - Customer lifetime value
   - Sales rep performance
   - Regional analysis
   - Category breakdown
   - Rolling 30-day metrics
4. **Visualization**: 
   - Custom interactive dashboards with Dash
   - Simple web interface with Streamlit
   - Self-service reporting with Metabase/Superset

## Features

- ✅ Fast Excel loading with Polars
- ✅ Automated data cleaning with validation
- ✅ Pre-calculated KPIs stored in DuckDB
- ✅ Interactive Dash boards with multiple views
- ✅ Streamlit web interface for SQL queries
- ✅ Drag-and-drop reports in Metabase/Superset
- ✅ Docker-based deployment for BI tools
- ✅ CSV export capabilities

## Database Tables

The ETL pipeline creates the following tables in DuckDB:

| Table | Description |
|-------|-------------|
| `raw_data` | Original data loaded from Excel |
| `cleaned_data` | Cleaned and validated data |
| `kpi_executive_summary` | High-level business metrics |
| `kpi_daily_sales` | Daily sales aggregations |
| `kpi_monthly_revenue` | Monthly trends with growth rates |
| `kpi_product_performance` | Product-level analytics |
| `kpi_customer_metrics` | Customer LTV and behavior |
| `kpi_sales_rep_performance` | Sales team performance |
| `kpi_regional_analysis` | Geographic breakdown |
| `kpi_category_breakdown` | Category performance |
| `kpi_rolling_30d` | Rolling 30-day metrics |

## Connecting Metabase/Superset to DuckDB

### Option 1: Direct Connection (Development)
Use DuckDB's SQLAlchemy engine:
```
duckdb:////workspace/data/analytics.db
```

### Option 2: Export to PostgreSQL (Production)
See `metabase_config/README.md` and `superset_config/README.md` for detailed instructions.

## Automation

Set up automated daily refresh:

```bash
# crontab entry - refresh data daily at 6 AM
0 6 * * * cd /workspace && python etl_pipeline/load_excel.py && python etl_pipeline/clean_data.py && python etl_pipeline/calculate_kpis.py
```

## License

MIT License