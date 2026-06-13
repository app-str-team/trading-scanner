import requests
from bs4 import BeautifulSoup
import pandas as pd
import yaml
import argparse
import sys
import os
import urllib.parse

class DowRsiScanner:
    def __init__(self):
        self.session = requests.Session()
        
        # CRITICAL FIX: Added Origin and Referer to bypass anti-bot silent failures
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'application/json, text/javascript, */*; q=0.01',
            'X-Requested-With': 'XMLHttpRequest',
            'Origin': 'https://chartink.com',
            'Referer': 'https://chartink.com/screener/time-pass'
        })
        
        self.url_home = 'https://chartink.com/screener/time-pass' 
        self.url_process = 'https://chartink.com/screener/process'
        self.csrf_token = self._get_csrf_token()
    def _get_csrf_token(self):
        """Fetches the required CSRF token from Chartink to authenticate the POST request."""
        response = self.session.get(self.url_home)
        soup = BeautifulSoup(response.text, 'html.parser')
        token = soup.select_one('meta[name="csrf-token"]')
        if token:
            self.session.headers.update({'X-CSRF-TOKEN': token['content']})
            return token['content']
        else:
            raise Exception("Could not retrieve CSRF token. Chartink may have updated their security.")

    def build_scan_clause(self, min_mcap: int, max_mcap: int, sector: str, scan_type: str, period: int) -> str:
        """Constructs the Chartink syntax string based on the selected parameters."""
        
        # 1. Define Segment (CRITICAL FIX: Forced strict lowercase for backend API)
        clean_sector = sector.lower() if sector else "cash"
        segment = f"{{{clean_sector}}}"
        
        # 2. Define Market Cap Constraint
        mcap_clause = ""
        if min_mcap is not None and min_mcap > 0:
            mcap_clause += f" and market cap >= {min_mcap}"
        if max_mcap is not None:
            mcap_clause += f" and market cap <= {max_mcap}"
        
        # 3. Base Trend Consistency (Proven by Test C to be mathematically perfect)
        base_trend = f"daily countstreak( {period}, 1 where daily rsi( 14 ) >= 40 ) = {period}"
        
        # 4. Construct specific logic based on Scanner Type
        if scan_type == "Value_Accumulation":
            logic = f"{base_trend} and daily rsi( 14 ) <= 50 and daily rsi( 14 ) >= 40"
            
        elif scan_type == "Structural_Breakout":
            logic = f"{base_trend} and daily max( {period}, daily rsi( 14 ) ) >= 70 and daily close > 1 day ago high"
            
        elif scan_type == "Trend_Riding":
            logic = f"{base_trend} and daily max( {period}, daily rsi( 14 ) ) >= 70 and daily rsi( 14 ) >= 60"
            
        else:
            raise ValueError(f"Invalid scan_type: {scan_type}")

        # Assemble the final Chartink string
        full_clause = f"( {segment} ( {logic}{mcap_clause} ) )"
        
        print("\n--- COPY PASTE THIS INTO CHARTINK WEB ---")
        print(full_clause)
        print("-----------------------------------------\n")   
        
        return full_clause
    
    def run_scan(self, min_mcap: int, max_mcap: int, scan_type: str, period: int, sector: str = None):
        """Executes the scan and saves the results to a CSV."""
        
        # 1. Build the clean syntax clause
        scan_clause = self.build_scan_clause(min_mcap, max_mcap, sector, scan_type, period)
        
        # 2. CRITICAL FIX: Manually URL-encode the string to force '%20' instead of '+' for spaces.
        # This stops 'requests' from ruining the sector name (e.g., changing "nifty 500" to "nifty+500")
        encoded_clause = urllib.parse.quote(scan_clause)
        payload = f"scan_clause={encoded_clause}"
        
        # Explicitly set the content type for raw payload delivery
        headers = self.session.headers.copy()
        headers['Content-Type'] = 'application/x-www-form-urlencoded'
        
        # 3. Fire the request with our custom encoded string
        response = self.session.post(self.url_process, data=payload, headers=headers)
        
        # 4. Process the output
        clean_sector = sector.replace(" ", "") if sector else "AllCash"
        print(f" -> Scanning: {clean_sector:<20} | {scan_type:<20} | {period}d", end=" ")
        
        if response.status_code == 200:
            try:
                data = response.json()
                if 'data' in data and len(data['data']) > 0:
                    df = pd.DataFrame(data['data'])
                    
                    columns_to_keep = ['nsecode', 'name', 'close', 'per_chg', 'volume']
                    df = df[[col for col in columns_to_keep if col in df.columns]]
                    
                    filename = f"{scan_type}_{period}d_{clean_sector}.csv"
                    df.to_csv(filename, index=False)
                    
                    print(f" [FOUND {len(df):>3} STOCKS]")
                else:
                    print(" [0 MATCHES]")
            except Exception as json_err:
                print(f" [PARSING ERROR - Response was not JSON]")
        else:
            print(f" [FAILED - HTTP {response.status_code}]")

# ==========================================
# YAML Matrix Parser
# ==========================================
def run_jobs_from_config(config_path: str, scanner: DowRsiScanner, target_job: str = None):
    """Reads the YAML config and executes the defined job matrix."""
    if not os.path.exists(config_path):
        print(f"Error: Configuration file '{config_path}' not found.")
        sys.exit(1)

    with open(config_path, "r") as file:
        config = yaml.safe_load(file)

    for job in config.get('jobs', []):
        # If a specific job was requested and this isn't it, skip it.
        if target_job and job['name'] != target_job:
            continue

        print(f"\n{'='*50}")
        print(f" EXECUTING JOB: {job['name']}")
        print(f"{'='*50}")
        
        # --- Handle Universe-based Jobs ---
        if 'universes' in job:
            for uni_key in job['universes']:
                uni_data = config['universes'][uni_key]
                segment = uni_data['segment']
                
                min_cap = job.get('mcap_override', {}).get('min_mcap', uni_data['min_mcap'])
                max_cap = job.get('mcap_override', {}).get('max_mcap', uni_data['max_mcap'])
                
                for strategy in job.get('strategies', []):
                    for period in job.get('periods', []):
                        scanner.run_scan(min_cap, max_cap, strategy, period, segment)
                        
        # --- Handle Sector/Theme-based Jobs ---
        if 'sectors' in job:
            for sector in job['sectors']:
                min_cap = job.get('mcap_override', {}).get('min_mcap', None)
                max_cap = job.get('mcap_override', {}).get('max_mcap', None)
                
                for strategy in job.get('strategies', []):
                    for period in job.get('periods', []):
                        scanner.run_scan(min_cap, max_cap, strategy, period, sector)

# ==========================================
# Execution Entry Point
# ==========================================
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Execute custom Dow Theory & RSI scans via Chartink.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    
    parser.add_argument("-c", "--config", type=str, default=None,
                        help="Path to the YAML config file to run batch jobs (e.g., config.yaml).")
                        
    # NEW: Allow targeting a specific job inside the YAML
    parser.add_argument("-j", "--job", type=str, default=None,
                        help="Optional: Run a specific job by name from the YAML config (e.g., 'Bluechip_Breakouts').")
                        
    parser.add_argument("-t", "--scan-type", type=str, 
                        choices=["Value_Accumulation", "Structural_Breakout", "Trend_Riding"])
    parser.add_argument("-p", "--period", type=int, choices=[25, 50, 75])
    parser.add_argument("--min-mcap", type=int, default=0)
    parser.add_argument("--max-mcap", type=int, default=None)
    parser.add_argument("-s", "--sector", type=str, default=None)

    args = parser.parse_args()

    try:
        scanner = DowRsiScanner()
        
        # Mode 1: YAML Matrix Execution (Full or Single Job)
        if args.config:
            run_jobs_from_config(args.config, scanner, target_job=args.job)
            
        # Mode 2: Single Command Line Execution
        elif args.scan_type and args.period:
            scanner.run_scan(
                min_mcap=args.min_mcap,
                max_mcap=args.max_mcap,
                scan_type=args.scan_type,
                period=args.period,
                sector=args.sector
            )
        else:
            parser.print_help()
            print("\nError: You must provide either a --config file OR a --scan-type and --period.")
            
    except Exception as e:
        print(f"Fatal Error: {e}")
        sys.exit(1)