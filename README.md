# FinScope — NSE/BSE Financial Research Studio

A Streamlit prototype for researching NSE/BSE-listed companies using Yahoo Finance, performing selected Financial Statement Analysis (FSA), applying forensic and financial-distress screening indicators, and asking a Google Gemini-powered investigation assistant for explanations and follow-up procedures.

## What changed in this version

- **Presentation-friendly navigation:** the sidebar opens expanded by default, and Home, Search another company and Company snapshot controls are available in the main navigation bar on every applicable screen, even if the sidebar is collapsed.
- **Dedicated research launcher:** the large Explore your research button immediately follows the snapshot; the six research modules open on a separate screen. The score breakdown has its own prominent action.
- **FIEWS centerpiece:** large status-colored score, review priority, evidence coverage, full-weight range and thresholds. No changes to the scoring methodology or financial calculations.
- **Clearer actions:** larger, filled, bordered buttons for refresh, navigation, downloads and score breakdown, with keyboard focus states.

- **Multi-screen experience:** welcome → company selection → company snapshot → separate financial analysis, forensic screening, investigation assistant and methodology screens. The previous screen is no longer displayed underneath the current one.
- **Pastel theme:** lavender, sage, peach and blue; large navigation tiles, interactive ratio trends and persistent company navigation.
- **Session continuity:** switching sections retains downloaded company data and the chat conversation. Selecting another company clears the previous research and chat.
- **Upgrade your existing installation:** stop the old app, then copy the new `app.py` and `.streamlit/config.toml` into the existing folder, preserving your private `.env` and `.venv`. Alternatively extract this ZIP to a new folder and copy your private `.env` locally (never share it). Launch `run_app.bat`.

- **No API-key box in the app:** the Gemini key is read from a private local `.env` file. The professor/analyst does not need to type it into the sidebar.
- **Company quick-pick directory:** choose a company by name from a searchable NSE/BSE directory. The app automatically builds its Yahoo Finance ticker (`.NS` for NSE or `<BSE scrip code>.BO` for BSE).
- **Manual Yahoo search remains available:** for companies not in the curated directory, enter a company name or Yahoo Finance ticker and search.

## 1. Windows setup

1. Install Python 3.10 or newer.
2. Extract the ZIP file to a folder on your computer.
3. Double-click `run_app.bat`.
4. On the first run, the script creates a local `.env` file from `.env.example` and opens it in Notepad.
5. Paste your Gemini API key after `GEMINI_API_KEY=`. Save and close Notepad.
6. The script installs packages and starts Streamlit.
7. The app opens at `http://localhost:8501`.

You only add the key once on the computer where the app is running. The app itself has no API-key entry field.

### Manual setup (alternative)

Copy `.env.example` to a file named `.env` in the same folder as `app.py`, then edit it: \n
```dotenv
GEMINI_API_KEY=your_actual_google_gemini_api_key
GEMINI_MODEL=gemini-3.8-flash
```

Install and run:

```bash
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
streamlit run app.py
```

## 2. API-key security

- The ZIP contains `.env.example`, **not your actual API key**.
- The real `.env` file is excluded by `.gitignore` and must stay private.
- Do not paste your key into `app.py`, a screenshot, a report, or a public repository.
- If you give the ZIP to another person or they run the app on another computer, the `.env` file is not transferred. For a hosted deployment, configure `GEMINI_API_KEY` as a server-side secret (for example Streamlit secrets) rather than publishing the key.

## 3. Company directory

`company_directory.csv` contains a curated quick-pick list of Indian listed companies with common NSE symbols and BSE scrip codes. It is designed for convenient selection, not as a complete exchange master list. Listing symbols and corporate names can change. If a company is missing or a symbol no longer works, use the manual Yahoo Finance search field or update the CSV after verification.

Yahoo Finance symbol pattern used by this app:

- NSE: `NSE_SYMBOL.NS`, for example `TCS.NS`.
- BSE: `BSE_SCRIP_CODE.BO`, for example `532540.BO` for TCS.

The quick-pick reference list is cross-checked against the exchange/company ticker lists and BSE scrip-code tables linked below; confirm the selected symbol with Yahoo Finance at the time of use.

## 4. Analysis included

1. Financial statement retrieval: annual income statement, balance sheet and cash-flow statement where Yahoo Finance makes them available.
2. FSA: selected liquidity, profitability, solvency and earnings-quality ratios.
3. Beneish M-Score: the eight-variable model is calculated only if all required values are available.
4. Altman Z'': a non-manufacturing variant is used only when inputs are available; industry suitability must be assessed.
5. Rules-based review alerts: transparent thresholds flag patterns for review. These are not fraud probabilities.
6. Gemini assistant: uses the selected company's available data snapshot to explain findings and recommend investigation steps.

## 5. Important limitations

- `yfinance` is an independent Python interface to Yahoo Finance, not an official NSE/BSE API. Yahoo coverage, accounting labels, currency units and historical periods can vary by company.
- The directory is a convenience list and is not exhaustive or guaranteed to contain every current listed company.
- Missing fields are displayed as unavailable; they are not silently converted to zero.
- Beneish and Altman results are screening references, not proof of manipulation, fraud or financial distress. Model applicability varies by industry and company type.
- The red-flag thresholds are prototype rules, not calibrated using a verified set of Indian fraud cases. They do not represent a probability of fraud.
- Verify important findings against audited annual reports, notes to accounts and NSE/BSE filings.
- The app is an academic investigation-support prototype, not a regulatory-grade surveillance system or investment-advice service.

## 6. Files

- `app.py`: multi-screen Streamlit application
- `.streamlit/config.toml`: light pastel theme
- `company_directory.csv`: searchable NSE/BSE company and ticker quick-pick list
- `.env.example`: safe template for the private Gemini configuration
- `requirements.txt`: Python dependencies
- `run_app.bat`: Windows startup script

## 7. Documentation

- Google Gen AI Python SDK: https://googleapis.github.io/python-genai/
- Gemini API getting started: https://ai.google.dev/gemini-api/docs/get-started
- yfinance Ticker documentation: https://ranaroussi.github.io/yfinance/reference/api/yfinance.Ticker.html
- yfinance Search documentation: https://ranaroussi.github.io/yfinance/reference/api/yfinance.Search.html
- NSE listed underlyings/symbol list: https://www.nseindia.com/products-services/equity-derivatives-list-underlyings-information

## 8. WAI project upgrade — FIEWS and news

**Primary stakeholder:** regulatory financial surveillance/forensic analyst. Decision: prioritise companies and accounting areas for verification, not determine fraud or recommend securities trades.

FIEWS (Financial Integrity Early-Warning Score) v1 is an original **proposed academic screening framework**. Higher means more favorable. Weights: liquidity 20% (current ratio 10, quick ratio 10); solvency 30% (debt/equity 15, interest coverage 15); profitability 10% (net margin); earnings quality 25% (OCF/net income 15, receivables growth gap 10); forensic and distress 15% (Beneish 7.5, Altman 7.5). Benchmarks and individual points appear on the score screen and in the exported CSV. Green=100, amber=50, red=0, unassessed=no grade. Weighted points = weight × grade/100. Score = earned points / assessed weight ×100. Scores are withheld when assessed weight is below 80% or a pillar has no assessed inputs. Partial scores are provisional; the possible full-weight interval shows the impact of missing inputs. The model is not calibrated or independently validated, and the weights are design choices, not empirical coefficients. Non-financial companies with known sector only. Negative/non-positive equity is a separate adverse solvency signal even if debt/equity is undefined. All red indicators merit review even when the composite is favorable.

The company news page displays Yahoo-returned items newest first with publication timestamps (IST), publishers and article links where supplied. Headlines are not independently verified and are not used as score inputs. Refresh retrieves a new snapshot, not a continuous real-time feed. Financial statements are periodic; market data may be delayed.

The methodology page downloads an evidence ZIP (raw returned statements and adjusted market history, calculated annual ratios, FIEWS component grades/weights/points, flagged issues, news records, timestamps/currency/model metadata). Keep this export for each company demonstrated; verify figures against audited reports. Gemini receives the score inputs and is instructed to connect signals, separate observations from hypotheses and suggest prioritised verification. AI outputs still require human checking; the fallback is not AI. The separate 11–15 page WAI report and verification of live results remain to be completed.
