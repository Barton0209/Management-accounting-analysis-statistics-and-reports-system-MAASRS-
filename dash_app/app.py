"""
Interactive Dash dashboard for visualizing KPIs from DuckDB.
"""
import dash
from dash import dcc, html, Input, Output, callback
import plotly.express as px
import plotly.graph_objects as go
import duckdb
import polars as pl
from datetime import datetime, timedelta

# Initialize the Dash app
app = dash.Dash(__name__, suppress_callback_exceptions=True)
app.title = "BI Analytics Dashboard"

# Database path
DB_PATH = "data/analytics.db"


def get_connection():
    """Get DuckDB connection."""
    return duckdb.connect(DB_PATH)


def get_date_range(conn):
    """Get available date range from data."""
    try:
        result = conn.execute("""
            SELECT MIN(date), MAX(date) FROM cleaned_data WHERE date IS NOT NULL
        """).fetchone()
        return result[0], result[1]
    except:
        return datetime(2024, 1, 1), datetime(2024, 6, 30)


# App layout
app.layout = html.Div([
    # Header
    html.Div([
        html.H1("📊 BI Analytics Dashboard", 
                style={'textAlign': 'center', 'color': '#2c3e50', 'marginBottom': '10px'}),
        html.P("Powered by DuckDB + Polars + Dash", 
               style={'textAlign': 'center', 'color': '#7f8c8d'})
    ], style={'backgroundColor': '#ecf0f1', 'padding': '20px', 'marginBottom': '20px'}),
    
    # Date Range Selector
    html.Div([
        html.Label("Select Date Range:", style={'fontWeight': 'bold', 'marginRight': '10px'}),
        dcc.DatePickerRange(
            id='date-picker-range',
            min_date_allowed=datetime(2024, 1, 1),
            max_date_allowed=datetime(2024, 12, 31),
            start_date=datetime(2024, 1, 1),
            end_date=datetime(2024, 6, 30),
            display_format='YYYY-MM-DD',
            style={'marginLeft': '10px'}
        ),
    ], style={'textAlign': 'center', 'marginBottom': '20px'}),
    
    # Key Metrics Cards
    html.Div(id='metrics-cards', style={'marginBottom': '30px'}),
    
    # Tabs for different views
    dcc.Tabs([
        dcc.Tab(label='📈 Revenue Trends', children=[
            html.Div(id='revenue-trend-chart', style={'height': '400px'})
        ]),
        dcc.Tab(label='🏷️ Product Performance', children=[
            html.Div(id='product-performance-chart', style={'height': '400px'})
        ]),
        dcc.Tab(label='👥 Customer Analytics', children=[
            html.Div(id='customer-analytics-chart', style={'height': '400px'})
        ]),
        dcc.Tab(label='🌍 Regional Analysis', children=[
            html.Div(id='regional-analysis-chart', style={'height': '400px'})
        ]),
        dcc.Tab(label='👨‍💼 Sales Rep Performance', children=[
            html.Div(id='sales-rep-chart', style={'height': '400px'})
        ]),
    ]),
    
    # Footer
    html.Footer([
        html Hr(),
        html.P("Data refreshes automatically. Last updated: " + datetime.now().strftime("%Y-%m-%d %H:%M"),
               style={'textAlign': 'center', 'color': '#95a5a6', 'fontSize': '12px'})
    ])
], style={'fontFamily': 'Arial, sans-serif', 'margin': '0 auto', 'maxWidth': '1400px', 'padding': '20px'})


@callback(
    [Output('metrics-cards', 'children'),
     Output('revenue-trend-chart', 'children'),
     Output('product-performance-chart', 'children'),
     Output('customer-analytics-chart', 'children'),
     Output('regional-analysis-chart', 'children'),
     Output('sales-rep-chart', 'children')],
    [Input('date-picker-range', 'start_date'),
     Input('date-picker-range', 'end_date')]
)
def update_dashboard(start_date, end_date):
    """Update all dashboard components based on date selection."""
    conn = get_connection()
    
    # Convert string dates to datetime
    if start_date and end_date:
        start_dt = datetime.fromisoformat(start_date)
        end_dt = datetime.fromisoformat(end_date)
    else:
        start_dt, end_dt = get_date_range(conn)
    
    date_filter = f"WHERE date BETWEEN '{start_dt.date()}' AND '{end_dt.date()}'"
    
    # 1. Key Metrics Cards
    try:
        metrics = conn.execute(f"""
            SELECT 
                COUNT(*) as total_transactions,
                SUM(total_amount) as total_revenue,
                SUM(quantity) as total_units,
                AVG(total_amount) as avg_transaction,
                COUNT(DISTINCT customer_id) as unique_customers
            FROM cleaned_data
            {date_filter}
        """).fetchone()
        
        metrics_cards = html.Div([
            html.Div([
                html.H3(f"${metrics[1]:,.2f}" if metrics[1] else "$0", 
                       style={'color': '#3498db', 'margin': '0'}),
                html.P("Total Revenue", style={'margin': '0', 'color': '#7f8c8d'})
            ], style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '8px', 
                     'boxShadow': '0 2px 4px rgba(0,0,0,0.1)', 'textAlign': 'center', 'flex': '1', 'margin': '10px'}),
            
            html.Div([
                html.H3(f"{metrics[0]:,}" if metrics[0] else "0", 
                       style={'color': '#2ecc71', 'margin': '0'}),
                html.P("Transactions", style={'margin': '0', 'color': '#7f8c8d'})
            ], style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '8px', 
                     'boxShadow': '0 2px 4px rgba(0,0,0,0.1)', 'textAlign': 'center', 'flex': '1', 'margin': '10px'}),
            
            html.Div([
                html.H3(f"${metrics[3]:,.2f}" if metrics[3] else "$0", 
                       style={'color': '#e74c3c', 'margin': '0'}),
                html.P("Avg Transaction", style={'margin': '0', 'color': '#7f8c8d'})
            ], style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '8px', 
                     'boxShadow': '0 2px 4px rgba(0,0,0,0.1)', 'textAlign': 'center', 'flex': '1', 'margin': '10px'}),
            
            html.Div([
                html.H3(f"{metrics[4]:,}" if metrics[4] else "0", 
                       style={'color': '#f39c12', 'margin': '0'}),
                html.P("Unique Customers", style={'margin': '0', 'color': '#7f8c8d'})
            ], style={'backgroundColor': 'white', 'padding': '20px', 'borderRadius': '8px', 
                     'boxShadow': '0 2px 4px rgba(0,0,0,0.1)', 'textAlign': 'center', 'flex': '1', 'margin': '10px'}),
        ], style={'display': 'flex', 'justifyContent': 'space-around', 'flexWrap': 'wrap'})
        
    except Exception as e:
        metrics_cards = html.P(f"Error loading metrics: {str(e)}")
    
    # 2. Revenue Trend Chart
    try:
        daily_data = conn.execute(f"""
            SELECT date, SUM(total_amount) as revenue
            FROM cleaned_data
            {date_filter}
            GROUP BY date
            ORDER BY date
        """).fetchdf()
        
        if not daily_data.empty:
            fig = px.line(daily_data, x='date', y='revenue', 
                         title='Daily Revenue Trend',
                         labels={'date': 'Date', 'revenue': 'Revenue ($)'})
            fig.update_layout(hovermode='x unified', height=400)
            revenue_chart = dcc.Graph(figure=fig, style={'height': '400px'})
        else:
            revenue_chart = html.P("No data available for selected period")
    except Exception as e:
        revenue_chart = html.P(f"Error: {str(e)}")
    
    # 3. Product Performance Chart
    try:
        product_data = conn.execute(f"""
            SELECT product_name, SUM(total_amount) as revenue, SUM(quantity) as units
            FROM cleaned_data
            {date_filter}
            GROUP BY product_name
            ORDER BY revenue DESC
            LIMIT 10
        """).fetchdf()
        
        if not product_data.empty:
            fig = px.bar(product_data, x='product_name', y='revenue', 
                        title='Top 10 Products by Revenue',
                        labels={'product_name': 'Product', 'revenue': 'Revenue ($)'},
                        color='revenue', color_continuous_scale='Blues')
            fig.update_layout(xaxis_tickangle=-45, height=400)
            product_chart = dcc.Graph(figure=fig, style={'height': '400px'})
        else:
            product_chart = html.P("No data available")
    except Exception as e:
        product_chart = html.P(f"Error: {str(e)}")
    
    # 4. Customer Analytics
    try:
        customer_data = conn.execute(f"""
            SELECT customer_id, COUNT(*) as purchases, SUM(total_amount) as total_spent
            FROM cleaned_data
            {date_filter}
            GROUP BY customer_id
            ORDER BY total_spent DESC
            LIMIT 15
        """).fetchdf()
        
        if not customer_data.empty:
            fig = px.scatter(customer_data, x='purchases', y='total_spent',
                            title='Customer Value Matrix',
                            labels={'purchases': 'Number of Purchases', 'total_spent': 'Total Spent ($)'},
                            size='total_spent', hover_data=['customer_id'])
            fig.update_layout(height=400)
            customer_chart = dcc.Graph(figure=fig, style={'height': '400px'})
        else:
            customer_chart = html.P("No data available")
    except Exception as e:
        customer_chart = html.P(f"Error: {str(e)}")
    
    # 5. Regional Analysis
    try:
        region_data = conn.execute(f"""
            SELECT region, SUM(total_amount) as revenue, COUNT(*) as transactions
            FROM cleaned_data
            {date_filter}
            GROUP BY region
            ORDER BY revenue DESC
        """).fetchdf()
        
        if not region_data.empty:
            fig = px.pie(region_data, values='revenue', names='region',
                        title='Revenue by Region',
                        hole=0.4)
            fig.update_layout(height=400)
            region_chart = dcc.Graph(figure=fig, style={'height': '400px'})
        else:
            region_chart = html.P("No data available")
    except Exception as e:
        region_chart = html.P(f"Error: {str(e)}")
    
    # 6. Sales Rep Performance
    try:
        rep_data = conn.execute(f"""
            SELECT sales_rep, SUM(total_amount) as total_sales, COUNT(*) as deals
            FROM cleaned_data
            {date_filter}
            GROUP BY sales_rep
            ORDER BY total_sales DESC
        """).fetchdf()
        
        if not rep_data.empty:
            fig = px.bar(rep_data, x='sales_rep', y='total_sales',
                        title='Sales Representative Performance',
                        labels={'sales_rep': 'Sales Rep', 'total_sales': 'Total Sales ($)'},
                        color='total_sales', color_continuous_scale='Viridis')
            fig.update_layout(height=400)
            rep_chart = dcc.Graph(figure=fig, style={'height': '400px'})
        else:
            rep_chart = html.P("No data available")
    except Exception as e:
        rep_chart = html.P(f"Error: {str(e)}")
    
    conn.close()
    
    return metrics_cards, revenue_chart, product_chart, customer_chart, region_chart, rep_chart


if __name__ == '__main__':
    print("Starting Dash Analytics Dashboard...")
    print("Open http://127.0.0.1:8050 in your browser")
    app.run_server(debug=True, host='0.0.0.0', port=8050)
