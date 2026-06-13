import pandas as pd
import pandas_ta as ta

class RsiMomentumFilter:
    """
    Core mathematical engine for evaluating technical setups.
    Stateless design with **kwargs for scalable custom strategy parameters.
    """
    
    def evaluate_setup(self, df: pd.DataFrame, scan_type: str, period: int, **kwargs) -> dict:
        """
        Evaluates the specific strategy on a raw DataFrame.
        """
        # 1. Technical Math (Wilder's RSI)
        df['RSI_14'] = ta.rsi(df['Close'], length=14)
        df_clean = df.dropna(subset=['RSI_14']).copy()
        
        if len(df_clean) < period + 1: return None 

        # 2. Base Trend Logic 
        df_clean['RSI_Over_40'] = df_clean['RSI_14'] >= 40
        streak_valid = df_clean['RSI_Over_40'].rolling(window=period).sum().iloc[-1] == period
        
        max_rsi = df_clean['RSI_14'].rolling(window=period).max().iloc[-1]
        hit_70 = max_rsi >= 70
        latest_rsi = df_clean['RSI_14'].iloc[-1]
        
        # 3. Specific Strategy Evaluation
        is_match = False
        
        if scan_type == "Value_Accumulation":
            # ---> DYNAMIC VARIABLE: Pull from kwargs or default to 15%
            max_base_depth = kwargs.get('max_base_depth', 0.15)
            
            rsi_base = streak_valid and (40 <= latest_rsi <= 50)
            
            period_high = df_clean['High'].rolling(window=period).max().iloc[-1]
            period_low = df_clean['Low'].rolling(window=period).min().iloc[-1]
            
            base_depth_pct = (period_high - period_low) / period_low
            
            # ---> DYNAMIC CHECK: Use the custom depth limit
            is_consolidating = base_depth_pct <= max_base_depth 
            
            latest_close = df_clean['Close'].iloc[-1]
            midpoint = period_low + ((period_high - period_low) * 0.5)
            above_floor = latest_close >= midpoint
            
            is_match = rsi_base and is_consolidating and above_floor
            
        elif scan_type == "Structural_Breakout":
            prev_high = df_clean['High'].iloc[-2]
            latest_close = df_clean['Close'].iloc[-1]
            is_match = streak_valid and hit_70 and (latest_close > prev_high)
            
        elif scan_type == "Trend_Riding":
            is_match = streak_valid and hit_70 and (latest_rsi >= 60)

        # 4. Return Payload
        if is_match:
            return {
                'rsi_current': round(latest_rsi, 2),
                'rsi_max': round(max_rsi, 2)
            }
        return None