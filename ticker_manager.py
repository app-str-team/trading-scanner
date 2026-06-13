import pandas as pd
import os
import sys

class TickerManager:
    """
    Handles data access and symbol retrieval for universes and sectors.
    Can be reused across any quantitative project.
    """
    def __init__(self, master_db_path: str = "master_nse_universe.csv"):
        self.master_db_path = master_db_path
        self.master_df = self._load_master_db()

    def _load_master_db(self) -> pd.DataFrame:
        """Safely loads the master database."""
        if not os.path.exists(self.master_db_path):
            print(f"Fatal Error: Master Database '{self.master_db_path}' not found.")
            print("Please run build_master_db.py to generate it.")
            sys.exit(1)
        return pd.read_csv(self.master_db_path)

    '''
    def get_tickers(self, category_type: str, category_name: str) -> list:
        """
        Queries the database and returns a list of Yahoo-Finance ready tickers.
        """
        if category_type == 'universe':
            # Broad indices rely on dynamic market cap filtering downstream
            return [f"{sym}.NS" for sym in self.master_df['Symbol'].dropna().tolist()]
            
        elif category_type == 'sector':
            # Thematic indices rely on hardcoded Boolean flags
            if category_name in self.master_df.columns:
                filtered_df = self.master_df[self.master_df[category_name] == True]
                return [f"{sym}.NS" for sym in filtered_df['Symbol'].dropna().tolist()]
            else:
                print(f"  [!] Warning: Theme '{category_name}' not found in DB. Skipping.")
                return []
        
        return []
    '''

    def get_tickers(self, category_type: str, category_name: str) -> list:
        """
        Retrieves tickers from the master database.
        """
        # 1. Exact Column Match (Perfect for Thematic Sectors like "Nifty IT")
        if category_name in self.master_df.columns:
            filtered_df = self.master_df[self.master_df[category_name] == True]
            return [f"{sym}.NS" for sym in filtered_df['Symbol'].dropna().tolist()]
            
        # 2. Broad Universe Fallback (e.g., "Nifty 500")
        # If no specific column exists, but it's a universe job, we return ALL symbols.
        # The engine's market cap filters will dynamically separate them downstream!
        elif category_type == 'universe':
            return [f"{sym}.NS" for sym in self.master_df['Symbol'].dropna().tolist()]
            
        # 3. Fail gracefully if a specific sector is missing
        else:
            print(f"  [!] Warning: Theme '{category_name}' not found in Master DB. Skipping.")
            return []   