import yfinance as yf
import pandas as pd
import warnings
import smtplib

from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split

from email.mime.text import MIMEText
from twilio.rest import Client

warnings.filterwarnings("ignore")

# =============================
# EMAIL CONFIG
# =============================
EMAIL_SENDER = "finalmlproject4@gmail.com"
EMAIL_PASSWORD = "mkxzybklonzdxset"
EMAIL_RECEIVER = "kethireddydharani12@gmail.com"

# =============================
# TWILIO CONFIG
# =============================
TWILIO_SID = "AC118bb5f784a3cdfc9db14a3623e26144"
TWILIO_AUTH = "8fe28274884226f5f02052961a66f070"
TWILIO_PHONE = "+19784876011"

TO_SMS = "+919550546719"
TO_WHATSAPP = "whatsapp:+918309469745"

client = Client(TWILIO_SID, TWILIO_AUTH)

# =============================
# ALERT FUNCTIONS
# =============================
def send_email(msg):
    try:
        message = MIMEText(msg)
        message['Subject'] = "📊 Trading Alert"
        message['From'] = EMAIL_SENDER
        message['To'] = EMAIL_RECEIVER

        with smtplib.SMTP_SSL('smtp.gmail.com', 465) as server:
            server.login(EMAIL_SENDER, EMAIL_PASSWORD)
            server.send_message(message)
    except Exception as e:
        print("Email Error:", e)


def send_sms(msg):
    try:
        client.messages.create(body=msg, from_=TWILIO_PHONE, to=TO_SMS)
    except Exception as e:
        print("SMS Error:", e)


def send_whatsapp(msg):
    try:
        client.messages.create(
            body=msg,
            from_='whatsapp:' '+14155238886',
            to=TO_WHATSAPP
        )
    except Exception as e:
        print("WhatsApp Error:", e)

# =============================
# DATA
# =============================
def get_data(symbol, interval):

    if interval == "1m":
        period = "7d"
    elif interval in ["5m", "15m"]:
        period = "60d"
    elif interval == "1h":
        period = "365d"
    elif interval == "1d":
        period = "6y"
    elif interval == "1wk":
        period = "8y"
    else:
        period = "60d"

    df = yf.download(symbol, interval=interval, period=period, progress=False)

    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(0)

    df.dropna(inplace=True)
    return df

# =============================
# INDICATORS
# =============================
def add_indicators(df):

    df['EMA9'] = df['Close'].ewm(span=9, adjust=False).mean()
    df['EMA21'] = df['Close'].ewm(span=21, adjust=False).mean()

    df['EMA12'] = df['Close'].ewm(span=12, adjust=False).mean()
    df['EMA26'] = df['Close'].ewm(span=26, adjust=False).mean()

    df['MACD'] = df['EMA12'] - df['EMA26']
    df['Signal'] = df['MACD'].ewm(span=9, adjust=False).mean()

    delta = df['Close'].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)

    avg_gain = gain.rolling(window=14).mean()
    avg_loss = loss.rolling(window=14).mean()

    rs = avg_gain / avg_loss
    df['RSI'] = 100 - (100 / (1 + rs))

    return df

# =============================
# TRAIN MODEL
# =============================
def train_model(df, strategy):

    df = df.dropna().copy()
    df['Target'] = (df['Close'].shift(-1) > df['Close']).astype(int)

    if strategy == 1:
        X = df[['EMA9', 'EMA21']]
    elif strategy == 2:
        X = df[['EMA9', 'EMA21', 'RSI']]
    elif strategy == 3:
        X = df[['EMA9', 'EMA21', 'MACD', 'Signal']]
    elif strategy == 4:
        X = df[['EMA9', 'EMA21', 'MACD', 'Signal', 'RSI']]

    y = df['Target']

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, shuffle=False
    )

    model = RandomForestClassifier(
        n_estimators=100,
        max_depth=6,
        random_state=42
    )

    model.fit(X_train, y_train)

    return model

# =============================
# RULE SIGNAL (UNCHANGED)
# =============================
def rule_signal(df, strategy):

    latest = df.iloc[-1]

    ema9 = latest['EMA9']
    ema21 = latest['EMA21']
    macd = latest['MACD']
    signal_val = latest['Signal']
    rsi = latest['RSI']

    if strategy == 1:
        return "BUY" if ema9 > ema21 else "SELL"

    elif strategy == 2:
        if ema9 > ema21 and rsi < 75:
            return "BUY"
        elif ema9 < ema21 and rsi > 25:
            return "SELL"

    elif strategy == 3:
        if ema9 > ema21 and macd > signal_val:
            return "BUY"
        elif ema9 < ema21 and macd < signal_val:
            return "SELL"

    elif strategy == 4:
        if ema9 > ema21 and macd > signal_val and rsi > 25:
            return "BUY"
        elif ema9 < ema21 and macd < signal_val and rsi < 75:
            return "SELL"

    return None

# =============================
# ML SIGNAL (UNCHANGED)
# =============================
def ml_signal(df, model, strategy):

    latest = df.iloc[-1]

    if strategy == 1:
        features = [[latest['EMA9'], latest['EMA21']]]
    elif strategy == 2:
        features = [[latest['EMA9'], latest['EMA21'], latest['RSI']]]
    elif strategy == 3:
        features = [[latest['EMA9'], latest['EMA21'], latest['MACD'], latest['Signal']]]
    elif strategy == 4:
        features = [[latest['EMA9'], latest['EMA21'], latest['MACD'], latest['Signal'], latest['RSI']]]

    pred = model.predict(features)[0]

    return "BUY" if pred == 1 else "SELL"

# =============================
# STOP LOSS FUNCTION (UNCHANGED)
# =============================
def calculate_sl_tp(df, signal, risk_pct=0.02):

    price = df.iloc[-1]['Close']

    if signal == "BUY":
        stop_loss = price * (1 - risk_pct)
    elif signal == "SELL":
        stop_loss = price * (1 + risk_pct)
    else:
        return None, None

    return round(stop_loss, 2), None

# =============================
# FINAL SIGNAL (UPDATED ALERT ONLY)
# =============================
def final_signal(df, strategy, model, symbol):

    rule = rule_signal(df, strategy)
    ml = ml_signal(df, model, strategy)

    if rule == ml and rule is not None:
        signal = rule
        reason = "Rule + ML Confirmed"

        price = df.iloc[-1]['Close']
        sl, _ = calculate_sl_tp(df, signal)

        risk = abs(price - sl)

        # Multiple targets
        if signal == "BUY":
            tp_2 = price + (risk * 2)
            tp_3 = price + (risk * 3)
        else:
            tp_2 = price - (risk * 2)
            tp_3 = price - (risk * 3)

        # Round
        sl = round(sl, 2)
        tp_2 = round(tp_2, 2)
        tp_3 = round(tp_3, 2)
        risk = round(risk, 2)

        msg = f"""
{symbol} 🚀 CONFIRMED {signal}

Price: {price:.2f}
Stop Loss: {sl}
Take Profit (1:2): {tp_2}
Take Profit (1:3): {tp_3}

Risk: {risk}
Reward (1:2): {round(risk*2,2)}
Reward (1:3): {round(risk*3,2)}

Reason: {reason}
"""

        send_email(msg)
        send_sms(msg)
        send_whatsapp(msg)

        return signal, reason

    elif rule:
        return rule, "Low Confidence (Rule Only)"

    elif ml:
        return ml, "Low Confidence (ML Only)"

    return None, "No Signal"
