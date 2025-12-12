import pandas as pd
import plotly.express as px
from dash import Dash, dcc, html
from dash.dependencies import Input, Output
import dash_bootstrap_components as dbc 

# --- Configuration ---
# Ensure the 'ecommerce_sales.csv' file has the clean date strings (e.g., '10-12-2025')
DATA_FILE = 'ecommerce_sales.csv' 
# ---------------------

# --- 1. Data Processing and Cleaning ---

def load_and_clean_data(file_path):
    """Loads, cleans, and aggregates the sales data for the dashboard."""
    try:
        df = pd.read_csv(file_path)
    except FileNotFoundError:
        print(f"ERROR: File not found at {file_path}. Please check the file name and path.")
        return pd.DataFrame() 

    # --- RENAME COLUMNS ---
    df.rename(columns={
        'Date': 'Order_Date', 
        'Total_Sales_INR': 'Sales',
        'State': 'Region' # Using State for detailed region analysis
    }, inplace=True)
    
    # Basic Cleaning and Conversion
    df.columns = df.columns.str.replace(' ', '_')
    
    # Convert Date column to datetime format (Using the expected DD-MM-YYYY format)
    if 'Order_Date' in df.columns:
        df['Order_Date'] = pd.to_datetime(df['Order_Date'], format='%d-%m-%Y', errors='coerce')
        df = df.dropna(subset=['Order_Date']) 
    else:
        print("Fatal Error: 'Order_Date' column not found.")
        return pd.DataFrame()

    # Handle missing values in key categorical columns
    if 'Product_Category' in df.columns:
        df['Product_Category'] = df['Product_Category'].fillna('Unknown')
    if 'Region' in df.columns:
        df['Region'] = df['Region'].fillna('Global')

    return df

# Load the cleaned data
df = load_and_clean_data(DATA_FILE)

if df.empty:
    exit()

# Global aggregated data for initial chart display
category_options = [{'label': i, 'value': i} for i in df['Product_Category'].unique()]

# AGGREGATION FIX: Using 'ME' (Month End) instead of 'M'
monthly_data = df.set_index('Order_Date').resample('ME')[['Sales']].sum().reset_index()
region_data = df.groupby('Region')[['Sales']].sum().reset_index()

# --- 2. Dashboard Initialization and Layout (Professional Style) ---

# Initialize app with the Flatly theme
app = Dash(__name__, external_stylesheets=[dbc.themes.FLATLY])

# CRUCIAL LINE FOR GUNICORN DEPLOYMENT
server = app.server 

app.layout = dbc.Container(style={'padding': '20px'}, children=[
# ... rest of your layout    
    # 1. Title Row
    dbc.Row(dbc.Col(
        html.H1("E-Commerce Sales Revenue Dashboard (INR)", className="text-center text-primary mb-4")
    )),
    
    # 2. Filter Row 
    dbc.Row(dbc.Col(
        dbc.Card(dbc.CardBody([
            html.Label("Filter by Product Category:", className="lead"),
            dcc.Dropdown(
                id='category-filter',
                options=category_options,
                value=df['Product_Category'].unique()[0], 
                clearable=False,
                className="mt-2"
            ),
        ])), 
        width=12, lg=6 
    ), className="mb-4 justify-content-center"), 
    
    # 3. Time Series Chart (Full Width)
    dbc.Row(dbc.Col(
        dbc.Card(dbc.CardBody([
            html.H3("Monthly Sales Trend", className="card-title"),
            dcc.Graph(id='sales-time-series')
        ])),
        width=12
    ), className="mb-4"),

    # 4. Dual Chart Row (State Ranking and Product Breakdown)
    dbc.Row([
        # State Sales Ranking Chart (NEW: Replaces Map)
        dbc.Col(
            dbc.Card(dbc.CardBody([
                html.H3("Sales Revenue Rank by State/Region", className="card-title"),
                dcc.Graph(id='state-ranking-chart') # <<< NEW ID
            ])), 
            width=12, lg=6
        ),
        
        # Product Sales Breakdown Bar Chart
        dbc.Col(
            dbc.Card(dbc.CardBody([
                html.H3("Top Selling Products (Units)", className="card-title"),
                dcc.Graph(id='category-bar-chart')
            ])), 
            width=12, lg=6
        )
    ], className="mb-4"),
    
    html.Footer(html.P("Project for minniepark-me | Data Visualization using Dash & Plotly", className="text-center text-muted mt-3"))

])

# --- 3. Dashboard Interactivity (The Callback) ---

@app.callback(
    [Output('sales-time-series', 'figure'),
     Output('state-ranking-chart', 'figure'), # <<< UPDATED OUTPUT
     Output('category-bar-chart', 'figure')],
    [Input('category-filter', 'value')]
)
def update_charts(selected_category):
    """Updates all charts based on the selected product category."""

    # 1. Filter Data based on selection
    df_filtered = df[df['Product_Category'] == selected_category]
    
    # 2. Re-aggregate for filtered charts
    # A. Time Series Data (Using 'ME' for Month End)
    monthly_filtered = df_filtered.set_index('Order_Date').resample('ME')[['Sales']].sum().reset_index()
    
    # B. Regional Data (Grouped by State/Region)
    region_filtered = df_filtered.groupby('Region')[['Sales']].sum().reset_index()
    
    # C. State Sales Ranking (New Aggregation for the Bar Chart)
    # Sort them highest to lowest (ascending=False) and reverse the Y-axis order.
    state_ranking_data = region_filtered.sort_values(by='Sales', ascending=False).reset_index(drop=True)

    # D. Product Sales Breakdown (using Quantity for unit sales count)
    if 'Quantity' in df_filtered.columns:
         product_sales = df_filtered.groupby('Product_Name')['Quantity'].sum().nlargest(10).reset_index()
         y_axis_col = 'Quantity'
         y_axis_title = 'Units Sold'
    else:
         # Fallback to Sales if Quantity is not available
         product_sales = df_filtered.groupby('Product_Name')['Sales'].sum().nlargest(10).reset_index()
         y_axis_col = 'Sales'
         y_axis_title = 'Sales (INR)'
         
    # 3. Create Charts (Plotly Figures)

    # Chart 1: Sales Time Series
    fig_time = px.line(monthly_filtered, x='Order_Date', y='Sales', 
                       title=f'Monthly Sales Trend for {selected_category}',
                       markers=True, 
                       labels={'Sales': 'Total Sales (INR)', 'Order_Date': 'Month'},
                       color_discrete_sequence=['#ff4500'])
    
    # Fix the X-axis range to match data boundaries
    start_date = df_filtered['Order_Date'].min()
    end_date = df_filtered['Order_Date'].max()

    if pd.notna(start_date) and pd.notna(end_date):
        fig_time.update_xaxes(
            range=[start_date, end_date], 
            tickformat="%b %Y" 
        )

    # --- Chart 2: State Sales Ranking Bar Chart (NEW) ---
    fig_ranking = px.bar(state_ranking_data, 
                         x='Sales', 
                         y='Region', # Region (State Name) on the Y-axis
                         orientation='h', # Horizontal bars
                         title=f'Sales Rank by State/Region for {selected_category}',
                         labels={'Region': 'State/Region', 'Sales': 'Total Sales (INR)'},
                         color='Sales',
                         color_continuous_scale=px.colors.sequential.Plasma)
    
    # Ensure best performers are at the top (reversing the y-axis order)
    fig_ranking.update_layout(yaxis={'categoryorder':'total ascending'}) 

    # Chart 3: Product Sales Breakdown Bar Chart
    fig_bar = px.bar(product_sales, x='Product_Name', y=y_axis_col,
                     title=f'Top 10 Selling Products in {selected_category}',
                     labels={'Product_Name': 'Product', y_axis_col: y_axis_title},
                     color=y_axis_col,
                     color_continuous_scale=px.colors.sequential.Sunset)
    fig_bar.update_xaxes(tickangle=45)

    return fig_time, fig_ranking, fig_bar # <<< UPDATED RETURN ORDER

# --- Run the application ---
if __name__ == '__main__':
    app.run(debug=True, port=8050)