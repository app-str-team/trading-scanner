# Algorithmic Trading Engine

A modular, quantitative market scanner designed to identify institutional accumulation, volatility contraction, and structural trend breakouts across the National Stock Exchange (NSE).

## 🏗️ Architecture Overview

The system utilizes a decoupled, stateless architecture. A central orchestrator reads configuration parameters from a YAML file, fetches historical market data, and routes the dataframes through isolated mathematical strategy modules. 

### Core Components
* **`DowRSIScanner_local_engine.py`**: The central orchestrator and router. Handles CLI arguments, YAML parsing, data fetching (via `yfinance`), market cap filtering, and delegates mathematical evaluation to specific strategy layers.
* **`config.yml`**: The control panel. Defines target universes (e.g., Nifty 500), active strategies, scan periods, and dynamic parameters (like `max_base_depth`).

### Quantitative Strategy Modules
The mathematical logic is separated into stateless filters, allowing for clean execution without "indicator soup":

1.  **`rsi_momentum_filter.py` (Base Builder Engine)**
    * `Value_Accumulation`: Detects tight Wyckoff consolidation boxes combined with specific RSI cooling parameters.
    * `Structural_Breakout`: Flags momentum ignition from historical bases.
2.  **`strategy_volume.py` (Liquidity Engine)**
    * `Supply_Exhaustion`: Identifies severe volume dry-ups (<50% of 50-day SMA) inside a Wyckoff box, signaling institutional float absorption.
    * `Pocket_Pivot`: Triggers on stealthy, high-volume demand shocks inside a base.
3.  **`strategy_sd_cloud.py` (Trend Rider Engine)**
    * `SD_Cloud_Buy`: A strict 8-point institutional trend filter utilizing dual EMA clouds (7/21 and 30/74) and RSI (21/35-MA) momentum confirmation.
    * `SD_Cloud_Early_Reversal`: Captures "Contra Trades" by identifying the exact moment short-term momentum flips bullish while the macro trend remains historically bearish.

## 🚀 Usage

The scanner is executed via the command line, pointing the orchestrator to the configuration file and specifying the desired job.

```bash
# Navigate to the workspace
cd D:\my_tradework

# Run a specific scan job defined in the YAML file
python DowRSIScanner_local_engine.py -c config.yml -j Nifty500_SD_Cloud_Breakouts

# Run the Wyckoff Value Accumulation scan
python DowRSIScanner_local_engine.py -c config.yml -j Nifty500_Value_Accumulation

s	  