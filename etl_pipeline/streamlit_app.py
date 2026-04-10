"""
Streamlit app for quick data exploration and SQL queries on DuckDB.
Alternative to Dash for simpler use cases.
"""
import streamlit as st
import duckdb
import polars as pl
import pandas as pd

# Page config
st.set_page_config(
    page_title="DuckDB Analytics",
    page_icon="🦆",
    layout="wide"
)

# Database path
DB_PATH = "data/analytics.db"


def get_connection():
    """Get DuckDB connection."""
    return duckdb.connect(DB_PATH)


def main():
    st.title("🦆 DuckDB Analytics Explorer")
    st.markdown("Explore your data with SQL queries and visualizations")
    
    # Sidebar
    st.sidebar.header("Navigation")
    option = st.sidebar.selectbox(
        "Select View",
        ["📊 Dashboard Overview", "🔍 SQL Query", "📋 Data Tables", "📈 KPI Reports"]
    )
    
    # Check if database exists
    import os
    if not os.path.exists(DB_PATH):
        st.warning(f"Database not found at {DB_PATH}. Run the ETL pipeline first.")
        st.code("""
        # Run these commands to initialize the database:
        python etl_pipeline/load_excel.py --sample
        python etl_pipeline/clean_data.py
        python etl_pipeline/calculate_kpis.py
        """)
        return
    
    conn = get_connection()
    
    if option == "📊 Dashboard Overview":
        show_dashboard(conn)
    elif option == "🔍 SQL Query":
        show_sql_query(conn)
    elif option == "📋 Data Tables":
        show_tables(conn)
    elif option == "📈 KPI Reports":
        show_kpi_reports(conn)
    
    conn.close()


def show_dashboard(conn):
    """Show executive dashboard."""
    st.header("Executive Dashboard")
    
    # Key metrics
    try:
        metrics = conn.execute("""
            SELECT 
                COUNT(*) as total_transactions,
                SUM(total_amount) as total_revenue,
                AVG(total_amount) as avg_transaction,
                COUNT(DISTINCT customer_id) as unique_customers
            FROM cleaned_data
        """).fetchone()
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Revenue", f"${metrics[1]:,.2f}" if metrics[1] else "$0")
        with col2:
            st.metric("Transactions", f"{metrics[0]:,}" if metrics[0] else "0")
        with col3:
            st.metric("Avg Transaction", f"${metrics[2]:,.2f}" if metrics[2] else "$0")
        with col4:
            st.metric("Unique Customers", f"{metrics[3]:,}" if metrics[3] else "0")
        
        st.divider()
        
        # Charts
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Daily Revenue Trend")
            daily_data = conn.execute("""
                SELECT date, SUM(total_amount) as revenue
                FROM cleaned_data
                WHERE date IS NOT NULL
                GROUP BY date
                ORDER BY date
                LIMIT 30
            """).fetchdf()
            
            if not daily_data.empty:
                st.line_chart(daily_data.set_index('date'))
        
        with col2:
            st.subheader("Revenue by Category")
            category_data = conn.execute("""
                SELECT category, SUM(total_amount) as revenue
                FROM cleaned_data
                GROUP BY category
                ORDER BY revenue DESC
            """).fetchdf()
            
            if not category_data.empty:
                st.bar_chart(category_data.set_index('category'))
    
    except Exception as e:
        st.error(f"Error loading dashboard: {e}")


def show_sql_query(conn):
    """Interactive SQL query interface."""
    st.header("SQL Query Interface")
    st.markdown("Run custom SQL queries against your DuckDB database")
    
    # Show available tables
    tables = conn.execute("SHOW TABLES").fetchall()
    st.write("**Available Tables:**", ", ".join([t[0] for t in tables]))
    
    # Query input
    default_query = "SELECT * FROM cleaned_data LIMIT 10"
    query = st.text_area("Enter SQL Query:", value=default_query, height=150)
    
    if st.button("Run Query"):
        try:
            result = conn.execute(query).fetchdf()
            st.dataframe(result, use_container_width=True)
            
            # Download button
            csv = result.to_csv(index=False)
            st.download_button(
                label="Download CSV",
                data=csv,
                file_name="query_result.csv",
                mime="text/csv"
            )
        except Exception as e:
            st.error(f"Query error: {e}")
    
    # Quick query templates
    st.subheader("Quick Query Templates")
    
    templates = {
        "Top 10 Products": "SELECT product_name, SUM(total_amount) as revenue FROM cleaned_data GROUP BY product_name ORDER BY revenue DESC LIMIT 10",
        "Monthly Revenue": "SELECT DATE_TRUNC('month', date) as month, SUM(total_amount) as revenue FROM cleaned_data WHERE date IS NOT NULL GROUP BY month ORDER BY month",
        "Customer Summary": "SELECT customer_id, COUNT(*) as purchases, SUM(total_amount) as total_spent FROM cleaned_data GROUP BY customer_id ORDER BY total_spent DESC LIMIT 10",
    }
    
    for name, sql in templates.items():
        if st.button(name):
            st.code(sql)


def show_tables(conn):
    """Browse database tables."""
    st.header("Data Tables")
    
    tables = conn.execute("SHOW TABLES").fetchall()
    table_names = [t[0] for t in tables]
    
    selected_table = st.selectbox("Select Table:", table_names)
    
    if selected_table:
        # Show row count
        count = conn.execute(f"SELECT COUNT(*) FROM {selected_table}").fetchone()[0]
        st.write(f"**{count} rows**")
        
        # Show data
        limit = st.slider("Rows to display", 10, 1000, 100)
        data = conn.execute(f"SELECT * FROM {selected_table} LIMIT {limit}").fetchdf()
        st.dataframe(data, use_container_width=True)
        
        # Show schema
        if st.checkbox("Show Schema"):
            schema = conn.execute(f"DESCRIBE {selected_table}").fetchdf()
            st.dataframe(schema)


def show_kpi_reports(conn):
    """Show pre-calculated KPI reports."""
    st.header("KPI Reports")
    
    kpi_tables = conn.execute("""
        SELECT table_name FROM information_schema.tables 
        WHERE table_name LIKE 'kpi_%'
        ORDER BY table_name
    """).fetchall()
    
    if not kpi_tables:
        st.warning("No KPI tables found. Run calculate_kpis.py first.")
        return
    
    selected_kpi = st.selectbox("Select KPI Report:", [t[0] for t in kpi_tables])
    
    if selected_kpi:
        data = conn.execute(f"SELECT * FROM {selected_kpi}").fetchdf()
        
        # Display as table
        st.dataframe(data, use_container_width=True)
        
        # Download option
        csv = data.to_csv(index=False)
        st.download_button(
            label="Download Report (CSV)",
            data=csv,
            file_name=f"{selected_kpi}.csv",
            mime="text/csv"
        )


if __name__ == "__main__":
    main()
