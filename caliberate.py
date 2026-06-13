import yfinance as yf
import pandas_ta as ta
import pandas as pd
import warnings
import time

# Suppress pandas warnings for cleaner terminal output
warnings.filterwarnings("ignore")

def evaluate_ticker(ticker_symbol: str, period: int = 25) -> dict:
    """Evaluates a single ticker and returns a dictionary of the results."""
    yf_ticker = f"{ticker_symbol}.NS"
    
    try:
        # 1. Fetch data silently
        df = yf.download(yf_ticker, period="6mo", progress=False)
        
        if df.empty:
            return {"symbol": ticker_symbol, "status": "ERROR", "reason": "No data found"}
            
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        # 2. Calculate Standard Wilder's RSI (14)
        df['RSI_14'] = ta.rsi(df['Close'], length=14)
        df = df.dropna(subset=['RSI_14']).copy()
        
        if len(df) < period:
             return {"symbol": ticker_symbol, "status": "ERROR", "reason": f"Need {period} days, got {len(df)}"}

        # 3. Engine Logic
        df['RSI_Over_40'] = df['RSI_14'] >= 40
        df['Streak_Valid'] = df['RSI_Over_40'].rolling(window=period).sum() == period
        
        df['Max_RSI_Recent'] = df['RSI_14'].rolling(window=period).max()
        df['Hit_70'] = df['Max_RSI_Recent'] >= 70
        
        df['Current_RSI_Valid'] = df['RSI_14'] >= 60
        
        latest = df.iloc[-1]
        
        is_match = bool(latest['Streak_Valid'] and latest['Hit_70'] and latest['Current_RSI_Valid'])
        
        return {
            "symbol": ticker_symbol,
            "status": "PASS" if is_match else "FAIL",
            "rsi_current": round(latest['RSI_14'], 2),
            "rsi_max": round(latest['Max_RSI_Recent'], 2),
            "streak_valid": bool(latest['Streak_Valid'])
        }
        
    except Exception as e:
        return {"symbol": ticker_symbol, "status": "ERROR", "reason": str(e)}

def run_bulk_calibration(ticker_list: list):
    print(f"\n🚀 Starting Bulk Calibration for {len(ticker_list)} stocks...\n")
    
    results = []
    passed = 0
    failed = []
    errors = []

    for i, ticker in enumerate(ticker_list):
        # Format terminal output to look like a progress bar
        print(f"[{i+1:>2}/{len(ticker_list)}] Analyzing {ticker:<15} ... ", end="", flush=True)
        
        res = evaluate_ticker(ticker, period=25)
        
        if res["status"] == "PASS":
            print("✅ PASS")
            passed += 1
        elif res["status"] == "FAIL":
            print(f"❌ FAIL (RSI: {res.get('rsi_current')}, Max RSI: {res.get('rsi_max')}, Streak: {res.get('streak_valid')})")
            failed.append(res)
        else:
            print(f"⚠️ ERROR ({res.get('reason')})")
            errors.append(res)
            
        results.append(res)
        
        # Tiny sleep to respect Yahoo Finance rate limits
        time.sleep(0.1)

    # Print Final Summary
    print("\n" + "="*50)
    print(" 📊 CALIBRATION SUMMARY")
    print("="*50)
    print(f" Total Tested : {len(ticker_list)}")
    print(f" Total PASS   : {passed}")
    print(f" Total FAIL   : {len(failed)}")
    print(f" Total ERROR  : {len(errors)}")
    print("="*50)
    
    if len(failed) > 0:
        print("\n🔍 FAILURE ANALYSIS (Why they failed locally):")
        for f in failed:
            print(f" - {f['symbol']}: Current RSI={f['rsi_current']} (Needs >= 60) | Max RSI={f['rsi_max']} (Needs >= 70) | Streak={f['streak_valid']}")
            
    # Calculate match rate
    match_rate = (passed / (len(ticker_list) - len(errors))) * 100 if (len(ticker_list) - len(errors)) > 0 else 0
    print(f"\n🎯 Accuracy Score: {match_rate:.1f}% Match with Chartink")


if __name__ == "__main__":
    # ---> PASTE YOUR 73 TICKERS HERE <---
    # Example format: ["RELIANCE", "TCS", "INFY", "ZOMATO"]
    chartink_73_list = ["KIRLOSENG","SAREGAMA","CARBORUNIV","WELSPUNLIV","TRITURBINE","VIJAYA","CROMPTON","SOLARINDS","MEDANTA","AMBER","GRAPHITE","ATUL","MANKIND","NAVINFLUOR","MCX","DEEPAKFERT",
      "SCI","ADANIPORTS","PWL","RADICO","ONESOURCE","MARICO","LAURUSLABS","FLUOROCHEM","TATACONSUM","POLICYBZR","HONASA","ANANDRATHI","LALPATHLAB",
      "PPLPHARMA","ACUTAAS","GRANULES","ADANIENT","HEALTHCARE","AUROPHARMA","PNBHOUSING","BERGEPAINT","IDEA","12.95","GRASIM","BALRAMCHIN","JUBLINGREA",
      "NATCOPHARM","ONGC","NEULANDLAB","YESBANK","GABRIEL","ASIANPAINT","APARINDS","BAJAJ-AUTO","POLYCAB","FORTIS","DEEPAKNTR","BSE","CRAFTSMAN",
      "CAPLIPOINT","ADANIPOWER","LLOYDSME","JUBLPHARMA","GODREJIND","THERMAX","VEDL","DIVISLAB","HFCL","AJANTPHARM","ADANIGREEN","CPPLUS",
      "SAIL","BHEL","RRKABEL","WELCORP","NLCINDIA"]
    
    run_bulk_calibration(chartink_73_list)