"""
Pre-calculate complex KPIs and store them in DuckDB for fast reporting.
"""
import duckdb
from pathlib import Path


def calculate_kpis(db_path: str = "data/analytics.db", 
                   source_table: str = "cleaned_data"):
    """
    Calculate and store pre-aggregated KPIs for fast reporting.
    
    KPIs calculated:
    1. Daily sales summary
    2. Monthly revenue trends
    3. Product performance
    4. Customer metrics
    5. Sales rep performance
    6. Regional analysis
    7. Category breakdown
    8. Moving averages and growth rates
    """
    print(f"Calculating KPIs from {db_path}")
    
    conn = duckdb.connect(db_path)
    
    # Verify source table exists
    tables = conn.execute("SHOW TABLES").fetchall()
    table_names = [t[0] for t in tables]
    
    if source_table not in table_names:
        print(f"Table '{source_table}' not found. Available tables: {table_names}")
        conn.close()
        return False
    
    print("Calculating KPIs...")
    
    # 1. Daily Sales Summary
    print("  - Daily sales summary")
    conn.execute(f"""
        CREATE OR REPLACE TABLE kpi_daily_sales AS
        SELECT 
            date,
            COUNT(*) as transaction_count,
            SUM(quantity) as total_units_sold,
            SUM(total_amount) as daily_revenue,
            AVG(total_amount) as avg_transaction_value,
            COUNT(DISTINCT customer_id) as unique_customers,
            COUNT(DISTINCT product_id) as unique_products_sold
        FROM {source_table}
        WHERE date IS NOT NULL
        GROUP BY date
        ORDER BY date
    """)
    
    # 2. Monthly Revenue Trends with Growth
    print("  - Monthly revenue trends")
    conn.execute(f"""
        CREATE OR REPLACE TABLE kpi_monthly_revenue AS
        SELECT 
            DATE_TRUNC('month', date) as month,
            COUNT(*) as transaction_count,
            SUM(total_amount) as monthly_revenue,
            SUM(quantity) as total_units,
            AVG(total_amount) as avg_transaction_value,
            LAG(SUM(total_amount)) OVER (ORDER BY DATE_TRUNC('month', date)) as prev_month_revenue,
            ROUND(
                (SUM(total_amount) - LAG(SUM(total_amount)) OVER (ORDER BY DATE_TRUNC('month', date))) * 100.0 / 
                NULLIF(LAG(SUM(total_amount)) OVER (ORDER BY DATE_TRUNC('month', date)), 0),
                2
            ) as mom_growth_pct
        FROM {source_table}
        WHERE date IS NOT NULL
        GROUP BY DATE_TRUNC('month', date)
        ORDER BY month
    """)
    
    # 3. Product Performance
    print("  - Product performance")
    conn.execute(f"""
        CREATE OR REPLACE TABLE kpi_product_performance AS
        SELECT 
            product_id,
            product_name,
            category,
            COUNT(*) as times_sold,
            SUM(quantity) as total_quantity_sold,
            SUM(total_amount) as total_revenue,
            AVG(total_amount) as avg_sale_price,
            MIN(date) as first_sale_date,
            MAX(date) as last_sale_date,
            ROUND(AVG(total_amount) * SUM(quantity), 2) as revenue_contribution
        FROM {source_table}
        WHERE date IS NOT NULL
        GROUP BY product_id, product_name, category
        ORDER BY total_revenue DESC
    """)
    
    # 4. Customer Metrics
    print("  - Customer metrics")
    conn.execute(f"""
        CREATE OR REPLACE TABLE kpi_customer_metrics AS
        SELECT 
            customer_id,
            COUNT(*) as purchase_count,
            SUM(total_amount) as lifetime_value,
            AVG(total_amount) as avg_order_value,
            MIN(date) as first_purchase,
            MAX(date) as last_purchase,
            DATE_DIFF('day', MIN(date), MAX(date)) as customer_tenure_days,
            COUNT(DISTINCT product_id) as unique_products_bought
        FROM {source_table}
        WHERE date IS NOT NULL AND customer_id IS NOT NULL
        GROUP BY customer_id
        ORDER BY lifetime_value DESC
    """)
    
    # 5. Sales Rep Performance
    print("  - Sales rep performance")
    conn.execute(f"""
        CREATE OR REPLACE TABLE kpi_sales_rep_performance AS
        SELECT 
            sales_rep,
            COUNT(*) as transactions,
            SUM(total_amount) as total_sales,
            AVG(total_amount) as avg_deal_size,
            SUM(quantity) as units_sold,
            COUNT(DISTINCT customer_id) as unique_customers,
            COUNT(DISTINCT product_id) as products_sold,
            ROUND(SUM(total_amount) * 100.0 / SUM(SUM(total_amount)) OVER (), 2) as revenue_share_pct
        FROM {source_table}
        WHERE date IS NOT NULL
        GROUP BY sales_rep
        ORDER BY total_sales DESC
    """)
    
    # 6. Regional Analysis
    print("  - Regional analysis")
    conn.execute(f"""
        CREATE OR REPLACE TABLE kpi_regional_analysis AS
        SELECT 
            region,
            COUNT(*) as transaction_count,
            SUM(total_amount) as regional_revenue,
            SUM(quantity) as units_sold,
            AVG(total_amount) as avg_transaction,
            COUNT(DISTINCT customer_id) as active_customers,
            ROUND(SUM(total_amount) * 100.0 / SUM(SUM(total_amount)) OVER (), 2) as revenue_share_pct
        FROM {source_table}
        WHERE date IS NOT NULL
        GROUP BY region
        ORDER BY regional_revenue DESC
    """)
    
    # 7. Category Breakdown
    print("  - Category breakdown")
    conn.execute(f"""
        CREATE OR REPLACE TABLE kpi_category_breakdown AS
        SELECT 
            category,
            COUNT(*) as transaction_count,
            SUM(total_amount) as category_revenue,
            SUM(quantity) as units_sold,
            COUNT(DISTINCT product_id) as product_count,
            AVG(total_amount) as avg_transaction_value,
            ROUND(SUM(total_amount) * 100.0 / SUM(SUM(total_amount)) OVER (), 2) as revenue_share_pct
        FROM {source_table}
        WHERE date IS NOT NULL
        GROUP BY category
        ORDER BY category_revenue DESC
    """)
    
    # 8. Rolling metrics (30 days)
    print("  - Rolling metrics")
    conn.execute(f"""
        CREATE OR REPLACE TABLE kpi_rolling_30d AS
        SELECT 
            date,
            SUM(daily_revenue) OVER (
                ORDER BY date 
                ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
            ) as rolling_30d_revenue,
            AVG(avg_transaction_value) OVER (
                ORDER BY date 
                ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
            ) as rolling_30d_avg_transaction,
            SUM(transaction_count) OVER (
                ORDER BY date 
                ROWS BETWEEN 29 PRECEDING AND CURRENT ROW
            ) as rolling_30d_transactions
        FROM kpi_daily_sales
        ORDER BY date
    """)
    
    # 9. Summary Dashboard Table (Key metrics at a glance)
    print("  - Executive summary")
    conn.execute(f"""
        CREATE OR REPLACE TABLE kpi_executive_summary AS
        SELECT 
            'Overall' as metric_group,
            COUNT(*) as total_transactions,
            SUM(total_amount) as total_revenue,
            SUM(quantity) as total_units_sold,
            AVG(total_amount) as avg_transaction_value,
            COUNT(DISTINCT customer_id) as total_customers,
            COUNT(DISTINCT product_id) as total_products,
            COUNT(DISTINCT sales_rep) as total_sales_reps,
            COUNT(DISTINCT region) as total_regions,
            MIN(date) as period_start,
            MAX(date) as period_end,
            DATE_DIFF('day', MIN(date), MAX(date)) as period_days
        FROM {source_table}
        WHERE date IS NOT NULL
    """)
    
    # Show summary
    print("\n" + "="*60)
    print("KPI CALCULATION COMPLETE")
    print("="*60)
    
    result = conn.execute("SELECT * FROM kpi_executive_summary").fetchdf()
    print("\nExecutive Summary:")
    for col in result.columns:
        print(f"  {col}: {result[col].iloc[0]}")
    
    # List all KPI tables created
    kpi_tables = conn.execute("""
        SELECT table_name 
        FROM information_schema.tables 
        WHERE table_name LIKE 'kpi_%'
        ORDER BY table_name
    """).fetchall()
    
    print(f"\n{len(kpi_tables)} KPI tables created:")
    for table in kpi_tables:
        count = conn.execute(f"SELECT COUNT(*) FROM {table[0]}").fetchone()[0]
        print(f"  - {table[0]} ({count} rows)")
    
    conn.close()
    print(f"\n✅ KPIs saved to {db_path}")
    return True


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Calculate KPIs from cleaned data')
    parser.add_argument('--db', type=str, default='data/analytics.db', help='Path to DuckDB database')
    parser.add_argument('--source', type=str, default='cleaned_data', help='Source table name')
    
    args = parser.parse_args()
    
    # Ensure data directory exists
    Path("data").mkdir(exist_ok=True)
    
    calculate_kpis(args.db, args.source)
