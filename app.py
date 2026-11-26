import os
import streamlit as st
import pandas as pd
import numpy as np

from backtesting import Backtest
from btc_investment_strategy import BTCInvestmentStrategy
from download_btc_data import download_btc_data

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Quant Lab | BTC Backtester",
    page_icon="📈",
    layout="wide"
)

st.title("📈 Quant Lab")
st.caption("Quantitative Strategy Research & Backtesting")

# --------------------------------------------------
# SIDEBAR
# --------------------------------------------------

st.sidebar.title("Backtest Configuration")

capital = st.sidebar.number_input(
    "Initial Capital ($)",
    min_value=100,
    value=5000,
    step=1000
)

commission = st.sidebar.number_input(
    "Commission (%)",
    min_value=0.0,
    value=0.1,
    step=0.01
) / 100

data_file = st.sidebar.text_input(
    "Historical Data File",
    value="BTCUSDT_4h.csv"
)

st.sidebar.divider()
st.sidebar.markdown("### Dataset")

if os.path.isfile(data_file):

    st.sidebar.success("Historical dataset available")

else:

    st.sidebar.warning("Historical dataset not found.")

    if st.sidebar.button(
        "Download BTC Historical Data",
        use_container_width=True
    ):

        try:
            with st.spinner("Downloading BTC/USDT historical data..."):
                download_btc_data(output_file=data_file)


            st.sidebar.success("Dataset downloaded successfully!")
            st.rerun()

        except Exception as e:
            st.sidebar.error(f"Download failed: {e}")

run_button = st.sidebar.button(
    "Run Backtest",
    type="primary",
    use_container_width=True
)

st.sidebar.divider()

st.sidebar.markdown("### Strategy")
st.sidebar.write("BTC Investment Strategy")
st.sidebar.write("Timeframe: 4 Hours")
st.sidebar.write("Fast MA: TEMA 25")
st.sidebar.write("Slow MA: LSMA 100")
st.sidebar.write("ATR: 8 × 3.5")

# --------------------------------------------------
# DATA LOADING
# --------------------------------------------------

@st.cache_data
def load_data(filename):

    df = pd.read_csv(
        filename,
        index_col="Date",
        parse_dates=True
    )

    df = df[["Open", "High", "Low", "Close", "Volume"]]
    df = df.sort_index()
    df = df.dropna()

    if df.empty:
        raise ValueError("Dataset contains no valid candles.")

    return df


# --------------------------------------------------
# BACKTEST EXECUTION
# --------------------------------------------------

if run_button:

    try:

        if not os.path.isfile(data_file):
            raise FileNotFoundError(
                "Dataset missing. Download historical data first."
            )

        with st.spinner("Running historical simulation..."):

            data = load_data(data_file)

            bt = Backtest(
                data,
                BTCInvestmentStrategy,
                cash=capital,
                commission=commission,
                exclusive_orders=True,
                finalize_trades=True
            )

            stats = bt.run()

        st.session_state["stats"] = stats
        st.session_state["data"] = data

        st.success("Backtest completed successfully.")

    except Exception as e:
        st.error(f"Backtest failed: {e}")


# --------------------------------------------------
# DISPLAY RESULTS
# --------------------------------------------------

if "stats" in st.session_state:

    stats = st.session_state["stats"]
    data = st.session_state["data"]

    st.subheader("Performance Overview")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Return",
        f"{stats['Return [%]']:.2f}%"
    )

    c2.metric(
        "CAGR",
        f"{stats['CAGR [%]']:.2f}%"
    )

    c3.metric(
        "Sharpe Ratio",
        f"{stats['Sharpe Ratio']:.2f}"
    )

    c4.metric(
        "Max Drawdown",
        f"{stats['Max. Drawdown [%]']:.2f}%"
    )

    c5, c6, c7, c8 = st.columns(4)

    c5.metric(
        "Win Rate",
        f"{stats['Win Rate [%]']:.2f}%"
    )

    c6.metric(
        "Profit Factor",
        f"{stats['Profit Factor']:.2f}"
    )

    c7.metric(
        "Total Trades",
        int(stats["# Trades"])
    )

    c8.metric(
        "Final Equity",
        f"${stats['Equity Final [$]']:,.2f}"
    )

    st.divider()

    # EQUITY CURVE

    st.subheader("Equity Curve")

    equity = stats["_equity_curve"]

    st.line_chart(
        equity["Equity"],
        height=300
    )

    # DRAWDOWN

    st.subheader("Drawdown Analysis")

    st.area_chart(
        equity["DrawdownPct"] * 100,
        height=220
    )

    st.divider()

    # TRADE HISTORY

    st.subheader("Trade History")

    trades = stats["_trades"]

    if not trades.empty:

        st.dataframe(
            trades,
            use_container_width=True,
            hide_index=True
        )

        winners = trades[trades["PnL"] > 0]
        losers = trades[trades["PnL"] < 0]

        a, b, c = st.columns(3)

        a.metric("Winning Trades", len(winners))
        b.metric("Losing Trades", len(losers))

        avg_pnl = trades["PnL"].mean()
        c.metric("Average P&L", f"${avg_pnl:,.2f}")

    else:
        st.info("No trades were generated.")

    st.divider()

    # FULL PERFORMANCE STATISTICS

    with st.expander("View All Backtest Statistics"):

        st.dataframe(
            stats.to_frame(name="Value"),
            use_container_width=True
        )

else:

    st.info(
        "Configure your backtest in the sidebar "
        "and click Run Backtest to view results."
    )

    st.subheader("Your Research Workspace")

    st.write(
        "Your strategy will run using the existing "
        "Python implementation and historical BTC data."
    )
