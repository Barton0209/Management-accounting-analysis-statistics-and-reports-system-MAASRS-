"""
Data cleaning functions for the ETL pipeline.
Handles missing values, duplicates, data type conversions, and validation.
"""
import duckdb
import polars as pl
from pathlib import Path


def clean_raw_data(db_path: str = "data/analytics.db", 
                   input_table: str = "raw_data", 
                   output_table: str = "cleaned_data"):
    """
    Clean raw data loaded from Excel.
    
    Operations:
    - Remove duplicates
    - Handle missing values
    - Standardize data types
    - Validate data ranges
    - Normalize text fields
    """
    print(f"Cleaning data from {db_path}")
    
    conn = duckdb.connect(db_path)
    
    # Check if input table exists
    tables = conn.execute("SHOW TABLES").fetchall()
    table_names = [t[0] for t in tables]
    
    if input_table not in table_names:
        print(f"Table '{input_table}' not found. Available tables: {table_names}")
        conn.close()
        return False
    
    # Get row counts
    raw_count = conn.execute(f"SELECT COUNT(*) FROM {input_table}").fetchone()[0]
    print(f"Raw data: {raw_count} rows")
    
    # Create cleaned data table
    conn.execute(f"DROP TABLE IF EXISTS {output_table}")
    
    # Comprehensive cleaning query
    clean_query = f"""
    CREATE TABLE {output_table} AS
    SELECT 
        -- Ensure unique row ID
        row_number() OVER () as id,
        
        -- Date handling: convert to proper date type, handle invalid dates
        CASE 
            WHEN date IS NOT NULL THEN CAST(date AS DATE)
            ELSE NULL 
        END as date,
        
        -- Product ID: trim whitespace, uppercase
        UPPER(TRIM(COALESCE(product_id, 'UNKNOWN'))) as product_id,
        
        -- Product name: trim (DuckDB doesn't have INITCAP, use simple case)
        UPPER(TRIM(COALESCE(product_name, 'UNKNOWN PRODUCT'))) as product_name,
        
        -- Category: normalize to standard values
        UPPER(TRIM(COALESCE(category, 'OTHER'))) as category,
        
        -- Quantity: ensure positive integer, default to 1 if invalid
        CASE 
            WHEN quantity IS NOT NULL AND quantity > 0 THEN CAST(quantity AS INTEGER)
            ELSE 1 
        END as quantity,
        
        -- Unit price: ensure positive decimal, default to 0 if invalid
        CASE 
            WHEN unit_price IS NOT NULL AND unit_price >= 0 THEN ROUND(CAST(unit_price AS DECIMAL(10,2)), 2)
            ELSE 0.00 
        END as unit_price,
        
        -- Customer ID: trim, uppercase
        UPPER(TRIM(COALESCE(customer_id, 'WALK-IN'))) as customer_id,
        
        -- Region: normalize to standard values (DuckDB doesn't have INITCAP)
        UPPER(TRIM(COALESCE(region, 'UNKNOWN'))) as region,
        
        -- Sales rep: trim (DuckDB doesn't have INITCAP)
        UPPER(TRIM(COALESCE(sales_rep, 'UNASSIGNED'))) as sales_rep,
        
        -- Total amount: recalculate to ensure accuracy
        ROUND(
            CASE 
                WHEN quantity IS NOT NULL AND unit_price IS NOT NULL 
                THEN CAST(quantity AS DECIMAL(10,2)) * CAST(unit_price AS DECIMAL(10,2))
                ELSE 0 
            END, 
            2
        ) as total_amount,
        
        -- Preserve metadata
        _loaded_at,
        _source_file
        
    FROM {input_table}
    WHERE 
        -- Filter out completely empty rows
        (product_id IS NOT NULL OR product_name IS NOT NULL OR total_amount IS NOT NULL)
    """
    
    conn.execute(clean_query)
    
    # Remove exact duplicates
    dedup_query = f"""
    CREATE OR REPLACE TABLE {output_table} AS
    SELECT DISTINCT * FROM {output_table}
    """
    conn.execute(dedup_query)
    
    # Get cleaned row count
    cleaned_count = conn.execute(f"SELECT COUNT(*) FROM {output_table}").fetchone()[0]
    print(f"Cleaned data: {cleaned_count} rows")
    print(f"Removed {raw_count - cleaned_count} rows ({((raw_count - cleaned_count) / raw_count * 100):.1f}%)")
    
    # Show data quality summary
    print("\nData Quality Summary:")
    quality_query = f"""
    SELECT 
        COUNT(*) as total_rows,
        COUNT(date) as rows_with_date,
        COUNT(DISTINCT product_id) as unique_products,
        COUNT(DISTINCT customer_id) as unique_customers,
        COUNT(DISTINCT region) as regions,
        COUNT(DISTINCT sales_rep) as sales_reps,
        SUM(total_amount) as total_revenue,
        AVG(total_amount) as avg_transaction
    FROM {output_table}
    """
    result = conn.execute(quality_query).fetchdf()
    print(result.to_string(index=False))
    
    conn.close()
    print(f"\nCleaned data saved to table '{output_table}' in {db_path}")
    return True


def validate_cleaned_data(db_path: str = "data/analytics.db", table_name: str = "cleaned_data"):
    """Validate cleaned data for common issues."""
    conn = duckdb.connect(db_path)
    
    print(f"\nValidating data in table '{table_name}'...")
    
    validations = {
        "Negative quantities": f"SELECT COUNT(*) FROM {table_name} WHERE quantity < 0",
        "Negative prices": f"SELECT COUNT(*) FROM {table_name} WHERE unit_price < 0",
        "Missing dates": f"SELECT COUNT(*) FROM {table_name} WHERE date IS NULL",
        "Future dates": f"SELECT COUNT(*) FROM {table_name} WHERE date > CURRENT_DATE",
        "Zero revenue transactions": f"SELECT COUNT(*) FROM {table_name} WHERE total_amount = 0",
    }
    
    issues_found = False
    for issue, query in validations.items():
        count = conn.execute(query).fetchone()[0]
        status = "⚠️" if count > 0 else "✅"
        print(f"{status} {issue}: {count}")
        if count > 0:
            issues_found = True
    
    conn.close()
    
    if not issues_found:
        print("\n✅ All validations passed!")
    else:
        print("\n⚠️ Some data quality issues detected. Review recommended.")
    
    return not issues_found


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description='Clean raw data in DuckDB')
    parser.add_argument('--db', type=str, default='data/analytics.db', help='Path to DuckDB database')
    parser.add_argument('--input', type=str, default='raw_data', help='Input table name')
    parser.add_argument('--output', type=str, default='cleaned_data', help='Output table name')
    parser.add_argument('--validate', action='store_true', help='Run validation after cleaning')
    
    args = parser.parse_args()
    
    # Ensure data directory exists
    Path("data").mkdir(exist_ok=True)
    
    success = clean_raw_data(args.db, args.input, args.output)
    
    if success and args.validate:
        validate_cleaned_data(args.db, args.output)
