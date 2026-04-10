# Metabase Configuration Guide

## Connecting Metabase to DuckDB

### Option 1: Direct DuckDB File Connection (Recommended for Development)

Since Metabase doesn't have native DuckDB support in the free version, we'll use a PostgreSQL bridge or export data.

#### Using DuckDB ODBC Driver

1. **Install DuckDB ODBC Driver** on the Metabase server:
   ```bash
   # Download from: https://github.com/duckdb/duckdb-odbc/releases
   ```

2. **Configure ODBC Data Source**:
   ```ini
   [DuckDB]
   Driver = /path/to/duckdb_odbc.so
   Database = /workspace/data/analytics.db
   ```

3. **In Metabase Admin**:
   - Go to Settings → Databases → Add database
   - Choose "Other" → ODBC
   - Enter DSN: `DuckDB`

### Option 2: Export to PostgreSQL (Production Ready)

For production use with Metabase, export DuckDB data to PostgreSQL:

```python
# export_to_postgres.py
import duckdb
import psycopg2

# Connect to DuckDB
duck_conn = duckdb.connect('data/analytics.db')

# Connect to PostgreSQL
pg_conn = psycopg2.connect(
    host="localhost",
    database="metabase_data",
    user="metabase",
    password="your_password"
)

# Export tables
tables = ['cleaned_data', 'kpi_daily_sales', 'kpi_monthly_revenue', 
          'kpi_product_performance', 'kpi_customer_metrics']

for table in tables:
    df = duck_conn.execute(f"SELECT * FROM {table}").fetchdf()
    df.to_sql(table, pg_conn, if_exists='replace', index=False)
```

### Option 3: Use CSV Exports

1. **Export KPI tables to CSV**:
   ```bash
   python etl_pipeline/export_kpis.py
   ```

2. **Upload CSVs to Metabase**:
   - Admin → Databases → Add sample dataset
   - Upload CSV files

### Recommended KPI Tables for Metabase

The following pre-calculated tables are optimized for reporting:

| Table | Purpose | Refresh Frequency |
|-------|---------|-------------------|
| `kpi_executive_summary` | High-level metrics | Daily |
| `kpi_daily_sales` | Daily trends | Daily |
| `kpi_monthly_revenue` | Monthly trends with growth | Monthly |
| `kpi_product_performance` | Product analytics | Daily |
| `kpi_customer_metrics` | Customer LTV, retention | Daily |
| `kpi_sales_rep_performance` | Sales team performance | Daily |
| `kpi_regional_analysis` | Geographic breakdown | Daily |
| `kpi_category_breakdown` | Category performance | Daily |

### Sample Metabase Questions

1. **Revenue Trend Chart**:
   - Table: `kpi_daily_sales`
   - X-axis: `date`
   - Y-axis: Sum of `daily_revenue`
   - Visualization: Line chart

2. **Top Products**:
   - Table: `kpi_product_performance`
   - Group by: `product_name`
   - Metric: Sum of `total_revenue`
   - Filter: Last 30 days
   - Visualization: Bar chart

3. **Sales Rep Leaderboard**:
   - Table: `kpi_sales_rep_performance`
   - Group by: `sales_rep`
   - Metric: Sum of `total_sales`
   - Visualization: Table or Bar chart

4. **Regional Heat Map**:
   - Table: `kpi_regional_analysis`
   - Group by: `region`
   - Metric: Sum of `regional_revenue`
   - Visualization: Map or Pie chart

## Automation

Set up automated refresh:

```bash
# crontab entry - refresh data daily at 6 AM
0 6 * * * cd /workspace && python etl_pipeline/load_excel.py && python etl_pipeline/clean_data.py && python etl_pipeline/calculate_kpis.py
```

Then configure Metabase to refresh cached queries.
