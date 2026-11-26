# Quant Backtesting Platform

**Version:** 0.1.0  
**Status:** Early development / prototype

An open-source Python quantitative backtesting project featuring historical market data analysis, strategy simulation, performance analytics, and an interactive Streamlit dashboard.

The initial implementation uses BTC/USDT 4-hour historical data and a trend-following investment strategy.

## Overview

The goal of this project is to build a modular platform for researching, implementing, and evaluating quantitative trading strategies.

The current version provides a working backtesting interface where users can load historical OHLCV data, configure backtesting parameters, execute a strategy, and inspect its historical performance.

## Features

- Historical OHLCV market data analysis.
- Python-based strategy implementation.
- Backtesting using the `backtesting.py` library.
- Interactive Streamlit dashboard.
- Configurable initial capital.
- Configurable trading commission.
- Portfolio equity curve.
- Drawdown visualization.
- Performance statistics.
- Individual trade history.

## Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| Pandas | Historical data processing |
| NumPy | Numerical calculations |
| Backtesting.py | Backtesting engine |
| Streamlit | Interactive dashboard |
| Matplotlib | Charting and visualization |

## Project Structure

```text
quant-backtesting-platform/
│
├── app.py
├── btc_investment_strategy.py
├── BTCUSDT_4h.csv
│
├── requirements.txt
├── README.md
├── NOTICE.md
├── VERSION
├── .gitignore
│
└── tests/
    └── README.md