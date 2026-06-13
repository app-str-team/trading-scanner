import yfinance as yf
import pandas as pd
import yaml
import argparse
import sys
import time
import os

# Import your decoupled internal libraries
from rsi_momentum_filter import RsiMomentumFilter
from ticker_manager import TickerManager
from strategy_sd_cloud import SdCloudFilter


class LocalDowScanner:
    def __init__(self, master_db_path="master_nse_universe.csv"):
        # Initialize internal modules
        self.data_layer = TickerManager(master_db_path)
        self.compute_layer = RsiMomentumFilter()
        self.sd_cloud_layer = SdCloudFilter()

    '''
    def process_ticker(self, yf_ticker: str, min_mcap: float, max_mcap: float, scan_type: str, period: int) -> dict:
        """Orchestrates IO and delegates mathematical evaluation."""
        try:
            # 1. Enforce Market Cap Boundaries
            ticker_obj = yf.Ticker(yf_ticker)
            try:
                mcap_cr = ticker_obj.info.get('marketCap', 0) / 10000000 
            except:
                mcap_cr = 0
                
            if min_mcap is not None and mcap_cr < min_mcap: return None
            if max_mcap is not None and mcap_cr > max_mcap: return None

            # 2. Fetch Time-Series Data
            df = ticker_obj.history(period="6mo")
            if df.empty: return None

            # 3. Delegate to Compute Layer
            engine_result = self.compute_layer.evaluate_setup(df, scan_type, period) # <--- Passed scan_type and updated function name

            # 4. Construct Payload
            if engine_result:
                return {
                    'nsecode': yf_ticker.replace('.NS', ''),
                    'close': round(df['Close'].iloc[-1], 2),
                    'rsi_current': engine_result['rsi_current'],
                    'rsi_max': engine_result['rsi_max'],
                    'mcap_cr': round(mcap_cr, 2),
                    'volume': int(df['Volume'].iloc[-1])
                }
            return None
            
        except Exception:
            return None
    '''
    
    '''
    def process_ticker(self, yf_ticker: str, min_mcap: float, max_mcap: float, scan_type: str, period: int, **kwargs) -> dict:
        """Orchestrates IO and delegates mathematical evaluation."""
        try:
            ticker_obj = yf.Ticker(yf_ticker)
            
            # 1. Enforce Market Cap Boundaries (Using fast_info to bypass rate limits)
            try:
                mcap_cr = ticker_obj.fast_info.get('marketCap', 0) / 10000000 
            except:
                mcap_cr = 0
                
            # Fail-safe: Only reject based on market cap if we successfully fetched it
            if mcap_cr > 0:
                if min_mcap is not None and mcap_cr < min_mcap: return None
                if max_mcap is not None and mcap_cr > max_mcap: return None

            # 2. Fetch Time-Series Data
            df = ticker_obj.history(period="1y")
            if df.empty: return None

            # 3. Delegate to Compute Layer
            if scan_type in ["SD_Cloud_Buy", "SD_Cloud_Sell"]:
                engine_result = self.sd_cloud_layer.evaluate_setup(df, scan_type, period)
            else:
                engine_result = self.compute_layer.evaluate_setup(df, scan_type, period, **kwargs)

            # 4. Construct Payload
            if engine_result:
                return {
                    'nsecode': yf_ticker.replace('.NS', ''),
                    'close': round(df['Close'].iloc[-1], 2),
                    'rsi_current': engine_result['rsi_current'],
                    'rsi_max': engine_result['rsi_max'],
                    'mcap_cr': round(mcap_cr, 2),
                    'volume': int(df['Volume'].iloc[-1])
                }
            return None
            
        except Exception:
            return None    
    '''
    
    def process_ticker(self, yf_ticker: str, min_mcap: float, max_mcap: float, scan_type: str, period: int, **kwargs) -> dict:
        """Orchestrates IO and delegates mathematical evaluation."""
        try:
            # 1. Enforce Market Cap Boundaries
            ticker_obj = yf.Ticker(yf_ticker)
            try:
                mcap_cr = ticker_obj.info.get('marketCap', 0) / 10000000 
            except:
                mcap_cr = 0
                
            if min_mcap is not None and mcap_cr < min_mcap: 
                print(f"      [FILTERED] Market Cap ({round(mcap_cr, 1)}Cr) is below {min_mcap}Cr minimum.")
                return None
            if max_mcap is not None and mcap_cr > max_mcap: 
                print(f"      [FILTERED] Market Cap ({round(mcap_cr, 1)}Cr) is above {max_mcap}Cr maximum.")
                return None

            # 2. Fetch Time-Series Data
            df = ticker_obj.history(period="1y")
            if df.empty: 
                print(f"      [FILTERED] No historical price data found from Yahoo Finance.")
                return None

            # 3. Delegate to Compute Layer (The Router)
            if scan_type in ["SD_Cloud_Buy", "SD_Cloud_Sell", "SD_Cloud_Early_Reversal"]:
                engine_result = self.sd_cloud_layer.evaluate_setup(df, scan_type, period)
            else:
                engine_result = self.compute_layer.evaluate_setup(df, scan_type, period)

            # 4. Construct Payload
            if engine_result:
                print(f"      [MATCH!]   Passed all {scan_type} criteria.")
                return {
                    'nsecode': yf_ticker.replace('.NS', ''),
                    'close': round(df['Close'].iloc[-1], 2),
                    # Uses .get() to safely grab either RSI_Current or RSI_21 depending on the engine
                    'rsi_current': engine_result.get('rsi_current', engine_result.get('rsi_21', 0)),
                    'mcap_cr': round(mcap_cr, 2),
                    'volume': int(df['Volume'].iloc[-1])
                }
            else:
                print(f"      [FILTERED] Failed the {scan_type} mathematical conditions.")
                return None
            
        except Exception as e:
            print(f"      [ERROR]    Failed due to system error: {e}")
            return None    

    def run_scan(self, tickers: list, min_mcap: float, max_mcap: float, category_name: str, scan_type: str, period: int, **kwargs):
        if not tickers: return

        print(f" -> Scanning: {category_name:<30} | {scan_type:<20}")
        
        passed_stocks = []
        for i, ticker in enumerate(tickers):
            print(f"    [{i+1:>3}/{len(tickers)}] {ticker:<15}")
            
            result = self.process_ticker(ticker, min_mcap, max_mcap, scan_type, period, **kwargs)
            if result:
                passed_stocks.append(result)
                
            time.sleep(0.05) 

        clean_name = category_name.replace(" ", "")
        filename = f"{scan_type}_{period}d_{clean_name}.csv"
        print(" " * 50, end="\r") 
        
        if passed_stocks:
            df_out = pd.DataFrame(passed_stocks)
            df_out = df_out.sort_values(by='rsi_current', ascending=False)
            df_out.to_csv(filename, index=False)
            print(f"    [FOUND {len(df_out):>3} STOCKS] -> Saved to {filename}")
        else:
            print(f"    [0 MATCHES]")

def run_jobs_from_config(config_path: str, scanner: LocalDowScanner, target_job: str = None):
    if not os.path.exists(config_path):
        print(f"Error: Configuration file '{config_path}' not found.")
        sys.exit(1)

    with open(config_path, "r") as file:
        config = yaml.safe_load(file)

    for job in config.get('jobs', []):
        if target_job and job['name'] != target_job: continue

        print(f"\n{'='*70}")
        print(f" EXECUTING JOB: {job['name']}")
        print(f"{'='*70}")
        
        if 'universes' in job:
            for uni_key in job['universes']:
                uni_data = config['universes'][uni_key]
                segment_name = uni_data['segment']
                min_cap = job.get('mcap_override', {}).get('min_mcap', uni_data['min_mcap'])
                max_cap = job.get('mcap_override', {}).get('max_mcap', uni_data['max_mcap'])
                
                # Fetch tickers using the new Data Layer
                tickers = scanner.data_layer.get_tickers('universe', segment_name)
                
                # Look for a custom depth in the YAML job, default to 15%
                max_depth = job.get('max_base_depth', 0.15)                
                
                for strategy in job.get('strategies', []):
                    for period in job.get('periods', []):
                        scanner.run_scan(tickers, min_cap, max_cap, segment_name, strategy, period, max_base_depth=max_depth)
                        
        if 'sectors' in job:
            for sector_name in job['sectors']:
                min_cap = job.get('mcap_override', {}).get('min_mcap', None)
                max_cap = job.get('mcap_override', {}).get('max_mcap', None)
                
                # Fetch tickers using the new Data Layer
                tickers = scanner.data_layer.get_tickers('sector', sector_name)
                
                # Look for a custom depth in the YAML job, default to 15%
                max_depth = job.get('max_base_depth', 0.15)                   
                
                for strategy in job.get('strategies', []):
                    for period in job.get('periods', []):
                        scanner.run_scan(tickers, min_cap, max_cap, sector_name, strategy, period, max_base_depth=max_depth)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Execute quantitative scans.")
    
    # YAML Execution
    parser.add_argument("-c", "--config", type=str, default=None, help="Run from YAML config")
    parser.add_argument("-j", "--job", type=str, default=None, help="Target specific YAML job")
    
    # Ad-Hoc Command Line Execution
    parser.add_argument("-t", "--scan-type", type=str, choices=["Value_Accumulation", "Structural_Breakout", "Trend_Riding"])
    parser.add_argument("-p", "--period", type=int, choices=[25, 50, 75])
    parser.add_argument("--min-mcap", type=int, default=0)
    parser.add_argument("--max-mcap", type=int, default=None)
    parser.add_argument("-s", "--sector", type=str, default=None)
    parser.add_argument("--max-base-depth", type=float, default=0.15, help="Max base depth (e.g., 0.25 for 25%)")

    args = parser.parse_args()

    try:
        scanner = LocalDowScanner()
        
        # Mode 1: YAML Execution
        if args.config:
            run_jobs_from_config(args.config, scanner, target_job=args.job)
            
        # Mode 2: Single Command Line Execution
        elif args.scan_type and args.period and args.sector:
            # 1. Ask for a strict Sector column first (e.g., "Nifty Auto")
            tickers = scanner.data_layer.get_tickers('sector', args.sector)
            
            # 2. If it's not a column, assume it's a broad Universe (e.g., "Nifty 500")
            if not tickers: 
                tickers = scanner.data_layer.get_tickers('universe', args.sector)
                
            scanner.run_scan(tickers, args.min_mcap, args.max_mcap, args.sector, args.scan_type, args.period, max_base_depth=args.max_base_depth)
            
        else:
            parser.print_help()
            print("\nError: You must provide either a --config file OR standard arguments (-t, -p, -s).")
            
    except KeyboardInterrupt:
        print("\n\nScan aborted by user.")
        sys.exit(0)
    except Exception as e:
        print(f"\nFatal Error: {e}")
        sys.exit(1)