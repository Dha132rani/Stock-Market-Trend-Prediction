import streamlit as st
import base64
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from core_bot import get_data, add_indicators
from core_bot import rule_signal, train_model, ml_signal, final_signal
from core_bot import calculate_sl_tp

# =============================
# PAGE CONFIG
# =============================
st.set_page_config(page_title="Trading Signal System", layout="wide")

# =============================
# BACKGROUND + CSS
# =============================
def set_bg():
    with open("assets/bg.jpg", "rb") as f:
        encoded = base64.b64encode(f.read()).decode()

    st.markdown(f"""
    <style>

    /* BACKGROUND */
    [data-testid="stAppViewContainer"] {{
        background: url("data:image/jpg;base64,{encoded}") no-repeat center center fixed;
        background-size: cover;
    }}

    /* DARK OVERLAY */
    [data-testid="stAppViewContainer"]::before {{
        content: "";
        position: fixed;
        top: 0;
        left: 0;
        width: 100%;
        height: 100%;
        background: rgba(0,0,0,0.65);
        z-index: 0;
    }}

    .main, .block-container {{
        position: relative;
        z-index: 1;
    }}

    /* TITLE */
    .title {{
        text-align: center;
        font-size: 34px;
        color: white;
        font-weight: bold;
    }}

    /* GLASS */
    .glass {{
        background: rgba(0,0,0,0.65);
        padding: 20px;
        border-radius: 15px;
        backdrop-filter: blur(12px);
    }}

    /* GENERAL TEXT */
    h1, h2, h3, h4, h5, h6,
    p, label {{
        color: white !important;
    }}

    /* INPUT TEXT BOX */
    input {{
        background-color: white !important;
        color: black !important;
    }}

    /* ================= DROPDOWN FIX ================= */

    /* Closed dropdown text */
    .stSelectbox div[data-baseweb="select"] span {{
        color: black !important;
    }}

    /* Closed dropdown box */
    .stSelectbox div[data-baseweb="select"] > div {{
        background-color: white !important;
        color: black !important;
    }}

    /* Dropdown menu */
    div[data-baseweb="menu"] {{
        background-color: white !important;
    }}

    /* Dropdown options text */
    div[data-baseweb="menu"] span {{
        color: black !important;
    }}

    /* Dropdown options */
    div[data-baseweb="menu"] div {{
        background-color: white !important;
        color: black !important;
    }}

    /* Hover */
    div[data-baseweb="menu"] div:hover {{
        background-color: #e6e6e6 !important;
        color: black !important;
    }}

    /* BUTTON */
    .stButton>button {{
        background: linear-gradient(90deg,#00c6ff,#0072ff);
        color: white;
        border-radius: 10px;
        height: 50px;
        width: 200px;
    }}

    /* METRICS */
    [data-testid="metric-container"] {{
        background: rgba(0,0,0,0.6);
        border-radius: 12px;
        padding: 15px;
    }}

    [data-testid="metric-container"] label {{
        color: #00eaff !important;
    }}

    [data-testid="metric-container"] > div {{
        color: white !important;
        font-size: 22px;
        font-weight: bold;
    }}

    /* SUCCESS */
    .success {{
        background: linear-gradient(90deg,#00ff99,#00cc66);
        color: black;
        padding: 15px;
        border-radius: 10px;
        text-align: center;
        font-size: 22px;
        font-weight: bold;
    }}

    </style>
    """, unsafe_allow_html=True)

set_bg()

# =============================
# HEADER
# =============================
st.markdown('<div class="title">📊 Trading Signal System</div>', unsafe_allow_html=True)

# =============================
# SESSION STATE
# =============================
if "result" not in st.session_state:
    st.session_state.result = None
if "df" not in st.session_state:
    st.session_state.df = None
if "show_chart" not in st.session_state:
    st.session_state.show_chart = False

# =============================
# STRATEGY OPTIONS
# =============================
strategy_options = {
    "EMA Trend Strategy": 1,
    "EMA + RSI Momentum Strategy": 2,
    "EMA + MACD Confirmation Strategy": 3,
    "EMA + RSI + MACD Confluence Strategy": 4
}

# =============================
# INPUT PANEL
# =============================
st.markdown('<div class="glass">', unsafe_allow_html=True)

c1, c2, c3, c4 = st.columns(4)

with c1:
    exchange = st.selectbox("Exchange", ["NSE", "BSE"])

with c2:
    stock_name = st.text_input("Stock", "TCS").upper()

with c3:
    interval = st.selectbox("Timeframe", ["1m", "5m", "15m", "1h", "1d", "1wk"])

with c4:
    strategy_name = st.selectbox("Strategy", list(strategy_options.keys()))

# ALERTS
a1, a2, a3, a4 = st.columns(4)
enable_alert = a1.checkbox("Enable Alerts", True)
email_alert = a2.checkbox("Email", True)
sms_alert = a3.checkbox("SMS", True)
whatsapp_alert = a4.checkbox("WhatsApp", True)

# BUTTON
center = st.columns([3,1,3])
with center[1]:
    get_signal = st.button("Get Signal")

st.markdown('</div>', unsafe_allow_html=True)

# =============================
# LOGIC
# =============================
symbol = stock_name + (".NS" if exchange == "NSE" else ".BO")
strategy = strategy_options[strategy_name]

if get_signal:

    df = get_data(symbol, interval)
    df = add_indicators(df)

    model = train_model(df, strategy)

    rule = rule_signal(df, strategy)
    ml = ml_signal(df, model, strategy)
    signal, reason = final_signal(df, strategy, model, symbol)

    sl, _ = calculate_sl_tp(df, signal) if signal else (None, None)

    st.session_state.df = df
    st.session_state.result = {
        "latest": df.iloc[-1],
        "rule": rule,
        "ml": ml,
        "signal": signal,
        "reason": reason,
        "sl": sl
    }

# =============================
# RESULTS
# =============================
if st.session_state.result:

    res = st.session_state.result
    latest = res["latest"]

    st.markdown('<div class="glass">', unsafe_allow_html=True)
    st.subheader("📊 Market Data")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Price", f"{latest['Close']:.2f}")
    c2.metric("EMA9", f"{latest['EMA9']:.2f}")
    c3.metric("EMA21", f"{latest['EMA21']:.2f}")
    c4.metric("RSI", f"{latest['RSI']:.2f}")
    c5.metric("MACD", f"{latest['MACD']:.2f}")

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="glass">', unsafe_allow_html=True)
    st.subheader("🧠 Signal Analysis")

    a, b = st.columns(2)
    a.metric("Rule Signal", res["rule"])
    b.metric("ML Signal", res["ml"])

    st.markdown('</div>', unsafe_allow_html=True)

    st.markdown('<div class="glass">', unsafe_allow_html=True)
    st.subheader("📢 Final Decision")

    if res["signal"] and res["reason"] == "Rule + ML Confirmed":
        st.markdown(f'<div class="success">🚀 CONFIRMED SIGNAL: {res["signal"]}</div>', unsafe_allow_html=True)
    else:
        st.warning("Low Confidence or No Signal")

    st.markdown('</div>', unsafe_allow_html=True)

    if res["signal"]:

        st.markdown('<div class="glass">', unsafe_allow_html=True)
        st.subheader("💰 Trade Levels")

        price = latest['Close']
        sl = res["sl"]
        risk = abs(price - sl)

        if res["signal"] == "BUY":
            tp2 = price + risk*2
            tp3 = price + risk*3
        else:
            tp2 = price - risk*2
            tp3 = price - risk*3

        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Entry", f"{price:.2f}")
        c2.metric("SL", f"{sl}")
        c3.metric("TP (1:2)", f"{round(tp2,2)}")
        c4.metric("TP (1:3)", f"{round(tp3,2)}")

        st.markdown('</div>', unsafe_allow_html=True)

    if st.button("📊 Show Chart"):
        st.session_state.show_chart = True
if st.session_state.show_chart:

     chart_period = st.selectbox(
          "Select Chart Time Period",
          [
            "7 Days", "60 Days", "6 Months",
            "1 Year", "2 Years", "3 Years",
            "4 Years", "5 Years", "6 Years",
            "7 Years", "8 Years"
          ]
        )

     period_map = {
          "7 Days": 7,
          "60 Days": 60,
          "6 Months": 126,
          "1 Year": 252,
          "2 Years": 504,
          "3 Years": 756,
          "4 Years": 1008,
          "5 Years": 1260,
          "6 Years": 1512,
          "7 Years": 1764,
          "8 Years": 2000
        }


# =============================
# CHART
# =============================
if st.session_state.show_chart and st.session_state.df is not None:

    df = st.session_state.df.copy()
    df = df.tail(period_map[chart_period])

    # ✅ FIX: continuous chart
    df = df.reset_index(drop=True)

    st.subheader("📊 Advanced Chart")

    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.6, 0.2, 0.2]
    )

    # PRICE
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df['Open'],
        high=df['High'],
        low=df['Low'],
        close=df['Close'],
        name="Price"
    ), row=1, col=1)

    fig.add_trace(go.Scatter(x=df.index, y=df['EMA9'], name="EMA 9", line=dict(color="cyan")), row=1, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df['EMA21'], name="EMA 21", line=dict(color="orange")), row=1, col=1)

    # MACD
    hist = df['MACD'] - df['Signal']
    colors = ["green" if h >= 0 else "red" for h in hist]

    fig.add_trace(go.Bar(x=df.index, y=hist, name="Histogram", marker_color=colors), row=2, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df['MACD'], name="MACD Line", line=dict(color="green")), row=2, col=1)
    fig.add_trace(go.Scatter(x=df.index, y=df['Signal'], name="Signal Line", line=dict(color="red")), row=2, col=1)

    # RSI
    fig.add_trace(go.Scatter(x=df.index, y=df['RSI'], name="RSI", line=dict(color="yellow")), row=3, col=1)
    fig.add_hline(y=70, row=3, col=1)
    fig.add_hline(y=30, row=3, col=1)

    fig.update_layout(
        height=800,
        template="plotly_dark",
        xaxis_rangeslider_visible=False
    )

    st.plotly_chart(fig, use_container_width=True)