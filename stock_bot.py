import os
import json
import time
import requests
import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime
import pytz

# ==============================================================================
# JS STOCKPULSE 360 AI-BRAIN EDITION (A-TO-Z CHART READER ENGINE)
# Bot: stock-chat-bot | BOS + SMC + Golden Zone + RS Alpha + 24x7 Scanner
# ==============================================================================

TELEGRAM_BOT_TOKEN = "9024082931:AAEvWcndG__Q44fcbPg__qyZu_M4gh8yy9E"
TELEGRAM_CHAT_ID = "8614440597"

IST = pytz.timezone("Asia/Kolkata")
HISTORY_FILE = "sent_stock_signals.json"

# Top 100 High-Liquidity Institutional NSE Stocks
NSE_STOCKS = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS",
    "SBIN.NS", "BHARTIARTL.NS", "AXISBANK.NS", "KOTAKBANK.NS", "LT.NS",
    "TATAMOTORS.NS", "TATASTEEL.NS", "HINDALCO.NS", "JSWSTEEL.NS", "BAJFINANCE.NS",
    "BAJAJFINSV.NS", "MARUTI.NS", "M&M.NS", "SUNPHARMA.NS", "CIPLA.NS",
    "DRREDDY.NS", "NTPC.NS", "POWERGRID.NS", "ONGC.NS", "COALINDIA.NS",
    "ADANIENT.NS", "ADANIPORTS.NS", "BEL.NS", "HAL.NS", "BHEL.NS",
    "IRCTC.NS", "TRENT.NS", "ZOMATO.NS", "DLF.NS", "INDHOTEL.NS",
    "BANKBARODA.NS", "PNB.NS", "CANBK.NS", "UNIONBANK.NS", "FEDERALBNK.NS",
    "IDFCFIRSTB.NS", "AUBANK.NS", "CHOLAFIN.NS", "MUTHOOTFIN.NS", "RECLTD.NS",
    "PFC.NS", "IRFC.NS", "RVNL.NS", "MAZDOCK.NS", "COCHINSHIP.NS",
    "TATAPOWER.NS", "NHPC.NS", "SJVN.NS", "CESC.NS", "GAIL.NS",
    "IOC.NS", "BPCL.NS", "HINDPETRO.NS", "VEDL.NS", "NMDC.NS",
    "SAIL.NS", "NATIONALUM.NS", "JINDALSTEL.NS", "ASHOKLEY.NS", "TVSMOTOR.NS",
    "HEROMOTOCO.NS", "EICHERMOT.NS", "BAJAJ-AUTO.NS", "APOLLOHOSP.NS", "MAXHEALTH.NS",
    "LUPIN.NS", "AUROPHARMA.NS", "BIOCON.NS", "DIVISLAB.NS", "ZYDUSLIFE.NS",
    "WIPRO.NS", "TECHM.NS", "HCLTECH.NS", "LTIM.NS", "PERSISTENT.NS",
    "COFORGE.NS", "KPITTECH.NS", "TATATECH.NS", "POLYCAB.NS", "HAVELLS.NS",
    "VOLTAS.NS", "BLUESTARCO.NS", "CROMPTON.NS", "DIXON.NS", "AMBER.NS",
    "TITAN.NS", "ASIANPAINT.NS", "PIDILITIND.NS", "ITC.NS", "HINDUNILVR.NS",
    "NESTLEIND.NS", "BRITANNIA.NS", "VBL.NS", "TATACONSUM.NS", "GODREJCP.NS"
]

# ==============================================================================
# 1. MEMORY & TELEGRAM ENGINE
# ==============================================================================

def load_history():
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_history(history):
    now_ts = time.time()
    # 16-hour cooldown per stock to avoid duplicate spam
    cleaned = {k: v for k, v in history.items() if now_ts - v < 57600}
    with open(HISTORY_FILE, "w") as f:
        json.dump(cleaned, f, indent=2)

def get_market_status(now_ist):
    weekday = now_ist.weekday()
    mins = now_ist.hour * 60 + now_ist.minute
    if weekday < 5 and (9 * 60 + 15) <= mins <= (15 * 60 + 30):
        return "🟢 LIVE MARKET (Instant Entry)"
    return "🌙 24x7 AFTER-MARKET SCAN (Next Session Setup)"

def send_telegram(message):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        return
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": TELEGRAM_CHAT_ID,
        "text": message,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    try:
        resp = requests.post(url, json=payload, timeout=15)
        print("Telegram Status:", resp.status_code)
    except Exception as e:
        print(f"Telegram Error: {e}")

# ==============================================================================
# 2. EXACT TRADINGVIEW WILDER INDICATORS & INSTITUTIONAL METRICS
# ==============================================================================

def compute_pro_indicators(df):
    df = df.copy()
    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    open_p = df["Open"]
    vol = df["Volume"]

    # Institutional EMAs
    df["EMA9"] = close.ewm(span=9, adjust=False).mean()
    df["EMA21"] = close.ewm(span=21, adjust=False).mean()
    df["EMA50"] = close.ewm(span=50, adjust=False).mean()
    df["EMA200"] = close.ewm(span=200, adjust=False).mean()

    # Exact TradingView Wilder's RSI (14)
    delta = close.diff()
    gain = delta.where(delta > 0, 0.0)
    loss = -delta.where(delta < 0, 0.0)
    avg_gain = gain.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    avg_loss = loss.ewm(alpha=1/14, min_periods=14, adjust=False).mean()
    rs = avg_gain / (avg_loss + 1e-9)
    df["RSI"] = 100 - (100 / (1 + rs))

    # Exact Wilder's ATR (14)
    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df["ATR"] = tr.ewm(alpha=1/14, min_periods=14, adjust=False).mean()

    # Exact Wilder's ADX (14)
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = pd.Series(np.where((up_move > down_move) & (up_move > 0), up_move, 0.0), index=df.index)
    minus_dm = pd.Series(np.where((down_move > up_move) & (down_move > 0), down_move, 0.0), index=df.index)
    atr_w = df["ATR"] + 1e-9
    plus_di = 100 * (plus_dm.ewm(alpha=1/14, min_periods=14, adjust=False).mean() / atr_w)
    minus_di = 100 * (minus_dm.ewm(alpha=1/14, min_periods=14, adjust=False).mean() / atr_w)
    dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-9))
    df["ADX"] = dx.ewm(alpha=1/14, min_periods=14, adjust=False).mean()

    # Volume Spike & Institutional Accumulation
    df["VOL_SMA20"] = vol.rolling(20).mean()
    df["VOL_RATIO"] = vol / (df["VOL_SMA20"] + 1e-9)

    # Candle Anatomy
    df["BODY"] = (close - open_p).abs()
    df["RANGE"] = (high - low) + 1e-9
    df["BODY_PCT"] = df["BODY"] / df["RANGE"]
    df["UPPER_WICK"] = high - np.maximum(open_p, close)
    df["LOWER_WICK"] = np.minimum(open_p, close) - low

    # Swing High/Low Structure (15-bar)
    df["SWING_HIGH_15"] = high.shift(1).rolling(15).max()
    df["SWING_LOW_15"] = low.shift(1).rolling(15).min()

    return df

def get_nifty_context():
    """Returns Nifty trend regime and 5-day return for Relative Strength comparison."""
    try:
        nifty = yf.download("^NSEI", period="1mo", interval="1h", progress=False)
        if nifty.empty or len(nifty) < 35:
            return "NEUTRAL", 0.0
        if isinstance(nifty.columns, pd.MultiIndex):
            nifty.columns = nifty.columns.get_level_values(0)
        nifty = compute_pro_indicators(nifty)
        last = nifty.iloc[-1]
        nifty_5d_ret = ((last["Close"] - nifty["Close"].iloc[-35]) / nifty["Close"].iloc[-35]) * 100

        if last["Close"] > last["EMA21"] and last["EMA9"] > last["EMA21"]:
            return "BULLISH", float(nifty_5d_ret)
        elif last["Close"] < last["EMA21"] and last["EMA9"] < last["EMA21"]:
            return "BEARISH", float(nifty_5d_ret)
        return "SIDEWAYS", float(nifty_5d_ret)
    except Exception:
        return "NEUTRAL", 0.0

# ==============================================================================
# 3. AI CHART-READER BRAIN (BOS + SMC + GOLDEN ZONE + RS ALPHA)
# ==============================================================================

def analyze_stock_chart(symbol, df_1h, df_1d, nifty_regime, nifty_ret):
    if len(df_1h) < 60 or len(df_1d) < 60:
        return None

    c0 = df_1h.iloc[-1]
    c1 = df_1h.iloc[-2]
    c2 = df_1h.iloc[-3]
    d0 = df_1d.iloc[-1]
    d1 = df_1d.iloc[-2]

    price = float(c0["Close"])
    if price < 80 or price > 8500:
        return None

    atr = float(c0["ATR"])
    adx = float(c0["ADX"])
    rsi = float(c0["RSI"])
    vol_ratio = float(c0["VOL_RATIO"])

    # ------------------------------------------------------------------
    # FILTER 1: SIDEWAYS & DEAD VOLUME REJECTION
    # ------------------------------------------------------------------
    if adx < 19.0 or vol_ratio < 1.10:
        return None

    # ------------------------------------------------------------------
    # FILTER 2: ANTI-FOMO / EXHAUSTION GUARD (No Chasing Spikes)
    # ------------------------------------------------------------------
    recent_5_high = float(df_1h["High"].iloc[-5:].max())
    recent_5_low = float(df_1h["Low"].iloc[-5:].min())
    impulse_pct = ((recent_5_high - recent_5_low) / (recent_5_low + 1e-9)) * 100
    if impulse_pct > 4.2:
        return None

    # Calculate Stock 5-Day Relative Strength vs Nifty
    stock_5d_ret = ((price - float(df_1h["Close"].iloc[-35])) / float(df_1h["Close"].iloc[-35])) * 100
    rs_alpha = round(stock_5d_ret - nifty_ret, 2)

    # Fibonacci Golden Zone Check (Last 25 bars 1H range)
    fib_high = float(df_1h["High"].iloc[-25:].max())
    fib_low = float(df_1h["Low"].iloc[-25:].min())
    fib_range = (fib_high - fib_low) + 1e-9
    fib_pos = (fib_high - price) / fib_range  # 0.0 = at top, 0.38-0.62 = golden pullback zone

    # ==================================================================
    # A. BULLISH INSTITUTIONAL SWING SETUP (1-4 DAYS HOLD)
    # ==================================================================
    daily_trend_bull = (d0["Close"] > d0["EMA21"]) and (d0["EMA21"] > d0["EMA50"]) and (d0["Close"] >= d1["Close"] * 0.995)
    hourly_trend_bull = (price > c0["EMA9"]) and (c0["EMA9"] > c0["EMA21"]) and (price > c0["EMA50"])
    strong_green = (c0["Close"] > c0["Open"]) and (c0["BODY_PCT"] >= 0.45) and (c0["UPPER_WICK"] < c0["BODY"] * 0.6)
    rsi_bull_sweetspot = 50 <= rsi <= 68

    if daily_trend_bull and hourly_trend_bull and strong_green and rsi_bull_sweetspot and nifty_regime != "BEARISH":
        confluences = []
        points = 75.0  # Base institutional score

        # 1. Market Structure Break of Structure (BOS)
        if price > float(c0["SWING_HIGH_15"]):
            confluences.append("1H BOS Breakout")
            points += 6.0

        # 2. Bullish Order Block (Engulfing Institutional Candle)
        if (c1["Close"] < c1["Open"]) and (c0["Close"] > c1["Open"]) and (c0["Open"] <= c1["Close"] * 1.002):
            confluences.append("Bullish Order Block")
            points += 5.5

        # 3. Fair Value Gap (FVG Imbalance)
        if c0["Low"] > c2["High"]:
            confluences.append("Bullish FVG")
            points += 4.5

        # 4. Stop-Hunt Liquidity Sweep + Reversal
        if (c0["Low"] < c1["Low"]) and (c0["Close"] > c1["Close"]) and (c0["LOWER_WICK"] > c0["BODY"] * 0.7):
            confluences.append("Liquidity Sweep")
            points += 5.5

        # 5. EMA 9/21 Pullback Bounce or Fibonacci Golden Zone
        if (c1["Low"] <= c1["EMA21"] * 1.004) and (price > c0["EMA9"]):
            confluences.append("EMA 9/21 Pullback Bounce")
            points += 4.5
        elif 0.25 <= fib_pos <= 0.62:
            confluences.append("Fib Golden Zone Bounce")
            points += 4.0

        # Require at least 1 clear SMC/Price-Action trigger
        if len(confluences) >= 1:
            if vol_ratio >= 1.5:
                points += 3.5
            if rs_alpha > 1.0:
                confluences.append(f"RS Outperformer (+{rs_alpha}%)")
                points += 3.0
            if nifty_regime == "BULLISH":
                points += 2.0

            accuracy = min(9.9, round(points / 10.0, 1))

            # Smart Structure + ATR Targets (1-4 Days Confirm)
            t1 = round(price + max(1.6 * atr, price * 0.020), 2)   # +2.0% to +2.3% (1-2 Days)
            t2 = round(price + max(2.8 * atr, price * 0.036), 2)   # +3.6% to +4.0% (2-3 Days)
            t3 = round(price + max(4.2 * atr, price * 0.054), 2)   # +5.4%+ (3-4 Days)
            swing_sl = min(float(c0["Low"]), float(c1["Low"])) - (0.3 * atr)
            atr_sl = price - (1.4 * atr)
            sl = round(max(swing_sl, atr_sl, price * 0.980), 2)

            return {
                "score_raw": points,
                "accuracy": accuracy,
                "action": "BUY / LONG (DELIVERY SWING)",
                "entry": round(price, 2),
                "t1": t1,
                "t2": t2,
                "t3": t3,
                "sl": sl,
                "setup": " + ".join(confluences),
                "adx": round(adx, 1),
                "vol": round(vol_ratio, 2),
                "rsi": round(rsi, 1),
                "rs": rs_alpha,
                "nifty": nifty_regime
            }

    # ==================================================================
    # B. BEARISH INSTITUTIONAL SWING SETUP (F&O SHORT)
    # ==================================================================
    daily_trend_bear = (d0["Close"] < d0["EMA21"]) and (d0["EMA21"] < d0["EMA50"]) and (d0["Close"] <= d1["Close"] * 1.005)
    hourly_trend_bear = (price < c0["EMA9"]) and (c0["EMA9"] < c0["EMA21"]) and (price < c0["EMA50"])
    strong_red = (c0["Close"] < c0["Open"]) and (c0["BODY_PCT"] >= 0.45) and (c0["LOWER_WICK"] < c0["BODY"] * 0.6)
    rsi_bear_sweetspot = 32 <= rsi <= 50

    if daily_trend_bear and hourly_trend_bear and strong_red and rsi_bear_sweetspot and nifty_regime != "BULLISH":
        confluences = []
        points = 75.0

        if price < float(c0["SWING_LOW_15"]):
            confluences.append("1H Bearish BOS Breakdown")
            points += 6.0
        if (c1["Close"] > c1["Open"]) and (c0["Close"] < c1["Open"]) and (c0["Open"] >= c1["Close"] * 0.998):
            confluences.append("Bearish Order Block")
            points += 5.5
        if c0["High"] < c2["Low"]:
            confluences.append("Bearish FVG")
            points += 4.5
        if (c0["High"] > c1["High"]) and (c0["Close"] < c1["Close"]) and (c0["UPPER_WICK"] > c0["BODY"] * 0.7):
            confluences.append("Buy-Side Liquidity Sweep")
            points += 5.5
        if (c1["High"] >= c1["EMA21"] * 0.996) and (price < c0["EMA9"]):
            confluences.append("EMA 9/21 Rejection")
            points += 4.5

        if len(confluences) >= 1:
            if vol_ratio >= 1.5:
                points += 3.5
            if rs_alpha < -1.0:
                confluences.append(f"Weak RS ({rs_alpha}%)")
                points += 3.0
            if nifty_regime == "BEARISH":
                points += 2.0

            accuracy = min(9.9, round(points / 10.0, 1))

            t1 = round(price - max(1.6 * atr, price * 0.020), 2)
            t2 = round(price - max(2.8 * atr, price * 0.036), 2)
            t3 = round(price - max(4.2 * atr, price * 0.054), 2)
            swing_sl = max(float(c0["High"]), float(c1["High"])) + (0.3 * atr)
            atr_sl = price + (1.4 * atr)
            sl = round(min(swing_sl, atr_sl, price * 1.020), 2)

            return {
                "score_raw": points,
                "accuracy": accuracy,
                "action": "SELL / SHORT (F&O SWING)",
                "entry": round(price, 2),
                "t1": t1,
                "t2": t2,
                "t3": t3,
                "sl": sl,
                "setup": " + ".join(confluences),
                "adx": round(adx, 1),
                "vol": round(vol_ratio, 2),
                "rsi": round(rsi, 1),
                "rs": rs_alpha,
                "nifty": nifty_regime
            }

    return None

# ==============================================================================
# 4. GLOBAL RANKING SCANNER ENGINE (SCANS ALL 100 & PICKS TOP 3)
# ==============================================================================

def run_scanner():
    now_ist = datetime.now(IST)
    time_str = now_ist.strftime("%I:%M %p IST")
    market_status = get_market_status(now_ist)
    print(f"[{time_str}] Running AI Chart-Reader Scan across 100 NSE Stocks...")

    history = load_history()
    nifty_regime, nifty_ret = get_nifty_context()
    candidates = []

    for symbol in NSE_STOCKS:
        clean_name = symbol.replace(".NS", "")
        if clean_name in history:
            continue

        try:
            df_1h = yf.download(symbol, period="1mo", interval="1h", progress=False)
            df_1d = yf.download(symbol, period="6mo", interval="1d", progress=False)

            if df_1h.empty or df_1d.empty:
                continue

            if isinstance(df_1h.columns, pd.MultiIndex):
                df_1h.columns = df_1h.columns.get_level_values(0)
            if isinstance(df_1d.columns, pd.MultiIndex):
                df_1d.columns = df_1d.columns.get_level_values(0)

            df_1h = compute_pro_indicators(df_1h)
            df_1d = compute_pro_indicators(df_1d)

            result = analyze_stock_chart(clean_name, df_1h, df_1d, nifty_regime, nifty_ret)
            if result:
                result["symbol"] = clean_name
                candidates.append(result)

        except Exception as e:
            print(f"Skip {clean_name}: {e}")
            continue

    # Sort all valid candidates by Highest Institutional Score first!
    candidates.sort(key=lambda x: x["score_raw"], reverse=True)
    top_picks = candidates[:3]

    for sig in top_picks:
        clean_name = sig["symbol"]
        history[clean_name] = time.time()

        qty_5k = max(1, int(5000 // sig["entry"]))
        qty_10k = max(1, int(10000 // sig["entry"]))
        t1_pct = round(abs((sig["t1"] - sig["entry"]) / sig["entry"]) * 100, 1)
        t2_pct = round(abs((sig["t2"] - sig["entry"]) / sig["entry"]) * 100, 1)
        t3_pct = round(abs((sig["t3"] - sig["entry"]) / sig["entry"]) * 100, 1)

        msg = (
            f"🏆 <b>AI CHART-READER SMC SWING (1–4 DAYS)</b>\n"
            f"{market_status}\n\n"
            f"🏢 <b>Stock:</b> #{clean_name} (NSE)\n"
            f"📈 <b>Action:</b> {sig['action']}\n"
            f"⭐ <b>AI Score:</b> {sig['accuracy']}/10 | <b>Nifty:</b> {sig['nifty']}\n"
            f"🎯 <b>Entry Zone:</b> ₹{sig['entry']}\n\n"
            f"⚡ <b>FAST TARGET 1 (1–2 Days):</b> ₹{sig['t1']} (+{t1_pct}%)\n"
            f"✅ <b>Target 2 (2–3 Days):</b> ₹{sig['t2']} (+{t2_pct}%)\n"
            f"✅ <b>Target 3 (3–4 Days):</b> ₹{sig['t3']} (+{t3_pct}%)\n"
            f"🛡️ <b>Structure Stop-Loss:</b> ₹{sig['sl']}\n\n"
            f"🧠 <b>AI Chart Logic:</b> {sig['setup']}\n"
            f"📊 <b>Metrics:</b> 1D+1H Align | ADX {sig['adx']} | Vol {sig['vol']}x | RSI {sig['rsi']} | RS {sig['rs']}%\n"
            f"💰 <b>Capital Plan:</b> ₹5,000 → {qty_5k} Qty | ₹10,000 → {qty_10k} Qty\n"
            f"⏰ <b>Scan Time:</b> {time_str}\n"
            f"💡 <i>Target 1 hit hote hi profit book ya SL entry par trail karein!</i>"
        )
        send_telegram(msg)
        print(f"Sent Top Pick: {clean_name} (Accuracy: {sig['accuracy']}/10)")

    save_history(history)
    print(f"Scan Complete. Total Candidates: {len(candidates)} | Top Sent: {len(top_picks)}")

if __name__ == "__main__":
    run_scanner()
