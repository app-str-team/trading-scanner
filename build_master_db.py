import pandas as pd
import os
import glob

# ==========================================
# TRANSLATION DICTIONARY
# Maps messy NSE filenames to your clean YAML names.
# You only need a partial match of the filename here!
# ==========================================
NAME_MAP = {
    "niftypharma": "Nifty Pharma",
    "niftyit": "Nifty IT",
    "niftyauto": "Nifty Auto",
    "niftyfmcg": "Nifty FMCG",
    "niftymetal": "Nifty Metal",
    "niftyenergy": "Nifty Energy",
    "niftypsubank": "Nifty PSU Bank",
    "niftyprivatebank": "Nifty Private Bank",
    "niftyrealty": "Nifty Realty",
    "niftymedia": "Nifty Media",
    "niftyoilgas": "Nifty Oil & Gas",
    "niftyhealthcare": "Nifty Healthcare",
    "niftyinfrastructure": "Nifty Infrastructure",
    "niftyev_newageautomotive": "Nifty EV & New Age Automotive",
    "niftyindiadefence": "Nifty India Defence", 
    "niftyindiadigital": "Nifty India Digital",
    "niftyrural": "Nifty Rural",
    "niftytransportationandlogistics": "Nifty Transportation & Logistics",
    "niftyinfrastructurelogistics": "Nifty India Infrastructure & Logistics",
    "niftyIndiaInternet": "Nifty India Internet",
    "niftymnc": "Nifty MNC",
    "niftyconsumption": "Nifty India Consumption",
    "niftyEv_NewAgeAutomotive": "The Nifty EV & New Age Automotive",
    "niftyfinance": "Nifty Financial Services",
    "niftybank": "Nifty Bank"
    
}

def clean_symbols(df):
    """Finds the symbol column (ignoring case/whitespace) and returns a clean list."""
    df.columns = df.columns.str.strip()
    for col in df.columns:
        if col.lower() == 'symbol':
            return df[col].dropna().astype(str).str.strip().tolist()
    return []

def translate_filename(raw_filename: str) -> str:
    """Translates 'ind_niftypharmalist' into 'Nifty Pharma' based on the map."""
    clean_name = raw_filename.lower().replace("ind_", "").replace("list", "").replace(".csv", "")
    
    # Check if any of our map keys exist in this cleaned filename
    for key, yaml_name in NAME_MAP.items():
        if key in clean_name:
            return yaml_name
            
    # Fallback: If it's a completely new theme not in the map, just title-case it
    return clean_name.replace("_", " ").title()

def build_master_database(raw_data_folder="nse_raw_data", output_filename="master_nse_universe.csv"):
    print(f"🛠️ Building Master Database from '{raw_data_folder}/'...\n")
    
    if not os.path.exists(raw_data_folder):
        print(f"Error: Folder '{raw_data_folder}' does not exist.")
        return

    all_csv_files = glob.glob(os.path.join(raw_data_folder, "*.csv"))
    
    if not all_csv_files:
        print("Error: No CSV files found.")
        return

    master_symbols = set()
    file_data_map = {} 
    
    for filepath in all_csv_files:
        filename = os.path.basename(filepath)
        yaml_friendly_name = translate_filename(filename)
        
        try:
            df = pd.read_csv(filepath)
            symbols = clean_symbols(df)
            master_symbols.update(symbols)
            
            # Save using the CLEAN YAML name
            file_data_map[yaml_friendly_name] = set(symbols)
            print(f"Loaded: {yaml_friendly_name:<35} ({len(symbols)} stocks)")
        except Exception as e:
            print(f"Failed to read {filename}: {e}")

    # Build the Master DataFrame
    master_df = pd.DataFrame(sorted(list(master_symbols)), columns=['Symbol'])
    
    print("\nMapping sectors and themes...")
    for theme_name, theme_symbols in file_data_map.items():
        # This will now create columns like "Nifty Pharma" instead of "ind_niftypharmalist"
        master_df[theme_name] = master_df['Symbol'].isin(theme_symbols)

    master_df.to_csv(output_filename, index=False)
    
    print("\n" + "="*50)
    print(f"✅ SUCCESS: Master Database Created!")
    print(f"Total Unique Stocks : {len(master_df)}")
    print(f"Total Thematic Tags : {len(file_data_map)}")
    print(f"Saved to File       : {output_filename}")
    print("="*50 + "\n")

if __name__ == "__main__":
    build_master_database()