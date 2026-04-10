# Apache Superset Configuration Guide

## Connecting Superset to DuckDB

### Option 1: Using DuckDB SQLAlchemy Engine (Recommended)

Superset can connect to DuckDB using the SQLAlchemy interface.

#### Step 1: Install Dependencies

```bash
pip install duckdb-engine
```

#### Step 2: Configure SQLAlchemy Connection

In Superset, add a new database with this connection string:

```
duckdb:////workspace/data/analytics.db
```

Or for a read-only connection:

```
duckdb:////workspace/data/analytics.db?read_only=true
```

#### Step 3: Docker Configuration

If running Superset in Docker, mount the data volume:

```yaml
# In docker-compose.yml
volumes:
  - ./data:/app/data:ro
```

Connection string becomes:
```
duckdb:////app/data/analytics.db
```

### Option 2: DuckDB + PostgreSQL Bridge

For production deployments:

1. **Create export script** (`export_to_postgres.py`):

```python
import duckdb
from sqlalchemy import create_engine

# Source
duck_conn = duckdb.connect('data/analytics.db')

# Destination
pg_engine = create_engine('postgresql://user:pass@localhost:5432/superset_data')

# Export KPI tables
tables = [
    'kpi_executive_summary',
    'kpi_daily_sales', 
    'kpi_monthly_revenue',
    'kpi_product_performance',
    'kpi_customer_metrics',
    'kpi_sales_rep_performance',
    'kpi_regional_analysis',
    'kpi_category_breakdown'
]

for table in tables:
    df = duck_conn.execute(f"SELECT * FROM {table}").fetchdf()
    df.to_sql(table, pg_engine, if_exists='replace', index=False)
    print(f"Exported {table}")
```

2. **Connect Superset to PostgreSQL**:
   - Database → Connect Database → PostgreSQL
   - Connection string: `postgresql+psycopg2://user:pass@localhost:5432/superset_data`

### Step 4: Create Dashboards in Superset

#### Recommended Charts

1. **Executive Summary Dashboard**
   - Data source: `kpi_executive_summary`
   - Chart type: Big Number
   - Metrics: Total Revenue, Total Transactions, Avg Transaction Value

2. **Revenue Trends**
   - Data source: `kpi_daily_sales` or `kpi_monthly_revenue`
   - Chart type: Line Chart
   - X-axis: date/month
   - Y-axis: daily_revenue/monthly_revenue

3. **Product Performance**
   - Data source: `kpi_product_performance`
   - Chart type: Bar Chart or Pie Chart
   - Group by: product_name or category
   - Metric: total_revenue

4. **Geographic Analysis**
   - Data source: `kpi_regional_analysis`
   - Chart type: Map or Pie Chart
   - Group by: region
   - Metric: regional_revenue

5. **Sales Team Performance**
   - Data source: `kpi_sales_rep_performance`
   - Chart type: Bar Chart
   - Group by: sales_rep
   - Metric: total_sales

### Superset Specific Features

#### SQL Lab Queries

Save these as favorite queries in SQL Lab:

```sql
-- Daily Revenue with Moving Average
SELECT 
    date,
    daily_revenue,
    AVG(daily_revenue) OVER (ORDER BY date ROWS 6 PRECEDING) as ma_7d
FROM kpi_daily_sales
ORDER BY date;

-- Month-over-Month Growth
SELECT 
    month,
    monthly_revenue,
    mom_growth_pct
FROM kpi_monthly_revenue
WHERE mom_growth_pct IS NOT NULL
ORDER BY month;

-- Top 10 Customers by LTV
SELECT 
    customer_id,
    lifetime_value,
    purchase_count,
    avg_order_value
FROM kpi_customer_metrics
ORDER BY lifetime_value DESC
LIMIT 10;
```

#### Creating Slices (Charts)

1. Go to Charts → + Chart
2. Select dataset (e.g., `kpi_daily_sales`)
3. Choose chart type
4. Configure metrics and dimensions
5. Save and add to dashboard

#### Dashboard Creation

1. Dashboards → + Dashboard
2. Add charts from your slices
3. Arrange and resize
4. Set filters (date range, region, etc.)
5. Save and share

### Automation & Refresh

#### Scheduled Data Refresh

```bash
# crontab - refresh every hour
0 * * * * cd /workspace && python etl_pipeline/calculate_kpis.py

# Or daily at 6 AM
0 6 * * * cd /workspace && python etl_pipeline/load_excel.py --input=data/new_data.xlsx && python etl_pipeline/clean_data.py && python etl_pipeline/calculate_kpis.py
```

#### Superset Cache Configuration

In `superset_config.py`:

```python
# Cache settings
CACHE_CONFIG = {
    'CACHE_TYPE': 'RedisCache',
    'CACHE_DEFAULT_TIMEOUT': 300,
    'CACHE_KEY_PREFIX': 'superset_',
    'CACHE_REDIS_HOST': 'redis',
    'CACHE_REDIS_PORT': 6379,
    'CACHE_REDIS_DB': 1,
}

# Schedule queries to refresh
SCHEDULED_QUERIES = {
    'daily_kpi_refresh': {
        'query': 'REFRESH MATERIALIZED VIEW IF EXISTS',
        'interval': 3600  # seconds
    }
}
```

### Advanced: Custom SQL Metrics

Create custom metrics in Superset using SQL:

```sql
-- Customer Acquisition Rate
SELECT 
    DATE_TRUNC('month', first_purchase) as month,
    COUNT(*) as new_customers
FROM kpi_customer_metrics
GROUP BY DATE_TRUNC('month', first_purchase)
ORDER BY month;

-- Product Velocity
SELECT 
    product_name,
    total_quantity_sold,
    total_revenue,
    total_revenue / NULLIF(total_quantity_sold, 0) as revenue_per_unit
FROM kpi_product_performance
ORDER BY revenue_per_unit DESC;
```

## Troubleshooting

### Connection Issues

1. **File not found**: Ensure DuckDB file path is accessible from Superset container
2. **Permission denied**: Check file permissions on `analytics.db`
3. **Lock errors**: DuckDB allows multiple readers but one writer - ensure ETL processes aren't running during queries

### Performance Optimization

1. **Create indexes** on frequently queried columns:
   ```sql
   CREATE INDEX idx_date ON cleaned_data(date);
   CREATE INDEX idx_customer ON cleaned_data(customer_id);
   ```

2. **Use materialized views** for complex aggregations

3. **Enable query caching** in Superset settings
