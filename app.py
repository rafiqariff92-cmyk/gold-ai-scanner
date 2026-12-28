import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np

st.set_page_config(
    page_title="GOLD AI SCANNER",
    page_icon="🟡",
    layout="wide"
)

st.title("🟡 GOLD AI SCANNER")
st.caption("XAUUSD Trading Analysis Dashboard")

st.warning(
    "MODE UJIAN: Data sekarang daripada Gold Futures GC=F, "
    "belum disambungkan kepada RoboForex."
)

if st.button("🔍 SCAN GOLD NOW", use_container_width=True):

    with st.spinner("Menganalisis pasaran GOLD..."):

        gold = yf.download(
            "GC=F",
            period="5d",
            interval="5m",
            progress=False
        )

        if gold.empty:
            st.error("Data tidak tersedia. Cuba lagi.")
            st.stop()

        def get_col(df, name):
            if isinstance(df.columns, pd.MultiIndex):
                return df.xs(
                    name, axis=1, level=0
                ).iloc[:, 0]
            return df[name]

        data = gold.iloc[:-1].copy()

        if len(data) < 200:
            st.error("Data candle tidak mencukupi.")
            st.stop()

        o = get_col(data, "Open")
        h = get_col(data, "High")
        l = get_col(data, "Low")
        c = get_col(data, "Close")

        ema20 = c.ewm(span=20, adjust=False).mean()
        ema50 = c.ewm(span=50, adjust=False).mean()
        ema200 = c.ewm(span=200, adjust=False).mean()

        delta = c.diff()
        gain = delta.clip(lower=0)
        loss = -delta.clip(upper=0)

        ag = gain.ewm(alpha=1/14, adjust=False).mean()
        al = loss.ewm(alpha=1/14, adjust=False).mean()

        rsi = 100 - (100 / (1 + ag / al.replace(0, np.nan)))

        middle = c.rolling(20).mean()
        std = c.rolling(20).std()

        upper = middle + 2 * std
        lower = middle - 2 * std

        prev_close = c.shift(1)

        tr = pd.concat([
            h - l,
            (h - prev_close).abs(),
            (l - prev_close).abs()
        ], axis=1).max(axis=1)

        atr = tr.ewm(alpha=1/14, adjust=False).mean()

        price = float(c.iloc[-1])
        opening = float(o.iloc[-1])

        e20 = float(ema20.iloc[-1])
        e50 = float(ema50.iloc[-1])
        e200 = float(ema200.iloc[-1])

        r = float(rsi.iloc[-1])
        a = float(atr.iloc[-1])
        mid = float(middle.iloc[-1])

        previous_high = float(h.iloc[-2])
        previous_low = float(l.iloc[-2])

        bullish = price > opening and price > previous_high
        bearish = price < opening and price < previous_low

        if price > e200 and e20 > e50 and price > mid and 50 < r < 70 and bullish:
            signal = "BUY"
        elif price < e200 and e20 < e50 and price < mid and 30 < r < 50 and bearish:
            signal = "SELL"
        else:
            signal = "WAIT"

        entry = price

        if signal == "BUY":
            sl = entry - 1.5 * a
            tp = entry + 3 * a
        elif signal == "SELL":
            sl = entry + 1.5 * a
            tp = entry - 3 * a
        else:
            sl = None
            tp = None

    st.divider()

    if signal == "BUY":
        st.success("🟢 BUY")
    elif signal == "SELL":
        st.error("🔴 SELL")
    else:
        st.warning("🟡 WAIT")

    col1, col2, col3 = st.columns(3)

    col1.metric("GOLD PRICE", round(price, 2))
    col2.metric("RSI 14", round(r, 2))
    col3.metric("ATR 14", round(a, 2))

    st.subheader("Technical Indicators")

    st.write({
        "EMA 20": round(e20, 2),
        "EMA 50": round(e50, 2),
        "EMA 200": round(e200, 2),
        "Bollinger Middle": round(mid, 2)
    })

    st.subheader("Trade Plan")

    if signal != "WAIT":
        st.metric("ENTRY", round(entry, 2))
        st.metric("STOP LOSS", round(sl, 2))
        st.metric("TAKE PROFIT", round(tp, 2))
        st.write("Risk Reward: 1:2")
    else:
        st.info("Belum ada setup yang memenuhi syarat.")

    st.caption("Data terakhir: " + str(data.index[-1]))

st.divider()
st.caption("GOLD AI SCANNER V1 | Manual Trading Only")
