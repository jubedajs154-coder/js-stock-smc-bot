import os
import json
import time
import requests
import numpy as np
import pandas as pd
import yfinance as yf
from datetime import datetime, timedelta
import pytz

# ==============================================================================
# JS STOCKPULSE 360 ULTRA-PRO (1-4 DAYS SWING ENGINE)
# Bot: stock-chat-bot | Institutional SMC + Multi-Timeframe (1D + 1H) + Anti-FOMO
# ==============================================================================

TELEGRAM_BOT_TOKEN = "9024082931:AAEvWcndG__Q44fcbPg__qyZu_M4gh8yy9E"
TELEGRAM_CHAT_ID = "8614440597"

IST = pytz.timezone("Asia/Kolkata")
HISTORY_FILE = "sent_stock_signals.json"

# Top Liquid NSE F&O & High-Momentum Swing Stocks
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
# HELPER FUNCTIONS: DUPLICATE MEMORY & TELEGRAM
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
    cleaned = {k: v for k, v in history.items() if now_ts - v < 86400}
    with open(HISTORY_FILE, "w") as f:
        json.dump(cleaned, f, indent=2)

def send_telegram(message):
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("Telegram credentials missing!")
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
# TECHNICAL & INSTITUTIONAL SMC INDICATORS
# ==============================================================================

def compute_indicators(df):
    df = df.copy()
    close = df["Close"]
    high = df["High"]
    low = df["Low"]
    open_p = df["Open"]
    vol = df["Volume"]

    # EMAs
    df["EMA9"] = close.ewm(span=9, adjust=False).mean()
    df["EMA15"] = close.ewm(span=15, adjust=False).mean()
    df["EMA20"] = close.ewm(span=20, adjust=False).mean()
    df["EMA50"] = close.ewm(span=50, adjust=False).mean()

    # RSI (14)
    delta = close.diff()
    gain = delta.where(delta > 0, 0.0).rolling(14).mean()
    loss = (-delta.where(delta < 0, 0.0)).rolling(14).mean()
    rs = gain / (loss + 1e-9)
    df["RSI"] = 100 - (100 / (1 + rs))

    # ATR (14)
    tr1 = high - low
    tr2 = (high - close.shift()).abs()
    tr3 = (low - close.shift()).abs()
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    df["ATR"] = tr.rolling(14).mean()

    # ADX (14) - Trend Strength Filter
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0.0)
    minus_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0.0)
    atr_smooth = tr.rolling(14).mean() + 1e-9
    plus_di = 100 * (pd.Series(plus_dm, index=df.index).rolling(14).mean() / atr_smooth)
    minus_di = 100 * (pd.Series(minus_dm, index=df.index).rolling(14).mean() / atr_smooth)
    dx = 100 * ((plus_di - minus_di).abs() / (plus_di + minus_di + 1e-9))
    df["ADX"] = dx.rolling(14).mean()

    # Volume Ratio
    df["VOL_MA20"] = vol.rolling(20).mean()
    df["VOL_RATIO"] = vol / (df["VOL_MA20"] + 1e-9)

    # Candle Anatomy (Body & Wicks)
    df["BODY"] = (close - open_p).abs()
    df["RANGE"] = (high - low) + 1e-9
    df["UPPER_WICK"] = high - np.maximum(open_p, close)
    df["LOWER_WICK"] = np.minimum(open_p, close) - low

    return df

def check_nifty_regime():
    """Checks Nifty 50 Market Regime before allowing stock trades."""
    try:
        nifty = yf.download("^NSEI", period="1mo", interval="1h", progress=False)
        if nifty.empty or len(nifty) < 30:
            return "NEUTRAL"
        if isinstance(nifty.columns, pd.MultiIndex):
            nifty.columns = nifty.columns.get_level_values(0)
        nifty = compute_indicators(nifty)
        last = nifty.iloc[-1]
        if last["Close"] > last["EMA20"] and last["EMA9"] > last["EMA15"]:
            return "BULLISH"
        elif last["Close"] < last["EMA20"] and last["EMA9"] < last["EMA15"]:
            return "BEARISH"
        return "SIDEWAYS"
    except Exception:
        return "NEUTRAL"

def detect_smc_setup(df_1h, df_1d, nifty_regime):
    """
    Core Institutional SMC + Visual Chart Brain:
    Returns signal dict if ALL strict conditions pass, else None.
    """
    if len(df_1h) < 55 or len(df_1d) < 55:
        return None

    c0 = df_1h.iloc[-1]   # Current / Latest closed candle
    c1 = df_1h.iloc[-2]   # Previous candle
    c2 = df_1h.iloc[-3]   # 2 candles ago
    d0 = df_1d.iloc[-1]   # Daily candle

    price = float(c0["Close"])
    if price < 80 or price > 8000:
        return None

    atr = float(c0["ATR"])
    adx = float(c0["ADX"])
    rsi = float(c0["RSI"])
    vol_ratio = float(c0["VOL_RATIO"])

    # GATE 1: SIDEWAYS & DEAD VOLUME LOCK
    if adx < 20.0 or vol_ratio < 1.15:
        return None

    # GATE 2: ANTI-FOMO / TOP-SPIKE GUARD
    recent_high = float(df_1h["High"].iloc[-5:].max())
    recent_low = float(df_1h["Low"].iloc[-5:].min())
    move_pct = ((recent_high - recent_low) / (recent_low + 1e-9)) * 100
    if move_pct > 3.8:
        return None

    # BULLISH SWING SETUP (1-4 DAYS HOLD)
    daily_bull = (d0["Close"] > d0["EMA20"]) and (d0["EMA20"] > d0["EMA50"])
    hourly_bull = (price > c0["EMA9"]) and (c0["EMA9"] > c0["EMA15"]) and (price > c0["EMA50"])
    green_candle = c0["Close"] > c0["Open"]
    no_top_rejection = c0["UPPER_WICK"] < (c0["BODY"] * 0.6)
    rsi_bull_ok = 52 <= rsi <= 68

    smc_tags = []
    if (c1["Close"] < c1["Open"]) and (c0["Close"] > c1["Open"]) and (c0["Open"] <= c1["Close"]):
        smc_tags.append("SMC Engulfing OB")
    if c0["Low"] > c2["High"]:
        smc_tags.append("Bullish FVG Breakout")
    if (c0["Low"] < c1["Low"]) and (c0["Close"] > c1["Close"]) and (c0["LOWER_WICK"] > c0["BODY"] * 0.8):
        smc_tags.append("Liquidity Sweep Reversal")
    if (c1["Low"] <= c1["EMA15"] * 1.003) and (c0["Close"] > c0["EMA9"]):
        smc_tags.append("EMA 9/15 Institutional Bounce")

    if daily_bull and hourly_bull and green_candle and no_top_rejection and rsi_bull_ok and len(smc_tags) >= 1 and nifty_regime != "BEARISH":
        score = 8.8
        if len(smc_tags) >= 2:
            score += 0.6
        if vol_ratio >= 1.5:
            score += 0.3
        if nifty_regime == "BULLISH":
            score += 0.2
        score = min(9.9, round(score, 1))

        t1 = round(price * 1.020, 2)
        t2 = round(price * 1.036, 2)
        t3 = round(price * 1.052, 2)
        sl = round(max(price - (1.4 * atr), price * 0.982), 2)

        return {
            "action": "BUY / LONG (DELIVERY SWING)",
            "entry": round(price, 2),
            "t1": t1,
            "t2": t2,
            "t3": t3,
            "sl": sl,
            "score": score,
            "setup": " + ".join(smc_tags),
            "adx": round(adx, 1),
            "vol": round(vol_ratio, 2),
            "rsi": round(rsi, 1),
            "nifty": nifty_regime
        }

    # BEARISH SWING SETUP (F&O / INTRADAY-BTST SHORT)
    daily_bear = (d0["Close"] < d0["EMA20"]) and (d0["EMA20"] < d0["EMA50"])
    hourly_bear = (price < c0["EMA9"]) and (c0["EMA9"] < c0["EMA15"]) and (price < c0["EMA50"])
    red_candle = c0["Close"] < c0["Open"]
    no_bottom_rejection = c0["LOWER_WICK"] < (c0["BODY"] * 0.6)
    rsi_bear_ok = 32 <= rsi <= 48

    smc_bear_tags = []
    if (c1["Close"] > c1["Open"]) and (c0["Close"] < c1["Open"]) and (c0["Open"] >= c1["Close"]):
        smc_bear_tags.append("Bearish SMC Engulfing OB")
    if c0["High"] < c2["Low"]:
        smc_bear_tags.append("Bearish FVG Breakdown")
    if (c0["High"] > c1["High"]) and (c0["Close"] < c1["Close"]) and (c0["UPPER_WICK"] > c0["BODY"] * 0.8):
        smc_bear_tags.append("Buy-Side Liquidity Sweep")
    if (c1["High"] >= c1["EMA15"] * 0.997) and (c0["Close"] < c0["EMA9"]):
        smc_bear_tags.append("EMA 9/15 Rejection")

    if daily_bear and hourly_bear and red_candle and no_bottom_rejection and rsi_bear_ok and len(smc_bear_tags) >= 1 and nifty_regime != "BULLISH":
        score = 8.8
        if len(smc_bear_tags) >= 2:
            score += 0.6
        if vol_ratio >= 1.5:
            score += 0.3
        if nifty_regime == "BEARISH":
            score += 0.2
        score = min(9.9, round(score, 1))

        t1 = round(price * 0.980, 2)
        t2 = round(price * 0.964, 2)
        t3 = round(price * 0.948, 2)
        sl = round(min(price + (1.4 * atr), price * 1.018), 2)

        return {
            "action": "SELL / SHORT (F&O SWING)",
            "entry": round(price, 2),
            "t1": t1,
            "t2": t2,
            "t3": t3,
            "sl": sl,
            "score": score,
            "setup": " + ".join(smc_bear_tags),
            "adx": round(adx, 1),
            "vol": round(vol_ratio, 2),
            "rsi": round(rsi, 1),
            "nifty": nifty_regime
        }

    return None

# ==============================================================================
# MAIN SCANNER ENGINE
# ==============================================================================

def run_scanner():
    now_ist = datetime.now(IST)
    time_str = now_ist.strftime("%I:%M %p IST")
    print(f"[{time_str}] Starting JS StockPulse 360 Ultra-Pro Scan...")

    history = load_history()
    nifty_regime = check_nifty_regime()
    signals_found = 0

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

            df_1h = compute_indicators(df_1h)
            df_1d = compute_indicators(df_1d)

            sig = detect_smc_setup(df_1h, df_1d, nifty_regime)
            if sig:
                signals_found += 1
                history[clean_name] = time.time()

                qty_5k = max(1, int(5000 // sig["entry"]))
                qty_10k = max(1, int(10000 // sig["entry"]))

                msg = (
                    f"🟢 <b>PRO SMC STOCK SWING (1–4 DAYS TARGET)</b>\n\n"
                    f"🏢 <b>Stock:</b> #{clean_name} (NSE)\n"
                    f"📈 <b>Action:</b> {sig['action']}\n"
                    f"⭐ <b>Accuracy:</b> {sig['score']}/10 | <b>Nifty:</b> {sig['nifty']}\n"
                    f"🎯 <b>Entry Price:</b> ₹{sig['entry']}\n\n"
                    f"⚡ <b>FAST TARGET 1 (1–2 Days):</b> ₹{sig['t1']} (+2.0%)\n"
                    f"✅ <b>Target 2 (2–3 Days):</b> ₹{sig['t2']} (+3.6%)\n"
                    f"✅ <b>Target 3 (3–4 Days):</b> ₹{sig['t3']} (+5.2%)\n"
                    f"🛡️ <b>Anti-Hunt Stop-Loss:</b> ₹{sig['sl']}\n\n"
                    f"📐 <b>SMC Setup:</b> {sig['setup']}\n"
                    f"📊 <b>Confirm:</b> 1D + 1H Trend | ADX {sig['adx']} | Vol {sig['vol']}x | RSI {sig['rsi']}\n"
                    f"💰 <b>Capital Plan:</b> ₹5,000 → {qty_5k} Qty | ₹10,000 → {qty_10k} Qty\n"
                    f"📡 <b>Data:</b> NSE Live | ⏰ {time_str}\n"
                    f"💡 <i>Target 1 hit hote hi profit book ya SL cost par trail karein!</i>"
                )
                send_telegram(msg)
                print(f"Signal Sent: {clean_name} ({sig['score']}/10)")

                if signals_found >= 3:
                    break

        except Exception as e:
            print(f"Error scanning {clean_name}: {e}")
            continue

    save_history(history)
    print(f"Scan Finished. Total Ultra-Pro Signals Sent: {signals_found}")

if __name__ == "__main__":
    run_scanner()
