import streamlit as st
import yfinance as yf
import pandas as pd
import datetime
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import zipfile
import io
import time

# Set page configurations
st.set_page_config(
    page_title="Stock OHLC Data App",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS to elevate UI styling (Modern Dark/Light aesthetic with smooth transitions)
st.markdown("""
    <style>
    /* Custom container padding */
    .reportview-container .main .block-container {
        padding-top: 2rem;
    }
    
    /* Header Gradient styling */
    .title-gradient {
        background: linear-gradient(135deg, #3b82f6 0%, #10b981 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 800;
        font-size: 2.8rem;
        margin-bottom: 0.5rem;
        text-align: left;
    }
    
    .subtitle {
        color: #6b7280;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
    
    /* Sleek card container */
    .metric-card {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 12px;
        padding: 1.5rem;
        box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06);
        margin-bottom: 1rem;
    }
    
    /* Download button styling */
    div.stDownloadButton > button {
        background: linear-gradient(135deg, #10b981 0%, #059669 100%);
        color: white !important;
        border: none;
        padding: 0.6rem 2rem;
        font-weight: 600;
        border-radius: 8px;
        transition: all 0.3s ease;
        box-shadow: 0 4px 10px rgba(16, 185, 129, 0.3);
    }
    div.stDownloadButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 15px rgba(16, 185, 129, 0.4);
    }
    </style>
""", unsafe_allow_html=True)

# App mode selection in Sidebar
st.sidebar.markdown("# 🧭 Navigation")
app_mode = st.sidebar.radio(
    "Choose Mode",
    ["🔍 Single Ticker Search", "📦 Batch Import & Export", "🎯 Stock Screener"]
)

# Common defaults
today = datetime.date.today()
default_start = today - datetime.timedelta(days=365) # 1 year ago
interval_map = {
    "Daily": "1d",
    "Weekly": "1wk",
    "Monthly": "1mo"
}

# ----------------- MODE 1: SINGLE TICKER SEARCH -----------------
if app_mode == "🔍 Single Ticker Search":
    st.markdown("<h1 class='title-gradient'>📈 Stock Market Data App</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>Fetch historical OHLC data, visualize stock performance, and download custom CSV files.</p>", unsafe_allow_html=True)

    # Sidebar inputs specific to Single Ticker mode
    st.sidebar.markdown("## ⚙️ Configuration")
    
    # Quick select options
    st.sidebar.markdown("**Quick Ticker Suggestions:**")
    col_t1, col_t2, col_t3 = st.sidebar.columns(3)
    with col_t1:
        if st.button("AAPL"):
            st.session_state['ticker_input'] = "AAPL"
    with col_t2:
        if st.button("TSLA"):
            st.session_state['ticker_input'] = "TSLA"
    with col_t3:
        if st.button("BTC-USD"):
            st.session_state['ticker_input'] = "BTC-USD"

    # Default state initialization
    if 'ticker_input' not in st.session_state:
        st.session_state['ticker_input'] = "AAPL"

    ticker_symbol = st.sidebar.text_input(
        "Enter Stock Ticker Symbol",
        value=st.session_state['ticker_input'],
        help="Examples: AAPL (Apple), MSFT (Microsoft), TSLA (Tesla), Reliance Industries (RELIANCE.NS)"
    ).strip().upper()

    # Sync sidebar state if user types manually
    st.session_state['ticker_input'] = ticker_symbol

    timeframe = st.sidebar.selectbox(
        "Select Timeframe",
        options=["Daily", "Weekly", "Monthly"],
        index=0
    )
    interval = interval_map[timeframe]

    st.sidebar.markdown("**Date Range**")
    start_date = st.sidebar.date_input("Start Date", default_start)
    end_date = st.sidebar.date_input("End Date", today)

    # Verify dates are valid
    if start_date > end_date:
        st.sidebar.error("Error: Start Date must be before or equal to End Date.")

    st.sidebar.button("Fetch Data", width="stretch")

    # Fetch and Render Dashboard
    if ticker_symbol:
        if start_date <= end_date:
            with st.spinner(f"Fetching data for {ticker_symbol}..."):
                try:
                    # Create Ticker object and get history
                    stock = yf.Ticker(ticker_symbol)
                    df = stock.history(start=start_date, end=end_date, interval=interval)
                    
                    if df.empty:
                        st.error(f"No data found for symbol **{ticker_symbol}** between **{start_date}** and **{end_date}**. Please check the ticker symbol and date range.")
                    else:
                        # Successfully fetched data, let's display statistics & visualizations
                        try:
                            company_name = stock.info.get('longName', ticker_symbol)
                        except Exception:
                            company_name = ticker_symbol
                        
                        st.success(f"Successfully loaded data for **{company_name}** ({ticker_symbol})!")
                        
                        # --- METRICS SECTION ---
                        latest_data = df.iloc[-1]
                        first_data = df.iloc[0]
                        
                        latest_close = latest_data['Close']
                        highest_high = df['High'].max()
                        lowest_low = df['Low'].min()
                        
                        price_change = latest_close - first_data['Close']
                        percent_change = (price_change / first_data['Close']) * 100
                        
                        metric_cols = st.columns(4)
                        is_low_price = latest_close < 1.0
                        dec_places = 4 if is_low_price else 2
                        
                        with metric_cols[0]:
                            st.metric(
                                label="Latest Close Price",
                                value=f"${latest_close:,.{dec_places}f}",
                                delta=f"{price_change:+,.{dec_places}f} ({percent_change:+.2f}%)"
                            )
                        with metric_cols[1]:
                            st.metric(
                                label="Period High",
                                value=f"${highest_high:,.{dec_places}f}"
                            )
                        with metric_cols[2]:
                            st.metric(
                                label="Period Low",
                                value=f"${lowest_low:,.{dec_places}f}"
                            )
                        with metric_cols[3]:
                            avg_volume = df['Volume'].mean()
                            st.metric(
                                label="Avg. Period Volume",
                                value=f"{avg_volume:,.0f}"
                            )
                        
                        st.markdown("---")
                        
                        # --- CHARTS SECTION ---
                        st.markdown("### 📊 Interactive Visualizations")
                        chart_tab1, chart_tab2 = st.tabs(["🕯️ Candlestick & Volume Chart", "📈 Simple Line Chart"])
                        
                        plot_df = df.copy()
                        plot_df.index = plot_df.index.tz_localize(None)
                        
                        with chart_tab1:
                            fig = make_subplots(
                                rows=2, cols=1, 
                                shared_xaxes=True, 
                                vertical_spacing=0.08, 
                                row_heights=[0.7, 0.3]
                            )
                            fig.add_trace(
                                go.Candlestick(
                                    x=plot_df.index,
                                    open=plot_df['Open'],
                                    high=plot_df['High'],
                                    low=plot_df['Low'],
                                    close=plot_df['Close'],
                                    name="OHLC"
                                ),
                                row=1, col=1
                            )
                            
                            if interval == "1d" and len(plot_df) >= 20:
                                plot_df['SMA20'] = plot_df['Close'].rolling(window=20).mean()
                                fig.add_trace(
                                    go.Scatter(
                                        x=plot_df.index, 
                                        y=plot_df['SMA20'], 
                                        line=dict(color='#ef4444', width=1.5), 
                                        name='20 SMA'
                                    ),
                                    row=1, col=1
                                )
                            
                            fig.add_trace(
                                go.Bar(
                                    x=plot_df.index,
                                    y=plot_df['Volume'],
                                    marker_color='#3b82f6',
                                    name="Volume"
                                ),
                                row=2, col=1
                            )
                            
                            fig.update_layout(
                                title=f"{ticker_symbol} Candlestick & Volume Chart",
                                xaxis_rangeslider_visible=False,
                                height=600,
                                margin=dict(l=40, r=40, t=40, b=40),
                                hovermode="x unified"
                            )
                            fig.update_yaxes(title_text="Price ($)", row=1, col=1)
                            fig.update_yaxes(title_text="Volume", row=2, col=1)
                            st.plotly_chart(fig, width="stretch")
                        
                        with chart_tab2:
                            line_fig = px.line(
                                plot_df, 
                                x=plot_df.index, 
                                y='Close', 
                                title=f"{ticker_symbol} Closing Price Trend",
                                labels={'Close': 'Closing Price ($)', 'Date': 'Date'}
                            )
                            line_fig.update_traces(line_color='#10b981', line_width=2.5)
                            line_fig.update_layout(
                                height=500,
                                margin=dict(l=40, r=40, t=40, b=40)
                            )
                            st.plotly_chart(line_fig, width="stretch")
                            
                        st.markdown("---")
                        
                        # --- DATA TABLE & EXPORT SECTION ---
                        st.markdown("### 📋 Historical Data & CSV Download")
                        
                        view_df = df.copy()
                        view_df.index = view_df.index.tz_localize(None)
                        csv_df = view_df.reset_index()
                        csv_df['Date'] = csv_df['Date'].dt.strftime('%Y-%m-%d')
                        
                        columns_to_keep = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume']
                        columns_to_keep = [col for col in columns_to_keep if col in csv_df.columns]
                        csv_df = csv_df[columns_to_keep]
                        
                        decimals = 4 if is_low_price else 2
                        for col in ['Open', 'High', 'Low', 'Close']:
                            if col in csv_df.columns:
                                csv_df[col] = csv_df[col].round(decimals)
                        
                        if 'Volume' in csv_df.columns:
                            csv_df['Volume'] = csv_df['Volume'].astype(int)
                        
                        st.dataframe(
                            csv_df,
                            width="stretch",
                            hide_index=True
                        )
                        
                        csv_data = csv_df.to_csv(index=False).encode('utf-8')
                        file_name = f"{ticker_symbol}_{timeframe.lower()}_ohlc_{start_date}_to_{end_date}.csv"
                        
                        st.markdown("##### 📥 Export Data")
                        st.download_button(
                            label="⬇️ Download Data as CSV",
                            data=csv_data,
                            file_name=file_name,
                            mime='text/csv',
                            width="stretch"
                        )
                        
                except Exception as e:
                    st.error(f"An error occurred while fetching data: {str(e)}")
        else:
            st.warning("Please correct the date range configurations in the sidebar.")

# ----------------- MODE 2: BATCH IMPORT & EXPORT -----------------
elif app_mode == "📦 Batch Import & Export":
    st.markdown("<h1 class='title-gradient'>📦 Batch Data Fetcher</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>Upload a CSV file containing stock symbols, fetch OHLC data in bulk, and download everything as a single ZIP archive.</p>", unsafe_allow_html=True)

    # Initialize batch session state variables to survive download click reruns
    if 'batch_zip_data' not in st.session_state:
        st.session_state['batch_zip_data'] = None
    if 'batch_success_count' not in st.session_state:
        st.session_state['batch_success_count'] = 0
    if 'batch_failures' not in st.session_state:
        st.session_state['batch_failures'] = []
    if 'batch_total_count' not in st.session_state:
        st.session_state['batch_total_count'] = 0
    if 'batch_filename' not in st.session_state:
        st.session_state['batch_filename'] = ""

    # Sidebar inputs specific to Batch mode
    st.sidebar.markdown("## ⚙️ Batch Configurations")
    
    add_ns = st.sidebar.toggle(
        "Append '.NS' suffix to symbols",
        value=False,
        help="Enable this to append '.NS' suffix for Indian NSE Stocks (e.g. RELIANCE becomes RELIANCE.NS)"
    )
    
    batch_timeframe = st.sidebar.selectbox(
        "Select Timeframe",
        options=["Daily", "Weekly", "Monthly"],
        index=0,
        key="batch_timeframe_select"
    )
    interval_val = interval_map[batch_timeframe]

    st.sidebar.markdown("**Date Range**")
    batch_start_date = st.sidebar.date_input("Start Date", default_start, key="batch_start")
    batch_end_date = st.sidebar.date_input("End Date", today, key="batch_end")

    # Main area uploader
    st.markdown("### 1. Upload Stock Symbols List")
    uploaded_file = st.file_uploader(
        "Upload CSV file (Must contain a column named 'Symbol')", 
        type=["csv"],
        help="Upload the stock list CSV here. For reference, you can use the Nifty 50 list file."
    )

    if uploaded_file is not None:
        try:
            # Parse the uploaded CSV
            df_upload = pd.read_csv(uploaded_file)
            
            # Find the 'Symbol' column case-insensitively
            symbol_col = None
            for col in df_upload.columns:
                if col.strip().lower() == 'symbol':
                    symbol_col = col
                    break
            
            if symbol_col is None:
                st.error("❌ Error: Could not find a 'Symbol' column in the uploaded CSV. Please check the file headers.")
                st.markdown("**Expected CSV Headers Example:**")
                st.code("Symbol, Company Name, Industry\nAAPL, Apple Inc, Technology\nMSFT, Microsoft Corporation, Technology")
            else:
                # Extract unique valid symbols
                symbols = df_upload[symbol_col].dropna().unique()
                symbols = [str(s).strip() for s in symbols if str(s).strip()]
                
                st.success(f"CSV uploaded successfully! Found **{len(symbols)}** unique stock symbol(s).")
                
                # Show preview of symbols
                with st.expander("🔍 Preview uploaded symbols"):
                    col_preview = st.columns(5)
                    for i, sym in enumerate(symbols[:25]):
                        with col_preview[i % 5]:
                            st.code(sym + (".NS" if add_ns else ""))
                    if len(symbols) > 25:
                        st.caption(f"... and {len(symbols) - 25} more symbols.")

                st.markdown("---")
                st.markdown("### 2. Start Batch Extraction")
                
                if batch_start_date > batch_end_date:
                    st.error("Error: Start Date must be before or equal to End Date.")
                else:
                    # Execute button in the sidebar or main page
                    start_batch = st.sidebar.button("🚀 Start Batch Download", width="stretch")
                    
                    if start_batch:
                        # Reset session states
                        st.session_state['batch_zip_data'] = None
                        st.session_state['batch_success_count'] = 0
                        st.session_state['batch_failures'] = []
                        st.session_state['batch_total_count'] = len(symbols)
                        
                        progress_bar = st.progress(0.0)
                        status_text = st.empty()
                        
                        zip_buffer = io.BytesIO()
                        success_count = 0
                        failures = []
                        
                        # Loop through and fetch OHLC data
                        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
                            for idx, sym in enumerate(symbols):
                                query_symbol = sym + ".NS" if add_ns else sym
                                status_text.markdown(f"Fetching data for **{query_symbol}** ({idx+1}/{len(symbols)})...")
                                progress_bar.progress(idx / len(symbols))
                                
                                try:
                                    stock = yf.Ticker(query_symbol)
                                    df_sym = stock.history(start=batch_start_date, end=batch_end_date, interval=interval_val)
                                    
                                    if df_sym.empty:
                                        failures.append((sym, "No historical data found in this range"))
                                    else:
                                        # Format index and columns
                                        df_formatted = df_sym.copy()
                                        df_formatted.index = df_formatted.index.tz_localize(None)
                                        df_formatted = df_formatted.reset_index()
                                        
                                        columns_keep = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume']
                                        columns_keep = [c for c in columns_keep if c in df_formatted.columns]
                                        df_formatted = df_formatted[columns_keep]
                                        
                                        if 'Date' in df_formatted.columns:
                                            df_formatted['Date'] = df_formatted['Date'].dt.strftime('%Y-%m-%d')
                                        
                                        # Round formatting
                                        is_low_price = df_formatted['Close'].iloc[-1] < 1.0 if 'Close' in df_formatted.columns else False
                                        dec_places = 4 if is_low_price else 2
                                        for col in ['Open', 'High', 'Low', 'Close']:
                                            if col in df_formatted.columns:
                                                df_formatted[col] = df_formatted[col].round(dec_places)
                                        if 'Volume' in df_formatted.columns:
                                            df_formatted['Volume'] = df_formatted['Volume'].astype(int)
                                        
                                        # Write to Zip
                                        csv_str = df_formatted.to_csv(index=False)
                                        zip_file.writestr(f"{sym}_ohlc.csv", csv_str)
                                        success_count += 1
                                        
                                except Exception as e:
                                    failures.append((sym, str(e)))
                                
                                # Respectful throttling
                                time.sleep(0.05)
                        
                        progress_bar.progress(1.0)
                        status_text.success("🎉 Batch extraction complete!")
                        
                        # Save results to session state
                        st.session_state['batch_zip_data'] = zip_buffer.getvalue()
                        st.session_state['batch_success_count'] = success_count
                        st.session_state['batch_failures'] = failures
                        st.session_state['batch_filename'] = f"stock_ohlc_{batch_timeframe.lower()}_{batch_start_date}_to_{batch_end_date}.zip"

                    # Render Results and Download Button from Session State (persistent)
                    if st.session_state['batch_zip_data'] is not None:
                        st.markdown("### 📊 Extraction Results")
                        
                        success_num = st.session_state['batch_success_count']
                        total_num = st.session_state['batch_total_count']
                        st.success(f"Successfully downloaded data for **{success_num}** of **{total_num}** symbols.")
                        
                        # Download Button
                        st.markdown("##### 📥 Download Archive")
                        st.download_button(
                            label=f"⬇️ Download All Zipped CSVs ({st.session_state['batch_filename']})",
                            data=st.session_state['batch_zip_data'],
                            file_name=st.session_state['batch_filename'],
                            mime="application/zip",
                            width="stretch"
                        )
                        
                        # Show failures
                        failures_list = st.session_state['batch_failures']
                        if failures_list:
                            with st.expander(f"⚠️ Show failures / missing data ({len(failures_list)} symbol(s))"):
                                for fail_sym, reason in failures_list:
                                    st.write(f"- **{fail_sym}**: {reason}")
        
        except Exception as e:
            st.error(f"Error reading CSV file: {str(e)}")
    else:
        # Help details for the user before uploading
        st.info("👈 Use the sidebar config and upload a CSV file above to begin.")
        st.markdown("""
        ### CSV Template Structure
        Your input CSV must contain at least one column named exactly **`Symbol`** (case-insensitive) containing stock tickers. Other columns will be ignored.
        
        | Symbol | Company Name |
        |---|---|
        | AAPL | Apple Inc. |
        | TSLA | Tesla Inc. |
        | RELIANCE | Reliance Industries |
        
        *Note: If downloading Indian stocks from the NSE, you can upload symbols as `RELIANCE` and slide the **"Append '.NS' suffix to symbols"** toggle in the sidebar.*
        """)

# ----------------- MODE 3: STOCK SCREENER -----------------
elif app_mode == "🎯 Stock Screener":
    st.markdown("<h1 class='title-gradient'>🎯 Stock Screener</h1>", unsafe_allow_html=True)
    st.markdown("<p class='subtitle'>Upload a CSV file containing stock symbols, configure the Moving Average, and screen for stocks trading above the line.</p>", unsafe_allow_html=True)

    # Initialize screener session states
    if 'screener_results' not in st.session_state:
        st.session_state['screener_results'] = None
    if 'screener_failures' not in st.session_state:
        st.session_state['screener_failures'] = []

    # Sidebar inputs specific to Screener mode
    st.sidebar.markdown("## ⚙️ Screener Configurations")
    
    screener_add_ns = st.sidebar.toggle(
        "Append '.NS' suffix to symbols",
        value=False,
        key="screener_add_ns",
        help="Enable this to append '.NS' suffix for Indian NSE Stocks"
    )
    
    ma_period = st.sidebar.number_input(
        "Moving Average Period (Days)",
        min_value=2,
        max_value=500,
        value=50,
        step=1,
        help="The number of periods (days) to calculate the moving average"
    )
    
    ma_type = st.sidebar.selectbox(
        "Moving Average Type",
        options=["Simple Moving Average (SMA)", "Exponential Moving Average (EMA)"],
        index=0
    )
    
    st.sidebar.markdown("**Date Range**")
    screener_start_date = st.sidebar.date_input("Start Date", default_start, key="screener_start")
    screener_end_date = st.sidebar.date_input("End Date", today, key="screener_end")

    # Main area uploader
    st.markdown("### 1. Upload Stock Symbols List")
    uploaded_file = st.file_uploader(
        "Upload CSV file (Must contain a column named 'Symbol')", 
        type=["csv"],
        key="screener_uploader",
        help="Upload the stock list CSV here. We'll extract tickers from the 'Symbol' column."
    )

    if uploaded_file is not None:
        try:
            df_upload = pd.read_csv(uploaded_file)
            
            # Find the 'Symbol' column case-insensitively
            symbol_col = None
            for col in df_upload.columns:
                if col.strip().lower() == 'symbol':
                    symbol_col = col
                    break
            
            if symbol_col is None:
                st.error("❌ Error: Could not find a 'Symbol' column in the uploaded CSV. Please check the file headers.")
            else:
                symbols = df_upload[symbol_col].dropna().unique()
                symbols = [str(s).strip() for s in symbols if str(s).strip()]
                
                st.success(f"CSV uploaded successfully! Found **{len(symbols)}** unique stock symbol(s).")
                
                with st.expander("🔍 Preview uploaded symbols"):
                    col_preview = st.columns(5)
                    for i, sym in enumerate(symbols[:25]):
                        with col_preview[i % 5]:
                            st.code(sym + (".NS" if screener_add_ns else ""))
                    if len(symbols) > 25:
                        st.caption(f"... and {len(symbols) - 25} more symbols.")

                st.markdown("---")
                st.markdown("### 2. Run Screener")
                
                if screener_start_date > screener_end_date:
                    st.error("Error: Start Date must be before or equal to End Date.")
                else:
                    run_screen = st.sidebar.button("🚀 Run Screener", width="stretch")
                    
                    if run_screen:
                        progress_bar = st.progress(0.0)
                        status_text = st.empty()
                        
                        results = []
                        failures = []
                        
                        for idx, sym in enumerate(symbols):
                            query_symbol = sym + ".NS" if screener_add_ns else sym
                            status_text.markdown(f"Screening **{query_symbol}** ({idx+1}/{len(symbols)})...")
                            progress_bar.progress(idx / len(symbols))
                            
                            try:
                                # Fetch extra days before start_date to make sure MA calculation is accurate
                                start_buffer_date = screener_start_date - datetime.timedelta(days=int(ma_period * 1.5) + 10)
                                stock = yf.Ticker(query_symbol)
                                df_sym = stock.history(start=start_buffer_date, end=screener_end_date, interval="1d")
                                
                                if df_sym.empty or len(df_sym) < ma_period:
                                    failures.append((sym, f"Not enough data (needed at least {ma_period} days)"))
                                else:
                                    df_sym = df_sym.copy()
                                    df_sym.index = df_sym.index.tz_localize(None)
                                    if ma_type.startswith("Simple"):
                                        df_sym['MA'] = df_sym['Close'].rolling(window=int(ma_period)).mean()
                                    else:
                                        df_sym['MA'] = df_sym['Close'].ewm(span=int(ma_period), adjust=False).mean()
                                    
                                    # Filter to user's desired date range
                                    df_filtered = df_sym.loc[pd.Timestamp(screener_start_date):pd.Timestamp(screener_end_date)]
                                    if df_filtered.empty:
                                        failures.append((sym, "No data in the requested date range after filtering"))
                                    else:
                                        latest_row = df_filtered.iloc[-1]
                                        latest_close = latest_row['Close']
                                        latest_ma = latest_row['MA']
                                        
                                        if pd.isna(latest_ma):
                                            failures.append((sym, "Calculated Moving Average value is NaN"))
                                        else:
                                            is_above = latest_close > latest_ma
                                            pct_diff = ((latest_close - latest_ma) / latest_ma) * 100
                                            
                                            results.append({
                                                "Symbol": sym,
                                                "Latest Close": latest_close,
                                                f"MA ({ma_period})": latest_ma,
                                                "% Above MA": pct_diff,
                                                "Status": "Above" if is_above else "Below",
                                                "Volume": int(latest_row['Volume']) if 'Volume' in latest_row else 0
                                            })
                            except Exception as e:
                                failures.append((sym, str(e)))
                            
                            time.sleep(0.05)
                            
                        progress_bar.progress(1.0)
                        status_text.success("🎉 Screening complete!")
                        
                        df_res = pd.DataFrame(results)
                        st.session_state['screener_results'] = df_res
                        st.session_state['screener_failures'] = failures

                    if st.session_state['screener_results'] is not None:
                        df_res = st.session_state['screener_results']
                        failures = st.session_state['screener_failures']
                        
                        if df_res.empty:
                            st.warning("No stocks had valid data for screening.")
                        else:
                            # Filter to only show stocks ABOVE the moving average
                            df_above = df_res[df_res['Status'] == 'Above'].copy()
                            
                            # Layout metrics
                            col_m1, col_m2, col_m3 = st.columns(3)
                            with col_m1:
                                st.metric("Total Screened", len(df_res))
                            with col_m2:
                                st.metric("Stocks Above MA", len(df_above), delta=f"{len(df_above)/len(df_res)*100:.1f}%")
                            with col_m3:
                                st.metric("Stocks Below MA", len(df_res) - len(df_above))
                            
                            st.markdown("### 📈 Stocks Trading Above the Moving Average")
                            if df_above.empty:
                                st.info("No stocks are currently trading above their moving average.")
                            else:
                                # Format decimals
                                df_above['Latest Close'] = df_above['Latest Close'].round(2)
                                df_above[f'MA ({ma_period})'] = df_above[f'MA ({ma_period})'].round(2)
                                df_above['% Above MA'] = df_above['% Above MA'].round(2)
                                
                                st.dataframe(df_above, width="stretch", hide_index=True)
                                
                                # Download option
                                csv_data = df_above.to_csv(index=False).encode('utf-8')
                                st.download_button(
                                    label="⬇️ Download Screened Stocks CSV",
                                    data=csv_data,
                                    file_name=f"screener_above_ma{ma_period}_{today}.csv",
                                    mime="text/csv",
                                    width="stretch"
                                )
                                
                            # Show all results in an expander
                            with st.expander("📋 Show All Screened Stocks (Above & Below)"):
                                df_res_formatted = df_res.copy()
                                df_res_formatted['Latest Close'] = df_res_formatted['Latest Close'].round(2)
                                df_res_formatted[f'MA ({ma_period})'] = df_res_formatted[f'MA ({ma_period})'].round(2)
                                df_res_formatted['% Above MA'] = df_res_formatted['% Above MA'].round(2)
                                st.dataframe(df_res_formatted, width="stretch", hide_index=True)
                        
                        if failures:
                            with st.expander(f"⚠️ Show failures / missing data ({len(failures)} symbol(s))"):
                                for fail_sym, reason in failures:
                                    st.write(f"- **{fail_sym}**: {reason}")
        except Exception as e:
            st.error(f"Error reading CSV file: {str(e)}")
    else:
        st.info("👈 Use the sidebar config and upload a CSV file above to begin.")
