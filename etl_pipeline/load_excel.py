"""
Load Excel files into DuckDB using Polars for high-performance data processing.
"""
import polars as pl
import duckdb
import argparse
from pathlib import Path
from datetime import datetime


def load_excel_to_duckdb(excel_path: str, db_path: str = "data/analytics.db", table_name: str = "raw_data"):
    """
    Load Excel file into DuckDB using Polars.
    
    Args:
        excel_path: Path to the Excel file
        db_path: Path to DuckDB database file
        table_name: Name of the table to create/replace
    """
    print(f"Loading Excel file: {excel_path}")
    
    # Load Excel with Polars (fast and efficient)
    df = pl.read_excel(excel_path, engine='openpyxl')
    
    print(f"Loaded {df.height} rows and {df.width} columns")
    print(f"Columns: {df.columns}")
    
    # Connect to DuckDB
    conn = duckdb.connect(db_path)
    
    # Create table from Polars DataFrame
    conn.register('temp_df', df)
    conn.execute(f"DROP TABLE IF EXISTS {table_name}")
    conn.execute(f"CREATE TABLE {table_name} AS SELECT * FROM temp_df")
    
    # Add metadata columns (separate ALTER statements)
    conn.execute(f"""
        ALTER TABLE {table_name} 
        ADD COLUMN _loaded_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    """)
    conn.execute(f"""
        ALTER TABLE {table_name} 
        ADD COLUMN _source_file VARCHAR DEFAULT '{excel_path}'
    """)
    
    print(f"Data loaded into table '{table_name}' in {db_path}")
    
    # Show sample data
    result = conn.execute(f"SELECT * FROM {table_name} LIMIT 5").fetchdf()
    print("\nSample data:")
    print(result)
    
    conn.close()
    return db_path


def create_sample_excel(output_path: str = "data/sample_sales.xlsx"):
    """Create a sample Excel file for testing."""
    import random
    from datetime import timedelta
    
    print(f"Creating sample Excel file: {output_path}")
    
    # Generate sample sales data
    n_rows = 1000
    dates = [datetime(2024, 1, 1) + timedelta(days=random.randint(0, 180)) for _ in range(n_rows)]
    
    data = {
        'date': dates,
        'product_id': [f'PROD-{random.randint(1000, 9999)}' for _ in range(n_rows)],
        'product_name': [random.choice(['Laptop', 'Mouse', 'Keyboard', 'Monitor', 'Headphones']) for _ in range(n_rows)],
        'category': [random.choice(['Electronics', 'Accessories', 'Peripherals']) for _ in range(n_rows)],
        'quantity': [random.randint(1, 10) for _ in range(n_rows)],
        'unit_price': [round(random.uniform(10.0, 1500.0), 2) for _ in range(n_rows)],
        'customer_id': [f'CUST-{random.randint(100, 999)}' for _ in range(n_rows)],
        'region': [random.choice(['North', 'South', 'East', 'West']) for _ in range(n_rows)],
        'sales_rep': [random.choice(['Alice', 'Bob', 'Charlie', 'Diana']) for _ in range(n_rows)],
    }
    
    # Calculate total amount
    data['total_amount'] = [q * p for q, p in zip(data['quantity'], data['unit_price'])]
    
    # Create DataFrame and save to Excel
    df = pl.DataFrame(data)
    df.write_excel(output_path)
    
    print(f"Sample Excel file created with {n_rows} rows")
    return output_path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description='Load Excel files into DuckDB')
    parser.add_argument('--input', type=str, help='Path to input Excel file')
    parser.add_argument('--output', type=str, default='data/analytics.db', help='Path to DuckDB database')
    parser.add_argument('--table', type=str, default='raw_data', help='Table name')
    parser.add_argument('--sample', action='store_true', help='Generate sample Excel file')
    
    args = parser.parse_args()
    
    # Ensure data directory exists
    Path("data").mkdir(exist_ok=True)
    
    if args.sample or not args.input:
        excel_path = create_sample_excel()
    else:
        excel_path = args.input
    
    load_excel_to_duckdb(excel_path, args.output, args.table)
