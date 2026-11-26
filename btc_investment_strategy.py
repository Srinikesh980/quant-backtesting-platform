
"""
BTC Investment Strategy
Original source: Wunderbit Trading
Original language: TradingView Pine Script v5
Python engine: backtesting.py

Original parameters:
- Initial capital: $5,000
- Commission: 0.1%
- Long entries only
- Fast trend length: 25
- Slow trend length: 100
- ATR period: 8
- ATR multiplier: 3.5
- Stop loss: 5%
- TP1: 15%, close 20%
- TP2: 30%, close 20%
"""

import numpy as np
import pandas as pd

from backtesting import Backtest, Strategy
import pandas as pd


# ============================================================
# 1. STRATEGY PARAMETERS
# ============================================================

INITIAL_CAPITAL = cash=1000000
COMMISSION = 0.001

TREND_TYPE_1 = "TEMA"
TREND_TYPE_2 = "LSMA"

FAST_LENGTH = 25
SLOW_LENGTH = 100

ATR_PERIOD = 8
ATR_MULTIPLIER = 3.5

STOP_LOSS = 0.05

TP1 = 0.15
TP1_QTY = 0.20

TP2 = 0.30
TP2_QTY = 0.20

TRAIL_LOOKBACK = 50


START_DATE = "2017-08-17"
END_DATE = "2026-11-26"



# ============================================================
# 2. MOVING AVERAGES
# ============================================================

def calculate_ma(values, length, ma_type):

    series = pd.Series(values)

    if ma_type == "SMA":
        result = series.rolling(length).mean()

    elif ma_type == "EMA":
        result = series.ewm(
            span=length,
            adjust=False
        ).mean()

    elif ma_type == "TEMA":

        ema1 = series.ewm(
            span=length,
            adjust=False
        ).mean()

        ema2 = ema1.ewm(
            span=length,
            adjust=False
        ).mean()

        ema3 = ema2.ewm(
            span=length,
            adjust=False
        ).mean()

        result = 3 * ema1 - 3 * ema2 + ema3

    elif ma_type == "LSMA":

        def linear_regression_last(x):

            n = len(x)
            positions = np.arange(n)

            slope, intercept = np.polyfit(
                positions,
                x,
                1
            )

            return intercept + slope * (n - 1)

        result = series.rolling(
            length
        ).apply(
            linear_regression_last,
            raw=True
        )

    else:
        raise ValueError("Unknown moving average type")

    return result.to_numpy()


# ============================================================
# 3. ATR CALCULATION
# ============================================================

def calculate_atr(high, low, close, period):

    high = pd.Series(high)
    low = pd.Series(low)
    close = pd.Series(close)

    previous_close = close.shift(1)

    true_range = pd.concat(
        [
            high - low,
            (high - previous_close).abs(),
            (low - previous_close).abs()
        ],
        axis=1
    ).max(axis=1)

    # Wilder-style recursive smoothing
    atr = true_range.ewm(
        alpha=1 / period,
        adjust=False
    ).mean()

    return atr.to_numpy()


# ============================================================
# 4. ATR TRAILING STOP
# ============================================================

def calculate_trailing_high(
    high,
    low,
    close,
    period,
    multiplier
):

    close = np.asarray(close)
    high = np.asarray(high)
    low = np.asarray(low)

    atr = calculate_atr(
        high,
        low,
        close,
        period
    )

    trailing_stop = np.zeros(len(close))

    for i in range(len(close)):

        previous_stop = (
            trailing_stop[i - 1]
            if i > 0
            else 0
        )

        stop_loss_distance = multiplier * atr[i]

        if close[i] > previous_stop:

            candidate = close[i] - stop_loss_distance

        else:

            candidate = close[i] + stop_loss_distance

        if (
            i > 0
            and close[i] < previous_stop
            and close[i - 1] < previous_stop
        ):

            trailing_stop[i] = min(
                previous_stop,
                close[i] + stop_loss_distance
            )

        else:

            trailing_stop[i] = candidate

    trailing_high = pd.Series(
        trailing_stop
    ).rolling(
        TRAIL_LOOKBACK,
        min_periods=1
    ).max()

    return trailing_high.to_numpy()


# ============================================================
# 5. TRADING STRATEGY
# ============================================================

class BTCInvestmentStrategy(Strategy):

    def init(self):

        # First trend line
        self.fast_line = self.I(
            calculate_ma,
            self.data.Close,
            FAST_LENGTH,
            TREND_TYPE_1,
            name="Fast Trend"
        )

        # Second trend line
        self.slow_line = self.I(
            calculate_ma,
            self.data.Close,
            SLOW_LENGTH,
            TREND_TYPE_2,
            name="Slow Trend"
        )

        # ATR trailing stop
        self.trailing_high = self.I(
            calculate_trailing_high,
            self.data.High,
            self.data.Low,
            self.data.Close,
            ATR_PERIOD,
            ATR_MULTIPLIER,
            name="ATR Trailing Stop"
        )

        self.tp1_taken = False
        self.tp2_taken = False

    def next(self):

        close = self.data.Close[-1]
        high = self.data.High[-1]

        # Backtest date filter
        current_date = self.data.index[-1]

        if (
            current_date < pd.Timestamp(START_DATE)
            or current_date > pd.Timestamp(END_DATE)
        ):
            return

        if len(self.data) < SLOW_LENGTH + 2:
            return

        fast_now = self.fast_line[-1]
        fast_previous = self.fast_line[-2]

        slow_now = self.slow_line[-1]
        slow_previous = self.slow_line[-2]

        trail_high = self.trailing_high[-1]

        # Detect bullish and bearish crossovers
        bullish_cross = (
            fast_previous <= slow_previous
            and fast_now > slow_now
        )

        bearish_cross = (
            fast_previous >= slow_previous
            and fast_now < slow_now
        )

        # ----------------------------------------------------
        # EXIT MANAGEMENT
        # ----------------------------------------------------

        if self.position:

            # One open trade is expected
            entry_price = self.trades[0].entry_price

            stop_price = entry_price * (1 - STOP_LOSS)

            exit_condition = (
                close < trail_high
                or bearish_cross
                or close < stop_price
            )

            if exit_condition:

                self.position.close()

                self.tp1_taken = False
                self.tp2_taken = False

                return

            # First profit target
            if (
                high >= entry_price * (1 + TP1)
                and not self.tp1_taken
            ):

                self.position.close(
                    portion=TP1_QTY
                )

                self.tp1_taken = True

            # Second target:
            # 25% of remaining position approximates
            # 20% of the original position after TP1.
            elif (
                high >= entry_price * (1 + TP2)
                and not self.tp2_taken
            ):

                self.position.close(
                    portion=0.25
                )

                self.tp2_taken = True

        # ----------------------------------------------------
        # ENTRY MANAGEMENT
        # ----------------------------------------------------

        else:

            self.tp1_taken = False
            self.tp2_taken = False

            entry_condition = (
                bullish_cross
                and trail_high < close
            )

            if entry_condition:

                # Approximately 99% of available liquidity
                self.buy(size=0.99)


# ============================================================
# 6. RUN BACKTEST
# ============================================================

if __name__ == "__main__":

    # Temporary smoke-test dataset from backtesting.py.
    # This is GOOGLE DAILY STOCK DATA, NOT BTC.

    data = pd.read_csv(
    "BTCUSDT_4h.csv",
    index_col="Date",
    parse_dates=True
    )

    data = data[["Open", "High", "Low", "Close", "Volume"]]

    bt = Backtest(
        data,
        BTCInvestmentStrategy,
        cash=INITIAL_CAPITAL,
        commission=COMMISSION,
        exclusive_orders=True,
        finalize_trades=True
    )

    stats = bt.run()

    print("\n================================")
    print("BTC INVESTMENT STRATEGY")
    print("BACKTEST RESULTS")
    print("================================\n")

    print(stats)

    print("\nTRADE HISTORY")
    print(stats["_trades"])

    print("\n================================")

    bt.plot()
