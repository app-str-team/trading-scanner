import pandas as pd
import pandas_ta as ta

class SdCloudFilter:
    """
    Mathematical engine for the SD Cloud Basic setup.
    Evaluates Trend (EMA Clouds), Momentum (RSI Cross), and Price Action.
    """

    def evaluate_setup(self, df: pd.DataFrame, scan_type: str, period: int = None, **kwargs) -> dict:
        """
        Evaluates SD Cloud buy and sell signals based on EMAs and RSI momentum.
        Note: 'period' is passed by the orchestrator but is ignored here because 
        the SD Cloud uses strict, hardcoded EMA lengths (7, 21, 30, 74).
        """
        # Guard clause: We need at least 74 days to calculate the Long-Term Cloud
        if len(df) < 75:
            return None

        # 1. Trend Math (Calculate the EMA Clouds)
        df['EMA_7'] = ta.ema(df['Close'], length=7)
        df['EMA_21'] = ta.ema(df['Close'], length=21)
        df['EMA_30'] = ta.ema(df['Close'], length=30)
        df['EMA_74'] = ta.ema(df['Close'], length=74)

        # 2. Momentum Math (RSI 21 and its 35-period SMA)
        df['RSI_21'] = ta.rsi(df['Close'], length=21)
        df['RSI_MA_35'] = df['RSI_21'].rolling(window=35).mean()

        # Clean up NaN values (drops the first 74 rows where LT cloud can't compute)
        df_clean = df.dropna(subset=['EMA_74', 'RSI_MA_35']).copy()
        if df_clean.empty:
            return None

        # 3. Extract the latest data points for current evaluation
        latest = df_clean.iloc[-1]

        # --- BOOLEAN LOGIC DEFINITIONS ---
        
        # Cloud Colors
        st_cloud_green = latest['EMA_7'] > latest['EMA_21']
        st_cloud_red = latest['EMA_7'] < latest['EMA_21']
        
        lt_cloud_green = latest['EMA_30'] > latest['EMA_74']
        lt_cloud_red = latest['EMA_30'] < latest['EMA_74']

        # Cloud Stacking (Ensuring the entire ST cloud is above/below the LT cloud)
        st_above_lt = min(latest['EMA_7'], latest['EMA_21']) >= max(latest['EMA_30'], latest['EMA_74'])
        st_below_lt = max(latest['EMA_7'], latest['EMA_21']) <= min(latest['EMA_30'], latest['EMA_74'])

        # Price Action Position
        price_above_clouds = latest['Close'] > max(latest['EMA_7'], latest['EMA_21'], latest['EMA_30'], latest['EMA_74'])
        price_below_clouds = latest['Close'] < min(latest['EMA_7'], latest['EMA_21'], latest['EMA_30'], latest['EMA_74'])

        # Momentum Cross
        rsi_positive = latest['RSI_21'] > latest['RSI_MA_35']
        rsi_negative = latest['RSI_21'] < latest['RSI_MA_35']

        is_match = False
        
        # 4. Strategy Evaluation
        if scan_type == "SD_Cloud_Buy":
            # 1) Short-term cloud above long-term cloud
            # 2) Both clouds green
            # 3) Candles above both clouds
            # 4) Positive cross in RSI
            is_match = (st_above_lt and 
                        st_cloud_green and 
                        lt_cloud_green and 
                        price_above_clouds and 
                        rsi_positive)

        elif scan_type == "SD_Cloud_Early_Reversal":
            # Requires the price to be above the short-term cloud
            price_above_st_cloud = latest['Close'] > max(latest['EMA_7'], latest['EMA_21'])
            
            is_match = (st_cloud_green and 
                        lt_cloud_red and 
                        price_above_st_cloud and 
                        rsi_positive)
                        
        elif scan_type == "SD_Cloud_Sell":
            is_match = (st_below_lt and 
                        st_cloud_red and 
                        lt_cloud_red and 
                        price_below_clouds and 
                        rsi_negative)

        # 5. Return Payload
        if is_match:
            return {
                'close': round(latest['Close'], 2),
                'ema_7': round(latest['EMA_7'], 2),
                'ema_74': round(latest['EMA_74'], 2),
                'rsi_21': round(latest['RSI_21'], 2),
                'rsi_ma': round(latest['RSI_MA_35'], 2)
            }
            
        return None