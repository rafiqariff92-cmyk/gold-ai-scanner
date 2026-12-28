import streamlit as st
import requests
import pandas as pd
import numpy as np

st.set_page_config(
    page_title="GOLD AI SCANNER",
    page_icon="🟡",
    layout="wide"
)

st.title("🟡 GOLD AI SCANNER V2")
st.caption("XAUUSD | M5 Entry | M15 Trend")

API = "https://biquote.io/api"

def get_candles(interval):
    url = f"{API}/XAUUSD/ohlc"

    response = requests.get(
        url,
        params={"interval": interval, "limit": 300},
        timeout=20
    )

    response.raise_for_status()
    result = response.json()

    df = pd.DataFrame(result["bars"])

    if df.empty:
        raise ValueError("Tiada data candle.")

    df["openTime"] = pd.to_datetime(
        df["openTime"], utc=True
    )

    df = df[~df["isOpen"]].copy()

    df = df.sort_values("openTime")
    df = df.set_index("openTime")

    for col in ["open", "high", "low", "close"]:
        df[col] = pd.to_numeric(df[col])

    return df


def indicators(df):

    c = df["close"]
    h = df["high"]
    l = df["low"]

    df["EMA20"] = c.ewm(
        span=20, adjust=False
    ).mean()

    df["EMA50"] = c.ewm(
        span=50, adjust=False
    ).mean()

    df["EMA200"] = c.ewm(
        span=200, adjust=False
    ).mean()

    delta = c.diff()

    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    ag = gain.ewm(
        alpha=1/14, adjust=False
    ).mean()

    al = loss.ewm(
        alpha=1/14, adjust=False
    ).mean()

    df["RSI"] = 100 - (
        100 / (1 + ag / al.replace(0, np.nan))
    )

    middle = c.rolling(20).mean()
    std = c.rolling(20).std()

    df["BB_UPPER"] = middle + 2 * std
    df["BB_MIDDLE"] = middle
    df["BB_LOWER"] = middle - 2 * std

    previous = c.shift(1)

    tr = pd.concat([
        h - l,
        (h - previous).abs(),
        (l - previous).abs()
    ], axis=1).max(axis=1)

    df["ATR"] = tr.ewm(
        alpha=1/14, adjust=False
    ).mean()

    return df


st.info(
    "Sumber data: biquote XAUUSD. "
    "Bukan data langsung RoboForex."
)

if st.button(
    "🔍 SCAN GOLD NOW",
    use_container_width=True
):

    try:

        with st.spinner("Mengambil data dan menganalisis GOLD..."):

            # Ambil M5 dan M15
            m5 = get_candles("5m")
            m15 = get_candles("15m")

            if len(m5) < 200:
                st.error("Data M5 tidak mencukupi.")
                st.stop()

            if len(m15) < 50:
                st.error("Data M15 tidak mencukupi.")
                st.stop()

            # Kira indikator
            m5 = indicators(m5)
            m15 = indicators(m15)

            x = m5.iloc[-1]
            prev = m5.iloc[-2]

            trend = m15.iloc[-1]

            price = float(x["close"])
            e20 = float(x["EMA20"])
            e50 = float(x["EMA50"])
            e200 = float(x["EMA200"])

            rsi = float(x["RSI"])
            atr = float(x["ATR"])

            bbmid = float(x["BB_MIDDLE"])

            # Trend M15
            if (
                trend["EMA20"] > trend["EMA50"]
                and trend["close"] > trend["EMA50"]
            ):
                trend_direction = "BULLISH"

            elif (
                trend["EMA20"] < trend["EMA50"]
                and trend["close"] < trend["EMA50"]
            ):
                trend_direction = "BEARISH"

            else:
                trend_direction = "NEUTRAL"

            # Candle confirmation M5
            bullish = (
                x["close"] > x["open"]
                and x["close"] > prev["high"]
            )

            bearish = (
                x["close"] < x["open"]
                and x["close"] < prev["low"]
            )

            # Signal
            if (
                trend_direction == "BULLISH"
                and price > e200
                and e20 > e50
                and price > bbmid
                and 50 < rsi < 70
                and bullish
            ):
                signal = "BUY"

            elif (
                trend_direction == "BEARISH"
                and price < e200
                and e20 < e50
                and price < bbmid
                and 30 < rsi < 50
                and bearish
            ):
                signal = "SELL"

            else:
                signal = "WAIT"

            # Risk management
            entry = price

            if signal == "BUY":

                sl = entry - (1.5 * atr)
                tp = entry + (3 * atr)

            elif signal == "SELL":

                sl = entry + (1.5 * atr)
                tp = entry - (3 * atr)

            else:

                sl = None
                tp = None

            candle_time = m5.index[-1]

        # Paparan
        st.divider()

        st.subheader("SIGNAL")

        if signal == "BUY":
            st.success("🟢 BUY")

        elif signal == "SELL":
            st.error("🔴 SELL")

        else:
            st.warning("🟡 WAIT")

        col1, col2, col3 = st.columns(3)

        col1.metric("XAUUSD PRICE", round(price, 2))
        col2.metric("RSI 14", round(rsi, 2))
        col3.metric("ATR 14", round(atr, 2))

        st.divider()

        st.subheader("MARKET ANALYSIS")

        st.write("M15 TREND:", trend_direction)

        st.write({
            "M5 EMA20": round(e20, 2),
            "M5 EMA50": round(e50, 2),
            "M5 EMA200": round(e200, 2),
            "Bollinger Middle": round(bbmid, 2)
        })

        st.divider()

        st.subheader("TRADE PLAN")

        if signal != "WAIT":

            a, b, c = st.columns(3)

            a.metric("ENTRY", round(entry, 2))
            b.metric("STOP LOSS", round(sl, 2))
            c.metric("TAKE PROFIT", round(tp, 2))

            st.write("Risk Reward: 1:2")

        else:

            st.info(
                "Belum ada setup lengkap. "
                "Tunggu peluang seterusnya."
            )

        st.caption(
            f"Candle M5 terakhir: {candle_time}"
        )

        st.caption(
            "Data source: biquote XAUUSD"
        )

    except Exception as e:

        st.error(f"Scanner error: {e}")

st.divider()

st.caption(
    "GOLD AI SCANNER V2 | Manual Trading Only"
)
