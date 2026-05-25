import streamlit as st
import yfinance as yf
import pandas as pd

# Set up mobile-friendly page config
st.set_page_config(page_title="Swing Trade Agent", layout="centered")

st.title("📈 High-Success Swing Trading Scanner")
st.write("Analyzes Stage 2 structure, volume surges, and market relative strength.")

# User Input: Let's you add or remove tickers on the fly from your phone
ticker_input = st.text_input(
    "Enter Stock Tickers (separated by commas):", 
    "RELIANCE.NS, TATAMOTORS.NS, SBIN.NS, TCS.NS"
)

# Convert input string into a clean Python list
watch_list = [t.strip().upper() for t in ticker_input.split(",") if t.strip()]

def analyze_swing_setup(ticker_symbol, benchmark_symbol="^NSEI"):
    try:
        stock = yf.Ticker(ticker_symbol)
        df = stock.history(period="1y")
        
        benchmark = yf.Ticker(benchmark_symbol)
        df_bench = benchmark.history(period="1y")
        
        if len(df) < 200:
            return {"Ticker": ticker_symbol, "Action Status": "Insufficient Data"}
            
        # Metrics Calculations
        df['50_SMA'] = df['Close'].rolling(window=50).mean()
        df['150_SMA'] = df['Close'].rolling(window=150).mean()
        df['200_SMA'] = df['Close'].rolling(window=200).mean()
        df['20_Vol_EMA'] = df['Volume'].rolling(window=20).mean()
        
        latest_price = df['Close'].iloc[-1]
        v_50 = df['50_SMA'].iloc[-1]
        v_150 = df['150_SMA'].iloc[-1]
        v_200 = df['200_SMA'].iloc[-1]
        
        # Conditions Evaluation
        is_slope_up = v_200 > df['200_SMA'].iloc[-20]
        cond_ma_alignment = (latest_price > v_50 > v_150 > v_200) and is_slope_up
        
        high_52_week = df['High'].max()
        proximity_to_high = ((high_52_week - latest_price) / high_52_week) * 100
        cond_near_high = proximity_to_high <= 25
        
        volume_ratio = latest_volume = df['Volume'].iloc[-1] / df['20_Vol_EMA'].iloc[-1]
        cond_volume_strength = volume_ratio > 1.2
        
        stock_3m_perf = ((df['Close'].iloc[-1] - df['Close'].iloc[-60]) / df['Close'].iloc[-60]) * 100
        bench_3m_perf = ((df_bench['Close'].iloc[-1] - df_bench['Close'].iloc[-60]) / df_bench['Close'].iloc[-60]) * 100
        cond_relative_strength = stock_3m_perf > bench_3m_perf
        
        df_bench['50_SMA'] = df_bench['Close'].rolling(window=50).mean()
        macro_bullish = df_bench['Close'].iloc[-1] > df_bench['50_SMA'].iloc[-1]
        
        score = sum([cond_ma_alignment, cond_near_high, cond_volume_strength, cond_relative_strength])
        
        status = "WATCHLIST (Strong)"
        if score == 4 and macro_bullish:
            status = "🔥 BUY BREAKOUT"
        elif not cond_ma_alignment:
            status = "IGNORE (Weak Trend)"
            
        return {
            "Ticker": ticker_symbol,
            "Price": round(latest_price, 2),
            "Stage 2 Trend": "✅ PASS" if cond_ma_alignment else "❌ FAIL",
            "Near 52W High": "✅ PASS" if cond_near_high else "❌ FAIL",
            "Vol Surge": f"✅ ({round(volume_ratio, 1)}x)" if cond_volume_strength else "❌ FAIL",
            "Outperformance": "✅ PASS" if cond_relative_strength else "❌ FAIL",
            "Action Status": status
        }
    except Exception as e:
        return {"Ticker": ticker_symbol, "Action Status": f"Error: {str(e)}"}

# Trigger calculation on button click
if st.button("Run Market Scan"):
    with st.spinner("Analyzing market data..."):
        results = [analyze_swing_setup(ticker) for ticker in watch_list]
        results_df = pd.DataFrame(results)
        
        # Display as a clean interactive table on the webpage
        st.dataframe(results_df, use_container_width=True)
      
