from __future__ import annotations

import os
from html import escape
import re
import json
import math
import warnings
import io
import zipfile
from urllib.parse import urlparse
from datetime import timezone
from pathlib import Path
from datetime import datetime
from typing import Any, Optional

import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st
import yfinance as yf
from dotenv import load_dotenv

APP_DIR = Path(__file__).resolve().parent
# Load the API key from a private local .env file. The .env file is excluded from the ZIP.
load_dotenv(APP_DIR / ".env", override=False)

warnings.filterwarnings("ignore", category=FutureWarning)

APP_TITLE = "FinScope | Financial Research Studio"
APP_SUBTITLE = "NSE / BSE company research · Financial Statement Analysis · Forensic screening · AI investigation assistant"
GEMINI_MODEL = os.getenv("GEMINI_MODEL", "gemini-3.8-flash").strip() or "gemini-3.8-flash"

st.set_page_config(
    page_title=APP_TITLE,
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ----------------------------- Styling -------------------------------------
st.markdown("""
<style>
.stApp {background: #f7f6fc; color:#25263f;}
[data-testid="stHeader"] {background:rgba(247,246,252,.94);}
[data-testid="stMainBlockContainer"], .main .block-container {max-width: 1250px; padding-top:1.65rem; padding-bottom:3rem;}
[data-testid="stSidebar"] {background:#eeedf8; border-right:1px solid #e2dff0;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {color:#54516f;}
h1,h2,h3,h4 {letter-spacing:-.035em; color:#282741 !important;}
.hero {padding: clamp(24px,4vw,55px); border-radius:28px; background:linear-gradient(125deg,#e8e1fb 0%,#f0e9fb 55%,#dbf0e7 100%); border:1px solid #e5dff2; margin-bottom:12px;}
.hero h1 {font-size:clamp(2rem,4vw,3.65rem); line-height:1.07; margin:12px 0 18px;}
.hero p {font-size:1.08rem; max-width:780px; color:#4e4d6b; line-height:1.7;}
.eyebrow {font-size:.72rem; font-weight:750; letter-spacing:.13em; text-transform:uppercase; color:#645295;}
.brand {font-size:1.55rem; font-weight:800; letter-spacing:-.045em; color:#4c3d80;}
.muted,.small-note {color:#5d5b73; font-size:.86rem; line-height:1.55;}
.section-head {background:linear-gradient(115deg,#ede7fa,#f9f6ff); padding:24px 28px; border-radius:22px; border:1px solid #e8e1f4; margin:4px 0 14px;}
.section-head h1 {margin:8px 0; font-size:clamp(1.7rem,3vw,2.6rem);}
.section-head p {margin:0; color:#595573; line-height:1.6;}
.tile {padding:20px; border-radius:18px; min-height:154px; border:1px solid #e2dff0; margin-bottom:7px;}
.tile h3 {font-size:1.1rem; margin:8px 0; line-height:1.35;}
.tile p {font-size:.9rem; color:#4f5069; margin:0; line-height:1.55;}
.tile .number {font-size:.78rem; font-weight:750; color:#65548e;}
.alert-card,.good-card {padding:18px 20px; border-radius:16px; margin:10px 0; line-height:1.65;}
.alert-card {background:#fbe5e8; border:1px solid #eac4cb; color:#8d2638;}
.good-card {background:#e3f3eb; border:1px solid #d0e8db; color:#31594a;}
[data-testid="stMetric"] {background:#fff; border:1px solid #e5e1f1; padding:16px; border-radius:18px; box-shadow:0 3px 12px rgba(68,53,109,.045);}
[data-testid="stMetricValue"] {font-size:clamp(1.15rem,2.2vw,1.8rem); color:#383259;}
[data-testid="stMetricLabel"] {color:#595573;}
[data-testid="stVerticalBlockBorderWrapper"] {border-radius:18px;}
/* Action controls are deliberately distinct from metric and content cards. */
.stButton button,.stDownloadButton button,[data-testid="stFormSubmitButton"] button {border-radius:13px; min-height:56px; padding:12px 20px; font-weight:750; font-size:1.05rem; border:1.5px solid #9f90cb; box-shadow:0 3px 0 #d7cdea; transition:box-shadow .15s,transform .15s,background .15s;}
.stButton button p,.stDownloadButton button p,[data-testid="stFormSubmitButton"] button p {font-size:1.05rem; font-weight:750; line-height:1.3;}
.stButton button[kind="secondary"],.stDownloadButton button[kind="secondary"], [data-testid="stBaseButton-secondary"] {background:#eee8fa;color:#493678;}
.stButton button[kind="primary"], [data-testid="stBaseButton-primary"] {background:#6750a4;color:white;border-color:#6750a4;box-shadow:0 3px 0 #493678;}
.stButton button:not(:disabled):hover,.stDownloadButton button:not(:disabled):hover {transform:translateY(-1px);box-shadow:0 5px 12px #6f54ac30;border-color:#6750a4;}
.stButton button:focus-visible,.stDownloadButton button:focus-visible {outline:3px solid #a69bdf;outline-offset:3px;}
.stButton button:disabled {opacity:.55;box-shadow:none;}
/* Streamlit keeps the sidebar available on desktop; top navigation is a second path if collapsed. */
[data-testid="stSidebar"] {background:linear-gradient(175deg,#e9e2f8 0%,#f6f2fc 67%,#e6f2ed 100%);border-right:1px solid #dcd4ed;}
[data-testid="stSidebar"] [data-testid="stSidebarContent"] {padding-top:.65rem;}
[data-testid="stSidebar"] .stButton button {min-height:47px; padding:9px 13px;justify-content:flex-start;text-align:left;box-shadow:none;border-radius:10px;}
[data-testid="stSidebar"] .stButton button p {font-size:.9rem;line-height:1.25;}
[data-testid="stSidebar"] .stButton button[kind="secondary"] {background:#ffffffb8;border:1px solid #ded5ed;color:#4d3e76;}
[data-testid="stSidebar"] .stButton button[kind="primary"] {background:#6750a4;color:white;}
[data-testid="stSidebar"] .stButton button[kind="primary"] p {color:white;}
.nav-brand {display:flex;align-items:center;gap:12px;padding:13px 10px 16px;}
.nav-logo {display:grid;place-items:center;flex:none;width:43px;height:43px;background:#6750a4;color:#fff;border-radius:14px;font-size:1.3rem;font-weight:800;box-shadow:0 4px 10px #6750a43b;}
.nav-brand .brand {font-size:1.65rem;line-height:1.05;}
.nav-brand .muted {font-size:.72rem;line-height:1.3;margin-top:4px;}
.nav-label {font-size:.69rem;letter-spacing:.13em;text-transform:uppercase;color:#665585;font-weight:800;margin:8px 0 1px;}
.active-company {background:#fff;border:1px solid #dcd5ec;border-radius:15px;padding:13px 14px;margin:2px 0 5px;overflow-wrap:anywhere;}
.active-company b {display:block;color:#34275a;font-size:1rem;line-height:1.35;margin:5px 0;}
.company-symbol {font-size:.75rem;font-weight:750;color:#645295;}
.st-key-top_navigation {padding:7px 10px 10px;border:1px solid #e0d8f0;border-radius:17px;background:#f0ebf9;}
.st-key-top_navigation .stButton button {min-height:49px;}
.st-key-top_navigation .stButton button p {font-size:.95rem;}
.st-key-research_actions .stButton button {min-height:64px;}
.st-key-research_actions .stButton button p {font-size:1.12rem;}
.st-key-research_header .section-head {padding:14px 22px;margin:2px 0 4px;}
.st-key-research_header .section-head h1 {font-size:clamp(1.6rem,2.6vw,2.3rem);margin:4px 0;}
.score-hero {background:linear-gradient(120deg,#e9e2fa 0%,#f9f6ff 56%,#f0f6f2 100%);border:1.5px solid #c9b9ed;border-radius:23px;padding:22px 26px;box-shadow:0 7px 24px #6650a415;}
.score-kicker {color:#6750a4;font-size:.72rem;letter-spacing:.14em;font-weight:800;text-transform:uppercase;}
.score-title {font-weight:800;color:#332651;font-size:clamp(1.05rem,2vw,1.5rem);margin:5px 0 12px;}
.score-layout {display:flex;align-items:center;gap:28px;flex-wrap:wrap;}
.score-main {flex:1 1 175px;}
.score-number {font-size:clamp(2.5rem,5.5vw,4.5rem);font-weight:850;line-height:1.07;letter-spacing:-.06em;}
.score-denominator {font-size:1.25rem;letter-spacing:0;color:#5e5674;font-weight:650;}
.score-status {display:inline-block;padding:6px 12px;border-radius:8px;font-size:.88rem;font-weight:750;margin-top:9px;}
.score-evidence {flex:2 1 245px;font-size:.92rem;color:#4c4862;}
.score-track {height:12px;border-radius:999px;background:#ddd6ed;overflow:hidden;margin:8px 0 10px;}
.score-track span {display:block;height:100%;border-radius:999px;}
.score-scale {display:flex;gap:8px;flex-wrap:wrap;margin-top:14px;}
.score-scale span {border-radius:7px;padding:5px 8px;font-size:.76rem;font-weight:700;}
.score-note {margin-top:13px;font-size:.8rem;color:#514b65;line-height:1.5;}

[data-testid="stChatMessage"] {border:1px solid #e6e0ef; border-radius:18px; background:#fff; padding:12px;}
/* Market tape: two identical groups create a seamless right-to-left loop. */
.market-tape {border:1px solid #ddd5ee;border-radius:15px;background:#fff;overflow:hidden;margin:0 0 5px;box-shadow:0 3px 12px #4936780b;}
.market-tape-head {display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:5px 16px;padding:9px 15px;background:#f0ebf9;color:#514477;font-size:.72rem;font-weight:650;}
.market-tape-label {font-size:.75rem;letter-spacing:.08em;font-weight:850;text-transform:uppercase;}
.market-tape-window {overflow:hidden;padding:0;container-type:inline-size;}
.market-tape-track {display:flex;width:max-content;animation:market-tape-scroll var(--tape-duration,55s) linear infinite;}
.market-tape-group {display:flex;flex:none;align-items:center;min-width:0;}
.market-tape-track .market-tape-group {min-width:100cqw;justify-content:space-around;}
.market-quote {display:inline-flex;align-items:center;gap:9px;white-space:nowrap;padding:12px 21px;border-right:1px solid #e8e1f2;font-size:.88rem;color:#39334f;}
.market-quote b {font-weight:800;color:#493678;}
.market-price {font-weight:750;font-variant-numeric:tabular-nums;}
.market-move {font-weight:750;font-variant-numeric:tabular-nums;}
.market-up {color:#17633e;}.market-down {color:#a52d40;}.market-flat {color:#666278;}
.market-date {color:#716b85;font-size:.7rem;}
.market-tape-window:hover .market-tape-track,.market-tape-window:focus-within .market-tape-track {animation-play-state:paused;}
.market-tape-empty {padding:12px 15px;color:#716b85;font-size:.85rem;}
@keyframes market-tape-scroll {from {transform:translateX(0);} to {transform:translateX(-50%);}}
@media(prefers-reduced-motion:reduce) {.market-tape-window{overflow-x:auto;}.market-tape-track{animation:none;}.market-tape-group[aria-hidden="true"]{display:none;}}


/* FinScope contrast safety net: native theme config is the primary source.
   These rules protect the fixed pastel surfaces even if a visitor selects a
   built-in dark theme or the project config is absent. Do not recolor the
   custom financial status cards, native alert text, or dataframe canvas. */
.stApp {color-scheme:light; color:#282741;}
[data-testid="stMainBlockContainer"], .main .block-container {padding-top:4.25rem;}
.stApp [data-testid="stHeading"] h1,
.stApp [data-testid="stHeading"] h2,
.stApp [data-testid="stHeading"] h3,
.stApp [data-testid="stHeading"] h4,
.stApp .section-head h1,.stApp .hero h1,.stApp .tile h3 {color:#282741 !important;}
.stApp [data-testid="stWidgetLabel"],
.stApp [data-testid="stWidgetLabel"] p,
.stApp [data-testid="stRadio"] [role="radiogroup"] label,
.stApp [data-testid="stRadio"] [role="radiogroup"] label p,
.stApp [data-testid="stCheckbox"] label p,
.stApp [data-testid="stCaptionContainer"],
.stApp [data-testid="stCaptionContainer"] p {color:#514d66 !important;}
.stApp [data-testid="stMarkdownContainer"]:not([data-testid="stAlert"] *) > :is(p,ul,ol,blockquote) {color:#282741;}
.stApp [data-testid="stMarkdownContainer"]:not([data-testid="stAlert"] *) a {color:#50378d;}
.stApp [data-testid="stMetricLabel"] p {color:#514d66 !important;}
.stApp [data-testid="stMetricValue"] {color:#383259 !important;}
.stApp [data-testid="stExpander"] summary {color:#282741;background:#f7f6fc;}
.stApp [data-testid="stExpander"] summary p {color:#282741 !important;}
.stApp [data-testid="stExpander"] details,
.stApp [data-testid="stForm"] {border-color:#bcb1d4;}
/* Selectboxes, search inputs and chat composer, including placeholder text. */
.stApp [data-baseweb="select"] > div,
.stApp [data-baseweb="input"], .stApp [data-baseweb="base-input"],
.stApp [data-baseweb="textarea"], .stApp [data-testid="stChatInput"] {background:#fff !important; color:#282741 !important; border-color:#bcb1d4 !important;}
.stApp [data-baseweb="select"] :is(div,span,input),
.stApp [data-baseweb="input"] input,
.stApp [data-baseweb="textarea"] textarea,
.stApp [data-testid="stChatInput"] textarea {color:#282741 !important; -webkit-text-fill-color:#282741;}
.stApp [data-baseweb="select"] svg {color:#514477 !important;}
.stApp :is(input,textarea)::placeholder {color:#625d76 !important; -webkit-text-fill-color:#625d76; opacity:1;}
[data-baseweb="popover"] [role="listbox"], [data-baseweb="popover"] [role="listbox"] ul {background:#fff !important;color:#282741 !important;}
[data-baseweb="popover"] [role="option"], [data-baseweb="popover"] [role="option"] :is(div,span) {color:#282741 !important;background:transparent;}
[data-baseweb="popover"] [role="option"]:hover,[data-baseweb="popover"] [role="option"][aria-selected="true"] {background:#e8e1f9 !important;}
.stApp [data-testid="stChatMessage"] [data-testid="stMarkdownContainer"] > :is(p,ul,ol) {color:#282741;}
/* Buttons retain their contrasting foreground on all screens, even disabled. */
.stApp :is(.stButton,.stDownloadButton,[data-testid="stFormSubmitButton"],[data-testid="stLinkButton"]) :is(button,a)[kind="primary"] {background:#6750a4;color:#fff;border-color:#6750a4;}
.stApp :is(.stButton,.stDownloadButton,[data-testid="stFormSubmitButton"],[data-testid="stLinkButton"]) :is(button,a)[kind="primary"] p {color:#fff !important;}
.stApp :is(.stButton,.stDownloadButton,[data-testid="stFormSubmitButton"],[data-testid="stLinkButton"]) :is(button,a)[kind="secondary"] {background:#eee8fa;color:#493678;border-color:#9f90cb;}
.stApp :is(.stButton,.stDownloadButton,[data-testid="stFormSubmitButton"],[data-testid="stLinkButton"]) :is(button,a)[kind="secondary"] p {color:#493678 !important;}
.stApp :is(.stButton,.stDownloadButton,[data-testid="stFormSubmitButton"]) button:disabled {background:#e3deed !important;color:#5d5570 !important;border-color:#bcb1d4 !important;opacity:1;box-shadow:none;}
.stApp :is(.stButton,.stDownloadButton,[data-testid="stFormSubmitButton"]) button:disabled p {color:#5d5570 !important;}
.stApp [data-testid="stHeader"] {color:#282741;}
.stApp [data-testid="stHeader"] button {color:#282741;}

/* Chat composer: independent of theme, including Streamlit's pinned bottom area. */
[data-testid="stBottom"], [data-testid="stBottomBlockContainer"] {
    background: #f7f6fc !important;
    color: #282741 !important;
    color-scheme: light !important;
}
[data-testid="stChatInput"], .stChatInput,
[data-testid="stChatInput"] [data-baseweb="textarea"],
[data-testid="stChatInput"] [data-baseweb="textarea"] > div,
.stChatInput [data-baseweb="textarea"],
.stChatInput [data-baseweb="textarea"] > div {
    background-color: #ffffff !important;
    color: #282741 !important;
    border-color: #9f90cb !important;
    color-scheme: light !important;
}
:is([data-testid="stChatInput"], .stChatInput) :is(textarea, input),
textarea[data-testid="stChatInput"], textarea[data-testid="stChatInputTextArea"] {
    background: #ffffff !important;
    color: #282741 !important;
    -webkit-text-fill-color: #282741 !important;
    caret-color: #493678 !important;
    opacity: 1 !important;
    font-size: 1rem !important;
    font-weight: 500 !important;
}
:is([data-testid="stChatInput"], .stChatInput) :is(textarea, input)::placeholder,
textarea[data-testid="stChatInput"]::placeholder,
textarea[data-testid="stChatInputTextArea"]::placeholder {
    color: #514d66 !important;
    -webkit-text-fill-color: #514d66 !important;
    opacity: 1 !important;
}
:is([data-testid="stChatInput"], .stChatInput) :is(textarea, input)::selection {
    background: #ddd2f4 !important;
    color: #282741 !important;
}
:is(div[data-testid="stChatInput"], .stChatInput):focus-within {
    outline: 2px solid #6750a4 !important;
    outline-offset: 2px;
    border-radius: 12px;
}
[data-testid="stChatInputSubmitButton"],
:is([data-testid="stChatInput"], .stChatInput) button[type="submit"] {
    background: #6750a4 !important;
    color: #ffffff !important;
    border: 1px solid #6750a4 !important;
    border-radius: 9px !important;
    opacity: 1 !important;
}
[data-testid="stChatInputSubmitButton"] svg,
:is([data-testid="stChatInput"], .stChatInput) button[type="submit"] svg {
    color: #ffffff !important;
    fill: currentColor !important;
}
[data-testid="stChatInputSubmitButton"]:disabled,
:is([data-testid="stChatInput"], .stChatInput) button[type="submit"]:disabled {
    background: #e8e1f9 !important;
    color: #514477 !important;
    border-color: #bcb1d4 !important;
    opacity: 1 !important;
}
[data-testid="stChatInputSubmitButton"]:disabled svg,
:is([data-testid="stChatInput"], .stChatInput) button[type="submit"]:disabled svg {
    color: #514477 !important;
}

</style>
""", unsafe_allow_html=True)

# -------------------------- Helpers: Yahoo ---------------------------------
def safe_float(value: Any) -> Optional[float]:
    try:
        if value is None or pd.isna(value):
            return None
        number = float(value)
        if not math.isfinite(number):
            return None
        return number
    except (TypeError, ValueError):
        return None


def norm_label(value: Any) -> str:
    return re.sub(r"[^a-z0-9]", "", str(value).lower())


def as_timestamp(value: Any) -> Optional[pd.Timestamp]:
    try:
        result = pd.Timestamp(value)
        if pd.isna(result):
            return None
        if result.tzinfo is not None:
            result = result.tz_localize(None)
        return result
    except Exception:
        return None


def find_statement_row(df: pd.DataFrame, aliases: list[str]) -> Optional[Any]:
    if not isinstance(df, pd.DataFrame) or df.empty:
        return None
    idx_norm = {idx: norm_label(idx) for idx in df.index}
    # Prefer exact matches to avoid selecting a related but different line item.
    for alias in aliases:
        target = norm_label(alias)
        for idx, current in idx_norm.items():
            if current == target:
                return idx
    # Do not use partial matches: related line items may have different meanings.
    return None


def statement_value(df: pd.DataFrame, aliases: list[str], period: pd.Timestamp) -> Optional[float]:
    if not isinstance(df, pd.DataFrame) or df.empty:
        return None
    row = find_statement_row(df, aliases)
    if row is None:
        return None
    candidates = []
    for col in df.columns:
        stamp = as_timestamp(col)
        if stamp is not None:
            candidates.append((col, stamp))
    if not candidates:
        return None
    exact = [col for col, stamp in candidates if stamp == period]
    if len(exact) != 1:
        return None
    col = exact[0]
    try:
        return safe_float(df.loc[row, col])
    except Exception:
        return None


def statement_periods(income: pd.DataFrame, balance: pd.DataFrame, cashflow: pd.DataFrame) -> list[pd.Timestamp]:
    source = income if isinstance(income, pd.DataFrame) and not income.empty else balance
    if (not isinstance(source, pd.DataFrame) or source.empty) and isinstance(cashflow, pd.DataFrame):
        source = cashflow
    if not isinstance(source, pd.DataFrame) or source.empty:
        return []
    periods = []
    for col in source.columns:
        stamp = as_timestamp(col)
        if stamp is not None:
            periods.append(stamp)
    # Deduplicate dates and sort oldest-to-newest.
    return sorted(set(periods))


METRICS = {
    "revenue": ["Total Revenue", "Operating Revenue", "Revenue"],
    "gross_profit": ["Gross Profit"],
    "cost_of_revenue": ["Cost Of Revenue", "Cost of Revenue"],
    "operating_income": ["Operating Income", "Operating Income Loss"],
    "ebit": ["EBIT", "Ebit"],
    "net_income": ["Net Income", "Net Income Common Stockholders", "Net Income From Continuing Operations"],
    "current_assets": ["Current Assets"],
    "current_liabilities": ["Current Liabilities"],
    "inventory": ["Inventory", "Inventories"],
    "receivables": ["Accounts Receivable", "Receivables", "Net Receivables"],
    "total_assets": ["Total Assets"],
    "total_equity": ["Stockholders Equity", "Total Stockholder Equity", "Total Equity Gross Minority Interest", "Total Equity"],
    "total_liabilities": ["Total Liabilities Net Minority Interest", "Total Liabilities", "Total Liabilities And Minority Interest"],
    "total_debt": ["Total Debt"],
    "long_term_debt": ["Long Term Debt", "Long Term Debt And Capital Lease Obligation"],
    "current_debt": ["Current Debt", "Current Debt And Capital Lease Obligation"],
    "retained_earnings": ["Retained Earnings"],
    "ppe": ["Net PPE", "Property Plant Equipment Net", "Property Plant And Equipment"],
    "depreciation": ["Depreciation And Amortization", "Depreciation Amortization Depletion"],
    "sga": ["Selling General And Administration", "Selling General Administrative", "Selling And Marketing Expense", "Selling General And Administrative Expense"],
    "operating_cash_flow": ["Operating Cash Flow", "Cash Flow From Continuing Operating Activities", "Total Cash From Operating Activities"],
    "capital_expenditure": ["Capital Expenditure", "Capital Expenditures"],
    "interest_expense": ["Interest Expense", "Interest Expense Non Operating"],
    "short_term_investments": ["Other Short Term Investments", "Short Term Investments", "Trading Securities"],
}


def build_financial_history(income: pd.DataFrame, balance: pd.DataFrame, cashflow: pd.DataFrame) -> pd.DataFrame:
    periods = statement_periods(income, balance, cashflow)
    rows = []
    for period in periods:
        record: dict[str, Any] = {"Period": period}
        for key, aliases in METRICS.items():
            source = income if key in {"revenue", "gross_profit", "cost_of_revenue", "operating_income", "ebit", "net_income", "depreciation", "sga", "interest_expense"} else balance
            if key in {"operating_cash_flow", "capital_expenditure"}:
                source = cashflow
            value = statement_value(source, aliases, period)
            if key == "depreciation" and value is None:
                value = statement_value(cashflow, aliases, period)
            record[key] = value
        # Gross profit can be derived from revenue less cost of revenue only when Yahoo lacks a gross-profit row.
        if record["gross_profit"] is None and record["revenue"] is not None and record["cost_of_revenue"] is not None:
            record["gross_profit"] = record["revenue"] - record["cost_of_revenue"]
        # If Yahoo omits Total Debt, derive it only when both current and long-term debt are available.
        if record["total_debt"] is None and record["current_debt"] is not None and record["long_term_debt"] is not None:
            record["total_debt"] = record["current_debt"] + record["long_term_debt"]
        # Operating income can sometimes be reported as EBIT; preserve the source metric if available.
        if record["operating_income"] is None:
            record["operating_income"] = record["ebit"]
        rows.append(record)
    history = pd.DataFrame(rows)
    if not history.empty:
        history = history.sort_values("Period").reset_index(drop=True)
    return history


def add_ratios(history: pd.DataFrame) -> pd.DataFrame:
    if history.empty:
        return history
    out = history.copy()
    numeric_keys = list(METRICS.keys())
    for key in numeric_keys:
        if key not in out:
            out[key] = np.nan
    for key in numeric_keys:
        out[key] = pd.to_numeric(out[key], errors="coerce")
    annual_gap = pd.to_datetime(out["Period"]).diff().dt.days.between(330, 400)
    for key in ("revenue", "net_income", "receivables"):
        prior = out[key].shift(1)
        out[f"{key}_growth"] = ((out[key] / prior - 1) * 100).where(annual_gap & (prior > 0))
    out["gross_margin"] = (out["gross_profit"] / out["revenue"] * 100).where(out["revenue"] > 0)
    out["operating_margin"] = (out["operating_income"] / out["revenue"] * 100).where(out["revenue"] > 0)
    out["net_margin"] = (out["net_income"] / out["revenue"] * 100).where(out["revenue"] > 0)
    out["current_ratio"] = (out["current_assets"] / out["current_liabilities"]).where((out["current_liabilities"] > 0) & (out["current_assets"] >= 0))
    out["quick_ratio"] = np.where(
        out["current_assets"].notna() & out["inventory"].notna() & out["current_liabilities"].notna() & (out["current_liabilities"] > 0) & (out["inventory"] >= 0) & (out["current_assets"] >= out["inventory"]),
        (out["current_assets"] - out["inventory"]) / out["current_liabilities"],
        np.nan,
    )
    out["debt_to_equity"] = out["total_debt"] / out["total_equity"]
    out["debt_to_assets"] = out["total_debt"] / out["total_assets"]
    out["return_on_assets"] = out["net_income"] / out["total_assets"] * 100
    out["return_on_equity"] = out["net_income"] / out["total_equity"] * 100
    out["ocf_to_net_income"] = out["operating_cash_flow"] / out["net_income"]
    out["interest_coverage"] = out["operating_income"] / out["interest_expense"].abs().replace(0, np.nan)
    out["receivables_growth_gap"] = out["receivables_growth"] - out["revenue_growth"]
    out["ocf_to_net_income"] = out["ocf_to_net_income"].where(out["net_income"] > 0)
    out["debt_to_equity"] = out["debt_to_equity"].where((out["total_equity"] > 0) & (out["total_debt"] >= 0))
    out["debt_to_assets"] = out["debt_to_assets"].where((out["total_assets"] > 0) & (out["total_debt"] >= 0))
    out["return_on_equity"] = out["return_on_equity"].where(out["total_equity"] > 0)
    return out.replace([np.inf, -np.inf], np.nan)


def beneish_m_score(history: pd.DataFrame) -> tuple[Optional[float], dict[str, Optional[float]], str]:
    """Strict 8-variable Beneish M-score. Returns unavailable if required inputs are missing."""
    if len(history) < 2:
        return None, {}, "At least two comparable annual periods are required."
    prev = history.iloc[-2]
    curr = history.iloc[-1]
    if not 330 <= (pd.Timestamp(curr["Period"]) - pd.Timestamp(prev["Period"])).days <= 400:
        return None, {}, "Two consecutive comparable annual periods are required."

    def val(row, key):
        return safe_float(row.get(key))

    s0, s1 = val(prev, "revenue"), val(curr, "revenue")
    ar0, ar1 = val(prev, "receivables"), val(curr, "receivables")
    gp0, gp1 = val(prev, "gross_profit"), val(curr, "gross_profit")
    ca0, ca1 = val(prev, "current_assets"), val(curr, "current_assets")
    ppe0, ppe1 = val(prev, "ppe"), val(curr, "ppe")
    sec0, sec1 = val(prev, "short_term_investments"), val(curr, "short_term_investments")
    ta0, ta1 = val(prev, "total_assets"), val(curr, "total_assets")
    dep0, dep1 = val(prev, "depreciation"), val(curr, "depreciation")
    sga0, sga1 = val(prev, "sga"), val(curr, "sga")
    cl0, cl1 = val(prev, "current_liabilities"), val(curr, "current_liabilities")
    ltd0, ltd1 = val(prev, "long_term_debt"), val(curr, "long_term_debt")
    ni1, ocf1 = val(curr, "net_income"), val(curr, "operating_cash_flow")

    required = {
        "Revenue (two periods)": (s0, s1),
        "Receivables (two periods)": (ar0, ar1),
        "Gross profit (two periods)": (gp0, gp1),
        "Current assets (two periods)": (ca0, ca1),
        "Net PPE (two periods)": (ppe0, ppe1),
        "Short-term investments/securities (two periods)": (sec0, sec1),
        "Total assets (two periods)": (ta0, ta1),
        "Depreciation and amortisation (two periods)": (dep0, dep1),
        "SG&A (two periods)": (sga0, sga1),
        "Current liabilities (two periods)": (cl0, cl1),
        "Long-term debt (two periods)": (ltd0, ltd1),
        "Current net income and operating cash flow": (ni1, ocf1),
    }
    missing = [name for name, vals in required.items() if any(v is None for v in vals)]
    if missing:
        return None, {}, "Yahoo Finance did not provide all inputs required for a defensible 8-variable calculation: " + "; ".join(missing)
    if min(s0, s1, ta0, ta1, gp0, gp1, ar0, dep1, sga0, cl0 + ltd0) <= 0:
        return None, {}, "One or more required denominators are zero or negative."
    gm0, gm1 = gp0 / s0, gp1 / s1
    if gm0 == 0 or gm1 == 0 or (dep0 + ppe0) == 0 or (dep1 + ppe1) == 0:
        return None, {}, "A required Beneish denominator equals zero."

    dsri = (ar1 / s1) / (ar0 / s0)
    gmi = gm0 / gm1
    aqi0 = 1 - ((ca0 + ppe0 + sec0) / ta0)
    aqi1 = 1 - ((ca1 + ppe1 + sec1) / ta1)
    if abs(aqi0) < 1e-12:
        return None, {}, "AQI denominator is zero."
    aqi = aqi1 / aqi0
    sgi = s1 / s0
    depi = (dep0 / (dep0 + ppe0)) / (dep1 / (dep1 + ppe1))
    sgai = (sga1 / s1) / (sga0 / s0)
    lvgi = ((cl1 + ltd1) / ta1) / ((cl0 + ltd0) / ta0)
    tata = (ni1 - ocf1) / ta1
    components = {"DSRI": dsri, "GMI": gmi, "AQI": aqi, "SGI": sgi, "DEPI": depi, "SGAI": sgai, "LVGI": lvgi, "TATA": tata}
    score = (-4.84 + 0.920 * dsri + 0.528 * gmi + 0.404 * aqi + 0.892 * sgi + 0.115 * depi - 0.172 * sgai + 4.679 * tata - 0.327 * lvgi)
    if not math.isfinite(score) or not all(math.isfinite(v) for v in components.values()):
        return None, {}, "One or more Beneish indices are not finite."
    return score, components, "Calculated using eight Beneish indices from two adjacent annual periods. Verify input mapping against reports."


def altman_z_double_prime(history: pd.DataFrame) -> tuple[Optional[float], str]:
    """Z'' non-manufacturing screening proxy; not a universal model for every listed company."""
    if history.empty:
        return None, "No annual statements available."
    r = history.iloc[-1]
    ca, cl = safe_float(r.get("current_assets")), safe_float(r.get("current_liabilities"))
    ta, re_ = safe_float(r.get("total_assets")), safe_float(r.get("retained_earnings"))
    ebit, equity = safe_float(r.get("ebit")), safe_float(r.get("total_equity"))
    liabilities = safe_float(r.get("total_liabilities"))
    if None in (ca, cl, ta, re_, ebit, equity, liabilities) or ta <= 0 or liabilities <= 0:
        return None, "Required working-capital, retained-earnings, EBIT, equity, total-assets and liabilities data are incomplete."
    z = 6.56 * ((ca - cl) / ta) + 3.26 * (re_ / ta) + 6.72 * (ebit / ta) + 1.05 * (equity / liabilities)
    return z, "Z'' non-manufacturing variant used as a cautious screening reference; software/service-company suitability should be reviewed."


def make_red_flags(history: pd.DataFrame, beneish: Optional[float], altman: Optional[float]) -> list[dict[str, str]]:
    flags: list[dict[str, str]] = []
    if history.empty:
        return flags
    r = history.iloc[-1]
    gap = safe_float(r.get("receivables_growth_gap"))
    ocfni = safe_float(r.get("ocf_to_net_income"))
    current = safe_float(r.get("current_ratio"))
    dte = safe_float(r.get("debt_to_equity"))
    if gap is not None and gap > 10:
        flags.append({"level": "Review", "title": "Receivables growing materially faster than revenue", "evidence": f"Receivables growth exceeds revenue growth by {gap:.1f} percentage points.", "followup": "Review receivables ageing, customer concentration, credit terms and revenue-recognition disclosures."})
    if ocfni is not None and ocfni < 0.8:
        flags.append({"level": "Review", "title": "Operating cash flow is weak relative to net income", "evidence": f"Operating cash flow / net income is {ocfni:.2f}x (screening threshold: below 0.80x).", "followup": "Review working-capital movements, receivables, contract assets and cash conversion over several periods."})
    if current is not None and current < 1.0:
        flags.append({"level": "Review", "title": "Current ratio below 1.0x", "evidence": f"Current ratio is {current:.2f}x.", "followup": "Review short-term liquidity, maturity profile, available cash and committed credit lines."})
    if dte is not None and dte > 2.0:
        flags.append({"level": "Review", "title": "High debt relative to equity", "evidence": f"Debt-to-equity is {dte:.2f}x (screening threshold: above 2.0x).", "followup": "Review borrowing terms, interest costs, refinancing risk and off-balance-sheet obligations."})
    if beneish is not None and beneish > -1.78:
        flags.append({"level": "Priority review", "title": "Beneish M-Score above conventional screening threshold", "evidence": f"Calculated M-Score is {beneish:.2f}; conventional threshold is greater than -1.78.", "followup": "Inspect the eight underlying indices and verify source figures; this model is a screening signal, not proof of manipulation."})
    if altman is not None and altman < 1.1:
        flags.append({"level": "Priority review", "title": "Altman Z'' distress-zone screening result", "evidence": f"Calculated Z'' is {altman:.2f}; conventional distress reference is below 1.10.", "followup": "Review liquidity, leverage, profitability, retained earnings and the suitability of this model for the company's sector."})
    return flags


def resolve_company(query: str, exchange: str) -> list[dict[str, Any]]:
    query = query.strip()
    if not query:
        return []
    suffix = ".NS" if exchange == "NSE" else ".BO"
    if query.upper().endswith((".NS", ".BO")):
        return [{"symbol": query.upper(), "shortname": query.upper(), "longname": query.upper(), "exchange": exchange}]
    search = yf.Search(query, max_results=25, news_count=0, include_cb=False, timeout=20, raise_errors=True)
    quotes = getattr(search, "quotes", []) or []
    candidates = []
    for item in quotes:
        symbol = str(item.get("symbol", "")).upper()
        quote_type = str(item.get("quoteType", "EQUITY")).upper()
        if symbol.endswith(suffix) and quote_type in {"EQUITY", "ETF", ""}:
            candidates.append(item)
    # If Yahoo search does not return a suffixed result, test a direct Yahoo symbol.
    direct_symbol = query.upper().replace(" ", "") + suffix
    if not any(x.get("symbol", "").upper() == direct_symbol for x in candidates):
        try:
            hist = yf.Ticker(direct_symbol).history(period="5d", auto_adjust=False)
            if hist is not None and not hist.empty:
                candidates.append({"symbol": direct_symbol, "shortname": direct_symbol, "longname": query, "exchange": exchange, "quoteType": "EQUITY"})
        except Exception:
            pass
    # Dedupe by symbol.
    unique = {}
    for item in candidates:
        unique[str(item.get("symbol", "")).upper()] = item
    return list(unique.values())


def load_company_directory() -> pd.DataFrame:
    """Load the curated NSE/BSE quick-pick directory shipped with the app."""
    directory_path = APP_DIR / "company_directory.csv"
    if not directory_path.exists():
        return pd.DataFrame(columns=["company", "sector", "nse_symbol", "bse_code"])
    directory = pd.read_csv(
        directory_path,
        dtype={"nse_symbol": "string", "bse_code": "string"},
    ).fillna("")
    return directory.sort_values("company", key=lambda col: col.str.casefold()).reset_index(drop=True)


def yahoo_symbol_from_directory(row: pd.Series, exchange: str) -> str:
    """Convert an NSE symbol or BSE scrip code to a Yahoo Finance symbol."""
    if exchange == "NSE":
        base = str(row.get("nse_symbol", "")).strip().upper()
        if not base:
            raise ValueError("No NSE symbol is recorded for this company.")
        return base if base.endswith(".NS") else f"{base}.NS"
    code = str(row.get("bse_code", "")).strip()
    if not code:
        raise ValueError("No BSE scrip code is recorded for this company.")
    return code if code.upper().endswith(".BO") else f"{code}.BO"


def fetch_yahoo_data(symbol: str) -> dict[str, Any]:
    ticker = yf.Ticker(symbol)
    errors = []
    data: dict[str, Any] = {"symbol": symbol, "info": {}, "history": pd.DataFrame(), "income": pd.DataFrame(), "balance": pd.DataFrame(), "cashflow": pd.DataFrame(), "news": []}
    for key, attr in [("income", "income_stmt"), ("balance", "balance_sheet"), ("cashflow", "cash_flow")]:
        try:
            value = getattr(ticker, attr)
            data[key] = value if isinstance(value, pd.DataFrame) else pd.DataFrame()
        except Exception as exc:
            errors.append(f"{attr}: {exc}")
    try:
        data["history"] = ticker.history(period="1y", auto_adjust=True)
    except Exception as exc:
        errors.append(f"price history: {exc}")
    try:
        data["info"] = ticker.info or {}
    except Exception as exc:
        errors.append(f"company profile: {exc}")
    try:
        data["news"] = ticker.news or []
    except Exception as exc:
        data["news"] = []
        errors.append(f"news: {exc}")
    data["errors"] = errors
    data["retrieved_at"] = datetime.now(timezone.utc).isoformat()
    return data


def display_amount(value: Any, currency: str = "") -> str:
    number = safe_float(value)
    if number is None:
        return "—"
    abs_n = abs(number)
    if abs_n >= 1_000_000_000_000:
        text = f"{number / 1_000_000_000_000:,.2f}T"
    elif abs_n >= 1_000_000_000:
        text = f"{number / 1_000_000_000:,.2f}B"
    elif abs_n >= 1_000_000:
        text = f"{number / 1_000_000:,.2f}M"
    else:
        text = f"{number:,.2f}"
    return f"{currency} {text}".strip()


def latest_metrics_text(history: pd.DataFrame, info: dict[str, Any], flags: list[dict[str, str]], beneish: Optional[float], altman: Optional[float]) -> str:
    if history.empty:
        return "No annual financial statement data was available from Yahoo Finance."
    latest = history.iloc[-1]
    context_fields = [
        "revenue", "gross_profit", "operating_income", "net_income",
        "current_assets", "current_liabilities", "inventory", "receivables",
        "total_assets", "total_equity", "total_liabilities", "total_debt",
        "retained_earnings", "operating_cash_flow", "revenue_growth",
        "net_income_growth", "receivables_growth", "receivables_growth_gap",
        "gross_margin", "operating_margin", "net_margin", "current_ratio",
        "quick_ratio", "debt_to_equity", "debt_to_assets", "ocf_to_net_income"
    ]
    periods = []
    for _, row in history.tail(5).iterrows():
        item = {"period": str(row["Period"].date())}
        for field in context_fields:
            value = safe_float(row.get(field))
            item[field] = value
        periods.append(item)
    data = {
        "ticker": info.get("symbol"),
        "company": info.get("longName") or info.get("shortName"),
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "currency": info.get("financialCurrency"),
        "annual_history_available_from_yahoo_finance": periods,
        "latest_period": str(latest["Period"].date()),
        "beneish_m_score": beneish,
        "altman_z_double_prime": altman,
        "screening_flags": flags,
        "data_caveat": "Yahoo Finance line items and coverage may be incomplete or inconsistent; the snapshot is not an audited filing."
    }
    return json.dumps(data, indent=2, default=str)

def template_investigation(flags):
    lines = ["**Non-AI fallback — rules-based investigation checklist**"]
    if flags:
        for flag in flags:
            lines.append(f"- **{flag['title']}**: {flag['evidence']} Next check: {flag['followup']}")
    else:
        lines.append("No active rule-based alerts; missing inputs may prevent detection. Review audited statements and notes.")
    lines.append("This checklist does not interpret your individual question or establish fraud.")
    return "\n\n".join(lines)

# FinScope Financial Integrity Early-Warning Score (FIEWS), v1.
# Each tuple: category, label, input, weight points, direction, healthy boundary, review boundary, unit.
SCORE_RULES = [
    ("Liquidity", "Current ratio", "current_ratio", 10, "high", 1.5, 1.0, "x"),
    ("Liquidity", "Quick ratio", "quick_ratio", 10, "high", 1.0, 0.7, "x"),
    ("Solvency", "Debt / equity", "debt_to_equity", 15, "low", 1.0, 2.0, "x"),
    ("Solvency", "Interest coverage", "interest_coverage", 15, "high", 3.0, 1.5, "x"),
    ("Profitability", "Net profit margin", "net_margin", 10, "high", 5.0, 0.0, "%"),
    ("Earnings quality", "Operating cash flow / net income", "ocf_to_net_income", 15, "high", 1.0, 0.8, "x"),
    ("Earnings quality", "Receivables growth gap", "receivables_growth_gap", 10, "low", 0.0, 10.0, " pp"),
    ("Forensic & distress", "Beneish M-Score", "beneish", 7.5, "low", -1.78, -1.78, ""),
    ("Forensic & distress", "Altman Z''", "altman", 7.5, "high", 2.6, 1.1, ""),
]

def grade_value(value, direction, good, bad):
    v = safe_float(value)
    if v is None: return None
    if direction == "high": return 100 if v >= good else 0 if v < bad else 50
    return 100 if v <= good else 0 if v > bad else 50

def benchmark_text(direction, good, bad, unit):
    fmt = lambda v: f"{v:g}{unit}"
    return (f"Green ≥ {fmt(good)}; red < {fmt(bad)}" if direction == "high" else f"Green ≤ {fmt(good)}; red > {fmt(bad)}")

def calculate_fiews(latest, beneish, altman, suitable=True):
    rows = []
    for category, label, key, weight, direction, good, bad, unit in SCORE_RULES:
        raw = beneish if key == "beneish" else altman if key == "altman" else latest.get(key)
        value = safe_float(raw) if suitable else None
        grade = grade_value(value, direction, good, bad)
        reason = "" if grade is not None else ("Sector not assessed" if not suitable else "Missing or unsuitable input")
        # Negative equity is itself a solvency warning, not a favorable negative debt/equity ratio.
        equity = safe_float(latest.get("total_equity"))
        if suitable and key == "debt_to_equity" and equity is not None and equity <= 0:
            grade, reason = 0, "Non-positive equity; debt/equity not meaningful"
        rows.append(dict(category=category, metric=label, key=key, weight=weight, value=value, unit=unit,
                         benchmark=benchmark_text(direction,good,bad,unit), grade=grade,
                         points=None if grade is None else weight*grade/100, note=reason))
    covered = sum(r["weight"] for r in rows if r["grade"] is not None)
    earned = sum(r["points"] for r in rows if r["points"] is not None)
    pillars = {r["category"] for r in rows if r["grade"] is not None}
    score = earned / covered * 100 if covered >= 80 and len(pillars) == 5 else None
    # A missing input is not a pass or failure; report possible full-weight range.
    level = "Insufficient evidence" if score is None else "Priority review" if score < 50 else "Targeted review" if score < 75 else "Routine monitoring"
    return dict(score=score, coverage=covered, lower=earned, upper=earned+100-covered, level=level, rows=rows)

def colored_value(label, display, grade, detail=""):
    color, bg, status = {100:("#17633e","#e4f3e9","Favorable"),50:("#855608","#fff0da","Monitor"),0:("#a52d40","#fbe5e8","Review"),None:("#5e5b75","#eeedf6","Not assessed")}[grade]
    st.markdown(f'<div style="background:{bg};border:1px solid {color}25;border-radius:16px;padding:15px;min-height:125px;margin-bottom:6px"><div style="color:#4e4d63;font-size:.85rem">{escape(label)}</div><div style="font-size:1.65rem;font-weight:750;color:{color}">{escape(display)}</div><div style="color:{color};font-size:.8rem;font-weight:650">{status}</div><div style="font-size:.72rem;color:#55536a">{escape(detail)}</div></div>', unsafe_allow_html=True)

def score_panel(result):
    score, coverage = result["score"], result["coverage"]
    grade = None if score is None else 0 if score < 50 else 50 if score < 75 else 100
    color, bg = {100:("#17633e","#e4f3e9"),50:("#855608","#fff0da"),0:("#a52d40","#fbe5e8"),None:("#5e5b75","#eeedf6")}[grade]
    number = "<span style='font-size:.55em;letter-spacing:-.025em'>Not calculated</span>" if score is None else f"{score:.1f}<span class='score-denominator'> / 100</span>"
    status = result["level"] + (" · provisional" if score is not None and coverage < 100 else "")
    st.markdown(f"""<div class="score-hero"><div class="score-kicker">FinScope signature metric · FIEWS</div>
    <div class="score-title">Financial Integrity Early-Warning Score</div>
    <div class="score-layout"><div class="score-main"><div class="score-number" style="color:{color}">{number}</div>
    <div class="score-status" style="background:{bg};color:{color}">{escape(status)}</div></div>
    <div class="score-evidence"><b>Evidence coverage: {coverage:g}% of total weight</b>
    <div class="score-track" role="progressbar" aria-label="Evidence coverage" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{coverage:g}"><span style="width:{coverage:g}%;background:#8170bb"></span></div>
    Possible full-weight range: <b>{result['lower']:.1f}–{result['upper']:.1f}</b><br>Higher score = more favorable screening result.
    <div class="score-scale"><span style="background:#fbe5e8;color:#a52d40">0–&lt;50 · Priority</span><span style="background:#fff0da;color:#855608">50–&lt;75 · Targeted</span><span style="background:#e4f3e9;color:#17633e">75–100 · Routine</span></div></div></div>
    <div class="score-note">Original academic screening framework, not a fraud probability or validated industry benchmark. Any red signal merits review.</div></div>""", unsafe_allow_html=True)
    if coverage < 100:
        st.warning("Missing evidence: interpret with caution. Score withheld below 80% coverage or if any pillar has no assessed input.")

def news_records(items):
    records=[]
    for item in items or []:
        if not isinstance(item,dict): continue
        c=item.get("content") or item
        if not isinstance(c,dict): continue
        title=c.get("title") or item.get("title")
        if not title: continue
        provider=c.get("provider") or {}
        publisher=provider.get("displayName") if isinstance(provider,dict) else None
        link=None
        for field in ("canonicalUrl","clickThroughUrl","link"):
            val=c.get(field) or item.get(field)
            if isinstance(val,dict): val=val.get("url")
            if isinstance(val,str) and urlparse(val).scheme in ("http","https") and urlparse(val).netloc:
                link=val; break
        date=c.get("pubDate") or item.get("providerPublishTime")
        try: stamp=pd.to_datetime(date,unit="s",utc=True) if isinstance(date,(int,float)) else pd.to_datetime(date,utc=True)
        except Exception: stamp=None
        if stamp is None or pd.isna(stamp): stamp=None
        records.append(dict(title=str(title),publisher=str(publisher or c.get("publisher") or "Publisher unavailable"),link=link,date=stamp,summary=str(c.get("summary") or "")))
    seen=set(); out=[]
    for r in sorted(records,key=lambda r:r["date"] if r["date"] is not None else pd.Timestamp("1900-01-01",tz="UTC"),reverse=True):
        k=r["title"].strip().casefold()
        if k not in seen: seen.add(k);out.append(r)
    return out

def render_news(items):
    records=news_records(items)
    if not records: st.info("Yahoo Finance returned no company news. Try refreshing or consult exchange announcements.")
    for item in records:
        with st.container(border=True):
            st.subheader(item["title"])
            date=item["date"].tz_convert("Asia/Kolkata").strftime("%d %b %Y, %H:%M IST") if item["date"] is not None else "Publication date unavailable"
            st.caption(f"{item['publisher']} · {date}")
            if item["summary"]: st.write(item["summary"])
            if item["link"]: st.link_button("Read original article ↗",item["link"])

def evidence_zip(data, history, result, flags, beneish, altman, beneish_components, symbol):
    buf=io.BytesIO()
    with zipfile.ZipFile(buf,"w",zipfile.ZIP_DEFLATED) as z:
        for name in ("income","balance","cashflow","history"):
            z.writestr(name+"_source.csv",data.get(name,pd.DataFrame()).to_csv())
        z.writestr("financial_indicators.csv",history.to_csv(index=False))
        z.writestr("fiews_calculations.csv",pd.DataFrame(result["rows"]).to_csv(index=False))
        z.writestr("screening_flags.csv",pd.DataFrame(flags,columns=["level","title","evidence","followup"]).to_csv(index=False))
        z.writestr("news.csv",pd.DataFrame(news_records(data.get("news"))).to_csv(index=False))
        meta=dict(symbol=symbol,source="Yahoo Finance via yfinance",retrieved_at=data.get("retrieved_at"),financial_currency=data.get("info",{}).get("financialCurrency"),trading_currency=data.get("info",{}).get("currency"),period=str(history.iloc[-1]["Period"]),fiews={k:v for k,v in result.items() if k!="rows"},beneish=beneish,altman=altman,beneish_components=beneish_components,errors=data.get("errors"))
        z.writestr("metadata.json",json.dumps(meta,indent=2,default=str))
        z.writestr("score_methodology.txt", "FIEWS v1: green=100, amber=50, red=0; weighted points=weight*grade/100. Score=100*earned/covered weight; require >=80% coverage and all five pillars. Bounds=earned to earned+missing weight. Prototype only. See fiews_calculations.csv. Ratios: current assets/current liabilities; (current assets-inventory)/current liabilities; total debt/equity; operating income/absolute interest expense; net income/revenue*100; operating cash flow/net income (positive net income only); receivables growth minus revenue growth (consecutive annual periods only). See app.py for Beneish and Altman formulas.")
    return buf.getvalue()

# -------------------------- App configuration ------------------------------
# The API key is read from the local .env file or Streamlit deployment secrets.
api_key = os.getenv("GEMINI_API_KEY", "").strip()
if api_key.startswith("PASTE_YOUR_") or api_key in {"your_actual_google_gemini_api_key", "YOUR_API_KEY", "your_key_here"}:
    api_key = ""
if not api_key:
    try:
        api_key = str(st.secrets.get("GEMINI_API_KEY", "")).strip()
    except Exception:
        api_key = ""

# Safe API diagnostics: never render raw exception text or credentials.
def gemini_error(exc):
    raw = getattr(exc, "code", None) or getattr(exc, "status_code", None)
    try:
        code = int(raw)
    except (ValueError, TypeError):
        code = None
    labels = {400: "Invalid API request or key", 401: "Authentication failed", 402: "Billing or credits required", 403: "Permission denied or restricted key", 404: "Model unavailable for this project", 408: "Request timed out", 429: "Quota or rate limit reached", 500: "Google server error", 502: "Gateway error", 503: "Google service temporarily unavailable", 504: "Gateway timeout"}
    if code in labels:
        return code, f"HTTP {code}: {labels[code]}"
    if isinstance(exc, ImportError):
        return None, "Gemini SDK missing; run run_app.bat again"
    if isinstance(exc, TimeoutError) or "timeout" in type(exc).__name__.lower():
        return None, "Network request timed out"
    return None, "Request failed (" + type(exc).__name__ + "); check connectivity or SDK installation"


def gemini_generate(key, prompt):
    if not key:
        return None, None, "No Gemini API key configured"
    try:
        from google import genai
        client = genai.Client(api_key=key, vertexai=False)
    except Exception as exc:
        return None, None, gemini_error(exc)[1]
    attempts = []
    # Only try the configured model and one documented, lower-cost text model.
    for model in dict.fromkeys([GEMINI_MODEL, "gemini-3.5-flash-lite"]):
        try:
            response = client.models.generate_content(model=model, contents=prompt)
            text = (response.text or "").strip()
            if text:
                return text, model, ""
            attempts.append(model + ": no text returned")
            break
        except Exception as exc:
            code, detail = gemini_error(exc)
            # Do not retry authentication, billing or invalid request errors.
            attempts.append(("Configured model" if model == GEMINI_MODEL else "Flash-Lite") + ": " + detail)
            if code not in {404, 429, 500, 502, 503, 504}:
                break
    return None, None, "; ".join(attempts)


company_directory = load_company_directory()

# --------------------------- Market ticker ---------------------------------
# A small watchlist keeps Yahoo requests bounded. The selected NSE/BSE listing
# is added when it is not already in the tape. No synthetic prices are used.
MARKET_WATCHLIST = ("TCS.NS", "INFY.NS", "HCLTECH.NS", "RELIANCE.NS",
                    "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "BHARTIARTL.NS",
                    "ITC.NS", "LT.NS", "MARUTI.NS", "SUNPHARMA.NS")


def market_quotes_from_history(frame, symbols, retrieved_at):
    """Use the latest two valid, distinct trading-day Close observations."""
    records = {}
    if not isinstance(frame, pd.DataFrame) or frame.empty:
        return records
    for symbol in symbols:
        try:
            if isinstance(frame.columns, pd.MultiIndex):
                # yfinance normally returns (ticker, field) with group_by=ticker.
                if (symbol, "Close") in frame.columns:
                    prices = frame[(symbol, "Close")]
                elif ("Close", symbol) in frame.columns:
                    prices = frame[("Close", symbol)]
                else:
                    continue
            elif len(symbols) == 1 and "Close" in frame.columns:
                prices = frame["Close"]
            else:
                continue
            prices = pd.to_numeric(prices, errors="coerce")
            prices = prices[prices.notna() & np.isfinite(prices) & (prices > 0)]
            prices = prices[~prices.index.duplicated(keep="last")].sort_index()
            if prices.empty:
                continue
            close = float(prices.iloc[-1])
            prev = float(prices.iloc[-2]) if len(prices) >= 2 else None
            change = ((close - prev) / prev * 100) if prev is not None else None
            if change is not None and not math.isfinite(change):
                change = None
            records[symbol] = {"symbol": symbol, "price": close, "change": change,
                               "date": pd.Timestamp(prices.index[-1]).strftime("%d %b %Y"),
                               "retrieved_at": retrieved_at}
        except (KeyError, TypeError, ValueError, IndexError, AttributeError):
            continue
    return records


@st.cache_data(ttl=300, show_spinner=False, max_entries=64)
def fetch_market_quotes(symbols):
    try:
        frame = yf.download(list(symbols), period="5d", interval="1d", auto_adjust=False,
                            group_by="ticker", threads=4, progress=False, timeout=6)
        retrieved = datetime.now(timezone.utc).isoformat()
        return market_quotes_from_history(frame, symbols, retrieved)
    except Exception:
        return {}


def market_tape_html(records, symbols, stale_symbols=()):
    items = []
    stale_symbols = set(stale_symbols)
    for symbol in symbols:
        quote = records.get(symbol)
        if not quote:
            continue
        change = quote["change"]
        if change is None:
            direction, move = "flat", "— change N/A"
        elif change > 0:
            direction, move = "up", f"▲ +{abs(change):.2f}%"
        elif change < 0:
            direction, move = "down", f"▼ −{abs(change):.2f}%"
        else:
            direction, move = "flat", "● 0.00%"
        name = symbol.removesuffix(".NS") if symbol.endswith(".NS") else symbol
        # Indian NSE/BSE ordinary-share quotes in this watchlist are in INR.
        date = quote["date"] + (" · cached" if symbol in stale_symbols else "")
        retrieved = pd.Timestamp(quote["retrieved_at"]).tz_convert("Asia/Kolkata").strftime("%d %b %Y, %H:%M IST")
        items.append(f'<div class="market-quote" title="Yahoo Finance · {escape(symbol)} · Retrieved {escape(retrieved)}">'
                     f'<b>{escape(name)}</b><span class="market-price">₹{quote["price"]:,.2f}</span>'
                     f'<span class="market-move market-{direction}">{escape(move)}</span>'
                     f'<span class="market-date">{escape(date)}</span></div>')
    header = ('<div class="market-tape-head"><span class="market-tape-label">◈ Market ticker · NSE / BSE</span>'
              f'<span>Yahoo Finance · {len(items)}/{len(symbols)} quotes · Latest available session · May be delayed · Refresh ~5 min</span></div>')
    if not items:
        return '<div class="market-tape">'+header+'<div class="market-tape-empty">Market quotes temporarily unavailable. Research remains available.</div></div>'
    group = ''.join(items)
    # Duplicate the entire group exactly; padding is inside individual quotes.
    body = (f'<div class="market-tape-window" tabindex="0" aria-label="Market quotes; hover or focus to pause">'
                f'<div class="market-tape-track" style="--tape-duration:{max(24, len(items)*4)}s">'
                f'<div class="market-tape-group">{group}</div>'
                f'<div class="market-tape-group" aria-hidden="true">{group}</div></div></div>')
    return '<div class="market-tape">'+header+body+'</div>'


@st.fragment(run_every="5m")
def render_market_tape(selected_symbol=None):
    symbols = MARKET_WATCHLIST
    try:
        fresh = dict(fetch_market_quotes(MARKET_WATCHLIST))
        if selected_symbol and selected_symbol not in symbols and re.fullmatch(r"[A-Z0-9&_-]+\.(NS|BO)", selected_symbol):
            symbols = (selected_symbol,) + symbols
            fresh.update(fetch_market_quotes((selected_symbol,)))
        elif selected_symbol in symbols:
            symbols = (selected_symbol,) + tuple(s for s in symbols if s != selected_symbol)
        previous = st.session_state.get("market_tape_last_quotes", {})
        records = {s: fresh.get(s, previous.get(s)) for s in symbols}
        records = {s: q for s, q in records.items() if q is not None}
        st.session_state["market_tape_last_quotes"] = records
        html = market_tape_html(records, symbols, set(records) - set(fresh))
    except Exception:
        html = market_tape_html({}, symbols)
    st.markdown(html, unsafe_allow_html=True)


# --------------------------- Screen navigation -----------------------------
# Every route renders only its own content. Data and conversation remain in session state.
PAGES = {
    "overview": ("Company snapshot", "Explore the company, its financial trends and screening summary."),
    "explore": ("Explore your research", "Choose a research module to open its dedicated screen."),
    "fsa": ("Financial Statement Analysis", "Understand liquidity, profitability, solvency and earnings quality."),
    "forensic": ("Forensic & Distress Screening", "Explore transparent warning signs and model results."),
    "ai": ("AI Investigation Assistant", "Ask evidence-grounded questions about this company."),
    "score": ("Early-Warning Score", "Explore our original weighted financial integrity score and the evidence behind it."),
    "news": ("Company News", "Recent company-linked headlines supplied by Yahoo Finance, newest first."),
    "data": ("Yahoo Data & Methodology", "Inspect source statements, data coverage and analytical limitations."),
}
state = st.session_state
if "screen" not in state:
    state["screen"] = "welcome"

def go(screen):
    state["screen"] = screen

def start_research(symbol, name):
    state.update(selected_symbol=symbol, company_name_from_search=name,
                 exchange_choice="BSE" if symbol.upper().endswith(".BO") else "NSE",
                 loaded_data=None, loaded_symbol=None, company_matches=[], chat_messages=[], screen="overview")
    st.rerun()

def page_header(kicker, title, description):
    st.markdown(f'<div class="section-head"><div class="eyebrow">{escape(kicker)}</div><h1>{escape(title)}</h1><p>{escape(description)}</p></div>', unsafe_allow_html=True)

def tile(number, title, description, color):
    st.markdown(f'<div class="tile" style="background:{color}"><div class="number">{escape(number)}</div><h3>{escape(title)}</h3><p>{escape(description)}</p></div>', unsafe_allow_html=True)

def nav_button(label, route, key, primary=False):
    st.button(label, key=key, type="primary" if primary or state["screen"] == route else "secondary", use_container_width=True, on_click=go, args=(route,))

screen = state["screen"]
if screen not in {"welcome", "choose", *PAGES} or (screen in PAGES and not state.get("selected_symbol")):
    state["screen"] = screen = "choose"

with st.sidebar:
    st.markdown('<div class="nav-brand"><div class="nav-logo">F</div><div><div class="brand">FinScope.</div><div class="muted">Financial Research Studio</div></div></div>', unsafe_allow_html=True)
    st.markdown('<div class="nav-label">Workspace</div>', unsafe_allow_html=True)
    nav_button("⌂  Home", "welcome", "nav_home")
    nav_button("＋  Choose a company", "choose", "nav_choose")
    if state.get("selected_symbol"):
        name = escape(str(state.get("company_name_from_search") or state["selected_symbol"]))
        symbol = escape(str(state["selected_symbol"]))
        st.markdown(f'<div class="active-company"><div class="nav-label" style="margin:0">Active research</div><b>{name}</b><div class="company-symbol">{symbol}</div></div>', unsafe_allow_html=True)
        nav_button("▦  Company snapshot", "overview", "nav_overview")
        nav_button("↗  Explore your research", "explore", "nav_explore")
        st.markdown('<div class="nav-label">Research modules</div>', unsafe_allow_html=True)
        for route, label in [("score", "★  Early-warning score"), ("fsa", "01  Financial statement analysis"), ("forensic", "02  Forensic & distress screening"), ("ai", "03  AI investigation assistant"), ("news", "04  Company news"), ("data", "05  Yahoo data & methodology")]:
            nav_button(label, route, "nav_"+route)
    st.divider()
    st.caption("Gemini configured" if api_key else "Gemini not configured · checklist fallback available")
    st.caption("Screening signals are not findings of fraud. Verify important figures against audited filings.")

# The market tape appears before navigation on every screen.
render_market_tape(state.get("selected_symbol"))

# Route controls rendered on every screen, independent of sidebar expansion.
with st.container(key="top_navigation"):
    top = st.columns([1, 1.35, 1.35] if state.get("selected_symbol") else [1, 1.35])
    with top[0]: nav_button("⌂  Home", "welcome", "top_home")
    with top[1]: nav_button("＋  Search another company" if state.get("selected_symbol") else "Choose a company →", "choose", "top_choose")
    if state.get("selected_symbol"):
        with top[2]: nav_button("▦  Company snapshot", "overview", "top_snapshot")

if screen == "welcome":
    st.markdown("""<div class="hero"><div class="eyebrow">FinScope / NSE &amp; BSE Research</div><h1>Look beyond<br>the balance sheet.</h1><p>A financial research studio that brings company fundamentals, forensic screening and AI-assisted investigation into one thoughtful workspace. Built for regulatory financial surveillance and forensic analysts to prioritise further investigation.</p></div>""", unsafe_allow_html=True)
    a,b=st.columns([2,1])
    with a:
        st.button("Start research →", type="primary", use_container_width=True, on_click=go, args=("choose",), key="start_research")
    with b:
        if state.get("selected_symbol"):
            st.button("Resume research", use_container_width=True, on_click=go, args=("overview",), key="resume")
    st.write("")
    st.subheader("Your research journey")
    for col, spec in zip(st.columns(3), [("01 / Discover", "Find a company", "Search the curated Indian listed-company directory or enter a Yahoo ticker.", "#eee8fa"), ("02 / Understand", "Read the numbers", "Explore financial ratios, trends and forensic warning signs.", "#e2f1eb"), ("03 / Investigate", "Ask better questions", "Use the contextual Gemini assistant to plan follow-up checks.", "#f9ebdf")]):
        with col: tile(*spec)
    st.caption("MBA decision-support prototype · Secondary data from Yahoo Finance · Not a fraud determination or investment recommendation.")
    st.stop()

if screen == "choose":
    page_header("Step 01 / Discover", "Choose a company", "Find an NSE- or BSE-listed company to open its dedicated research workspace.")
    st.caption("Select by name, search Yahoo Finance or enter the exact ticker. The directory is curated, not exhaustive.")
    directory_exchange=st.radio("Exchange", ["NSE", "BSE"], horizontal=True, key="directory_exchange")
    mode=st.radio("How would you like to find a company?", ["Company directory", "Search Yahoo Finance", "Enter ticker"], horizontal=True, key="choose_mode")
    if mode == "Company directory":
        available=company_directory[company_directory["nse_symbol" if directory_exchange=="NSE" else "bse_code"].astype(str).str.strip() != ""]
        if not available.empty:
            labels={f"{row['company']} · {yahoo_symbol_from_directory(row,directory_exchange)}":row for _,row in available.iterrows()}
            with st.container(border=True):
                choice=st.selectbox("Find a company", list(labels), index=None, placeholder="Type a company name…", key="directory_choice_"+directory_exchange)
                if choice:
                    row=labels[choice]
                    st.caption(f"{row['sector']} · {yahoo_symbol_from_directory(row,directory_exchange)}")
                if st.button("Research selected company →", type="primary", disabled=not choice, use_container_width=True, key="directory_research") and choice:
                    start_research(yahoo_symbol_from_directory(labels[choice],directory_exchange),str(labels[choice]["company"]))
            with st.expander("Browse all companies in the directory"):
                st.dataframe(available, use_container_width=True, hide_index=True)
        else:
            st.warning("No directory entries are available for this exchange. Try a ticker or Yahoo search.")
    elif mode == "Search Yahoo Finance":
        with st.form("search_form"):
            query=st.text_input("Company name", placeholder="e.g. Infosys")
            submitted=st.form_submit_button("Find listings", type="primary", use_container_width=True)
        if submitted:
            state["company_matches"]=[]
            state["match_exchange"]=directory_exchange
            if query.strip():
                with st.spinner("Finding matching listings…"):
                    try:
                        state["company_matches"]=resolve_company(query,directory_exchange)
                        if not state["company_matches"]: st.warning("No matching listing found. Try the directory or exact ticker.")
                    except Exception as exc:
                        st.error(f"Yahoo search failed: {exc}. You can still try an exact ticker.")
            else: st.warning("Enter a company name.")
        matches=state.get("company_matches",[]) if state.get("match_exchange")==directory_exchange else []
        if matches:
            options={f"{m.get('longname') or m.get('shortname') or m['symbol']} · {m['symbol']}":m for m in matches}
            choice=st.selectbox("Matching listings",list(options),key="search_result")
            if st.button("Research selected company →",type="primary",use_container_width=True,key="search_research"):
                m=options[choice]; start_research(str(m["symbol"]),str(m.get("longname") or m.get("shortname") or m["symbol"]))
    else:
        with st.form("ticker_form"):
            ticker=st.text_input("Yahoo Finance ticker",placeholder="TCS.NS or 500325.BO")
            submit=st.form_submit_button("Research selected company →",type="primary",use_container_width=True)
        if submit:
            symbol=ticker.strip().upper()
            if symbol and not symbol.endswith((".NS",".BO")):
                symbol += ".NS" if directory_exchange=="NSE" else ".BO"
            if not re.fullmatch(r"[A-Z0-9&_-]+\.(NS|BO)",symbol):
                st.warning("Enter a valid NSE or BSE ticker, such as TCS.NS.")
            else: start_research(symbol,symbol)
    st.write("")
    st.caption("Popular starting points / NSE")
    for c,(name,symbol) in zip(st.columns(3),[("TCS","TCS.NS"),("Infosys","INFY.NS"),("HCLTech","HCLTECH.NS")]):
        if c.button(name+" →",key="quick_"+symbol,use_container_width=True): start_research(symbol,name)
    st.stop()

selected_symbol = st.session_state.get("selected_symbol")
if selected_symbol:
    if st.session_state.get("loaded_data") is None or st.session_state.get("loaded_symbol") != selected_symbol:
        with st.spinner(f"Retrieving financial statements and market data for {selected_symbol} from Yahoo Finance..."):
            fetched = fetch_yahoo_data(selected_symbol)
            st.session_state["loaded_data"] = fetched
            st.session_state["loaded_symbol"] = selected_symbol
    data = st.session_state["loaded_data"]
    info = data.get("info", {}) or {}
    company_name = info.get("longName") or info.get("shortName") or st.session_state.get("company_name_from_search") or selected_symbol
    currency = info.get("financialCurrency") or "Financial currency unconfirmed"
    price_currency = info.get("currency") or "Trading currency unconfirmed"
    history = add_ratios(build_financial_history(data["income"], data["balance"], data["cashflow"]))
    if history.empty and screen == "news":
        page_header("Company news / " + selected_symbol, company_name, "Company-linked headlines from Yahoo Finance")
        st.caption(f"Retrieved: {data.get('retrieved_at', 'Unavailable')} (UTC). News is not independently verified.")
        if st.button("↻  Refresh Yahoo data", key="refresh_no_financials", use_container_width=True):
            state["loaded_data"] = None
            st.rerun()
        render_news(data.get("news", []))
        st.stop()
    if history.empty:
        page_header("Data availability", company_name, f"{selected_symbol} · No annual financial statements returned")
        st.error("Yahoo Finance returned no annual financial statements. Financial ratios and models cannot be calculated.")
        for err in data.get("errors", []): st.caption(err)
        if st.button("Retry retrieval", type="primary"):
            state["loaded_data"] = None
            st.rerun()
        nav_button("Choose another company", "choose", "empty_choose")
        st.stop()

    beneish, beneish_components, beneish_note = beneish_m_score(history)
    altman, altman_note = altman_z_double_prime(history)
    sector = str(info.get("sector") or "").lower()
    industry = str(info.get("industry") or "").lower()
    financial_terms = ("financial", "bank", "insurance", "credit services", "capital markets", "asset management", "mortgage", "investment")
    suitable = bool(sector) and not any(t in sector + " " + industry for t in financial_terms)
    if not suitable:
        reason = "Model withheld: sector suitability is unconfirmed or company is a financial institution."
        beneish, beneish_components, beneish_note = None, {}, reason
        altman, altman_note = None, reason
    flags = make_red_flags(history, beneish, altman) if suitable else []
    review_priority = "Not assessed for this sector" if not suitable else "High review priority" if len(flags) >= 3 else "Elevated review priority" if len(flags) >= 1 else "No rule-based alert from available tests"
    latest = history.iloc[-1]
    result = calculate_fiews(latest, beneish, altman, suitable)
    previous = history.iloc[-2] if len(history) > 1 else None
    price_hist = data.get("history", pd.DataFrame())
    last_price = safe_float(price_hist["Close"].dropna().iloc[-1]) if isinstance(price_hist, pd.DataFrame) and not price_hist.empty and "Close" in price_hist and not price_hist["Close"].dropna().empty else None
    price_change = None
    if isinstance(price_hist, pd.DataFrame) and not price_hist.empty and "Close" in price_hist:
        close = price_hist["Close"].dropna()
        if len(close) > 1 and close.iloc[0] != 0:
            price_change = (close.iloc[-1] / close.iloc[0] - 1) * 100
    with st.container(key="research_header"):
        page_header(f"Research workspace / {selected_symbol}", company_name if screen == "overview" else PAGES[screen][0], PAGES[screen][1])
    st.caption(f"{company_name} · {selected_symbol} · {info.get('sector') or 'Sector unavailable'} · Financial period {latest['Period']:%d %b %Y} · {currency}")
    refresh_col, back_col = st.columns([1, 1.5])
    with refresh_col:
        if st.button("↻  Refresh Yahoo data", key="refresh_yahoo", use_container_width=True):
            state["loaded_data"] = None
            state["chat_messages"] = []
            st.rerun()
    with back_col:
        if screen not in {"overview", "explore"}:
            nav_button("←  Explore research modules", "explore", "back_explore")
        st.caption(f"Yahoo snapshot fetched: {data.get('retrieved_at', 'Unavailable')} (UTC). Statements update periodically; quotes may be delayed.")
    if not suitable: st.warning("Financial-sector or unconfirmed-sector company: generic benchmarks, forensic models and FIEWS are not assessed. Sector-specific review is needed.")
    if data.get("errors"):
        with st.expander("Data retrieval notes"):
            for err in data["errors"]: st.write(err)

    if screen == "overview":
        st.markdown("#### Company snapshot")
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Latest annual revenue (Yahoo units)", display_amount(latest.get("revenue"), currency))
        m2.metric("Latest annual net income (Yahoo units)", display_amount(latest.get("net_income"), currency))
        m3.metric("Latest share price", f"{price_currency} {last_price:,.2f}" if last_price is not None else "Not available")
        m4.metric("1-year share-price change", f"{price_change:+.2f}%" if price_change is not None else "Not available")
        st.caption(f"Latest financial period retrieved: {latest['Period'].strftime('%d %b %Y')}. Financial statement amounts are shown in the source units returned by Yahoo; no currency or crore conversion is applied. Yahoo Finance coverage varies by company.")
        # The two main next actions sit immediately after the snapshot, not beneath charts.
        with st.container(key="research_actions"):
            a,b = st.columns([1.4,1])
            with a: nav_button("Explore your research →", "explore", "snapshot_explore", primary=True)
            with b: nav_button("★  See score breakdown →", "score", "snapshot_score")
        score_panel(result)
        st.markdown("#### Initial screening result")
        r1, r2 = st.columns([1, 2])
        with r1:
            st.metric("Potential alerts", len(flags))
            st.markdown(f"**{review_priority}**")
        with r2:
            st.info("This is a count of transparent screening rules triggered by the available data. It is not a fraud probability, credit rating or conclusion about wrongdoing.")
        if flags:
            for flag in flags:
                st.markdown(f"<div class='alert-card'><b>{flag['level']}: {flag['title']}</b><br>{flag['evidence']}<br><span class='small-note'>Suggested follow-up: {flag['followup']}</span></div>", unsafe_allow_html=True)
        else:
            st.info("No alert from available tests. Tests may be missing or unsuitable; review coverage and disclosures.")
        st.markdown("#### Annual trend overview")
        trend_cols = [c for c in ["revenue", "net_income", "operating_cash_flow"] if c in history and history[c].notna().any()]
        if trend_cols:
            chart = history[["Period"] + trend_cols].copy().set_index("Period")
            chart.columns = [c.replace("_", " ").title() for c in chart.columns]
            st.line_chart(chart, color=["#7865b6", "#529b87", "#c88b66"][:len(trend_cols)])
        else:
            st.info("No sufficient annual trend series were returned by Yahoo Finance.")
        if isinstance(price_hist, pd.DataFrame) and not price_hist.empty and "Close" in price_hist:
            st.markdown("#### Share-price trend (1 year)")
            st.line_chart(price_hist[["Close"]].dropna(), color="#7865b6")
    elif screen == "explore":
        st.caption("Select a module below. Your company data stays loaded as you move between screens.")
        score_summary = "Not calculated" if result["score"] is None else f"{result['score']:.1f} / 100"
        cards=[("score","★ / Signature metric","Early-Warning Score",f"{score_summary} · {result['level']}. Inspect weighted components and coverage.","#e2f1eb"),("fsa","01 / Understand","Financial Statement Analysis","Financial ratios and multi-year trends.","#e8e1f9"),("forensic","02 / Screen","Forensic & Distress Screening","Model scores, flags and next checks.","#faeadc"),("ai","03 / Investigate","AI Investigation Assistant","Ask questions with company-specific context.","#dff0e8"),("news","04 / Stay informed","Company News","Recent headlines and source links.","#faeadc"),("data","05 / Verify","Yahoo Data & Methodology","Source statements, data coverage and evidence export.","#e4edf9")]
        for i in range(0, len(cards), 3):
            for col,(route,n,title,desc,color) in zip(st.columns(3),cards[i:i+3]):
                with col:
                    tile(n,title,desc,color)
                    nav_button("Open "+title+" →",route,"open_"+route,primary=route=="score")

    elif screen == "score":
        score_panel(result)
        st.write("Designed for a regulatory surveillance analyst deciding which accounting areas deserve further review.")
        for category in dict.fromkeys(r["category"] for r in result["rows"]):
            group=[r for r in result["rows"] if r["category"]==category]
            st.subheader(f"{category} · {sum(r['weight'] for r in group):g}% weight")
            for col,r in zip(st.columns(len(group)),group):
                with col:
                    val=r["value"]
                    colored_value(r["metric"], "Unavailable" if val is None else f"{val:.2f}{r['unit']}",r["grade"],r["benchmark"]+ (" · "+r["note"] if r["note"] else ""))
        st.dataframe(pd.DataFrame(result["rows"])[["category","metric","weight","value","benchmark","grade","points","note"]],hide_index=True,use_container_width=True)
        st.caption("Green = 100, amber = 50, red = 0. Points = weight × grade / 100. Score = earned points / assessed weight × 100. ≥75 routine monitoring; 50–<75 targeted review; <50 priority review. These are proposed, unvalidated academic thresholds. Any red signal merits review even when the overall score is favorable.")
        st.download_button("Export score calculations (CSV)",pd.DataFrame(result["rows"]).to_csv(index=False),file_name=f"{selected_symbol}_FIEWS.csv",mime="text/csv")

    elif screen == "news":
        st.info("Company-linked Yahoo Finance headlines, not independently verified or a complete news feed. News is contextual only and does not change the numerical score.")
        render_news(data.get("news", []))

    elif screen == "fsa":
        st.caption("Green = favorable screening reference; red = review; amber = monitor; grey = unavailable or not assessed. References are illustrative, not industry-calibrated. Receivables growth alone has no favorable direction.")
        st.markdown("#### Liquidity")
        l1, l2 = st.columns(2)
        with l1:
            v=safe_float(latest.get("current_ratio"))
            colored_value("Current ratio", "Unavailable" if v is None else f"{v:.2f}x", grade_value(v,"high",1.5,1) if suitable else None, benchmark_text("high",1.5,1,"x"))
        with l2:
            v=safe_float(latest.get("quick_ratio"))
            colored_value("Quick ratio", "Unavailable" if v is None else f"{v:.2f}x", grade_value(v,"high",1,0.7) if suitable else None, benchmark_text("high",1,0.7,"x"))
        st.markdown("#### Profitability")
        p1, p2, p3 = st.columns(3)
        with p1:
            v=safe_float(latest.get("gross_margin"))
            colored_value("Gross margin", "Unavailable" if v is None else f"{v:.2f}%", grade_value(v,"high",0,0) if suitable else None, benchmark_text("high",0,0,"%"))
        with p2:
            v=safe_float(latest.get("operating_margin"))
            colored_value("Operating margin", "Unavailable" if v is None else f"{v:.2f}%", grade_value(v,"high",5,0) if suitable else None, benchmark_text("high",5,0,"%"))
        with p3:
            v=safe_float(latest.get("net_margin"))
            colored_value("Net profit margin", "Unavailable" if v is None else f"{v:.2f}%", grade_value(v,"high",5,0) if suitable else None, benchmark_text("high",5,0,"%"))
        st.markdown("#### Solvency")
        s1, s2, s3 = st.columns(3)
        with s1:
            v=safe_float(latest.get("debt_to_equity"))
            colored_value("Debt / equity", "Unavailable" if v is None else f"{v:.2f}x", next(r["grade"] for r in result["rows"] if r["key"]=="debt_to_equity"), benchmark_text("low",1,2,"x"))
        with s2:
            v=safe_float(latest.get("debt_to_assets"))
            colored_value("Debt / assets", "Unavailable" if v is None else f"{v:.2%}", grade_value(v,"low",0.4,0.6) if suitable else None, "Green ≤ 40%; red > 60%")
        with s3:
            v=safe_float(latest.get("interest_coverage"))
            colored_value("Interest coverage", "Unavailable" if v is None else f"{v:.2f}x", grade_value(v,"high",3,1.5) if suitable else None, benchmark_text("high",3,1.5,"x"))
        st.markdown("#### Earnings quality")
        e1, e2, e3 = st.columns(3)
        with e1:
            v=safe_float(latest.get("ocf_to_net_income"))
            colored_value("Operating cash flow / net income", "Unavailable" if v is None else f"{v:.2f}x", grade_value(v,"high",1,0.8) if suitable else None, benchmark_text("high",1,0.8,"x"))
        with e2:
            v=safe_float(latest.get("revenue_growth"))
            colored_value("Revenue growth", "Unavailable" if v is None else f"{v:.2f}%", grade_value(v,"high",0,0) if suitable else None, benchmark_text("high",0,0,"%"))
        e3.metric("Receivables growth", f"{latest['receivables_growth']:.2f}%" if pd.notna(latest.get("receivables_growth")) else "Not available")
        with st.expander("What do these measures mean?", expanded=False):
            st.markdown("""
            - **Current ratio:** Current assets divided by current liabilities; a basic short-term liquidity measure.
            - **Quick ratio:** Current assets less inventory, divided by current liabilities.
            - **Profit margins:** Each profit measure divided by revenue.
            - **Debt/equity:** Total debt divided by shareholders' equity, where Yahoo provides the required rows.
            - **Operating cash flow / net income:** A cash-conversion indicator; persistently weak conversion deserves investigation.
            - **Receivables growth gap:** Receivables growth minus revenue growth, in percentage points. A large positive gap is a prompt to review collections and revenue recognition, not proof of manipulation.
            """)
        st.markdown("#### Explore a financial trend")
        trend_options = {"Profit margins (%)": ["gross_margin", "operating_margin", "net_margin"], "Liquidity (x)": ["current_ratio", "quick_ratio"], "Growth (%)": ["revenue_growth", "net_income_growth", "receivables_growth"], "Cash conversion (x)": ["ocf_to_net_income"], "Debt / equity (x)": ["debt_to_equity"]}
        trend_choice = st.selectbox("Choose a ratio group", list(trend_options), key="fsa_chart_group")
        plot_cols = [c for c in trend_options[trend_choice] if history[c].notna().any()]
        if plot_cols:
            plot = history.set_index("Period")[plot_cols].rename(columns=lambda c: c.replace("_", " ").title())
            fig = px.line(plot, markers=True, color_discrete_sequence=["#7865b6", "#529b87", "#c88b66"], labels={"value": trend_choice, "variable": "Indicator"})
            fig.update_layout(height=350, margin=dict(l=12,r=12,t=16,b=12), legend_title_text="Indicator", hovermode="x unified")
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No usable values for this ratio group.")
        st.markdown("#### Multi-year financial indicator table")
        show_cols = ["Period", "revenue_growth", "net_income_growth", "receivables_growth", "gross_margin", "operating_margin", "net_margin", "current_ratio", "quick_ratio", "debt_to_equity", "ocf_to_net_income"]
        table = history[[c for c in show_cols if c in history]].copy()
        table["Period"] = table["Period"].dt.strftime("%Y-%m-%d")
        table = table.rename(columns={"revenue_growth": "Revenue growth %", "net_income_growth": "Net income growth %", "receivables_growth": "Receivables growth %", "gross_margin": "Gross margin %", "operating_margin": "Operating margin %", "net_margin": "Net margin %", "current_ratio": "Current ratio x", "quick_ratio": "Quick ratio x", "debt_to_equity": "Debt/equity x", "ocf_to_net_income": "OCF/net income x"})
        st.dataframe(table, use_container_width=True, hide_index=True)

    elif screen == "forensic":
        st.markdown("#### Forensic indicators")
        st.markdown("**Beneish M-Score (8-variable model)**")
        if beneish is None:
            st.warning("Not calculated for this company. See the input or model suitability note below.")
            st.caption(beneish_note)
        else:
            bc1, bc2 = st.columns([1, 2])
            with bc1: colored_value("Beneish M-Score",f"{beneish:.2f}",grade_value(beneish,"low",-1.78,-1.78),"Reference: ≤ −1.78")
            if beneish > -1.78:
                bc2.warning("Above the conventional -1.78 screening threshold. This is a reason to examine the underlying indices and source figures; it is not evidence of manipulation.")
            else:
                bc2.success("At or below the conventional -1.78 screening threshold. This does not rule out manipulation or other reporting risks.")
            st.dataframe(pd.DataFrame([beneish_components]), use_container_width=True, hide_index=True)
            st.caption(beneish_note)
        st.markdown("**Altman Z'' (non-manufacturing variant)**")
        if altman is None:
            st.warning("Not calculated. See the input or model suitability note below.")
            st.caption(altman_note)
        else:
            ac1, ac2 = st.columns([1, 2])
            with ac1: colored_value("Altman Z''",f"{altman:.2f}",grade_value(altman,"high",2.6,1.1),"Green ≥ 2.60; red < 1.10")
            if altman < 1.1:
                ac2.error("Within the conventional distress reference zone (<1.10). Review the underlying ratios and sector suitability.")
            elif altman < 2.6:
                ac2.warning("Within the conventional grey reference zone (1.10–2.60). Interpret cautiously.")
            else:
                ac2.success("At or above the conventional safe-zone reference (≥2.60). This is not a guarantee of financial health.")
            st.caption(altman_note)
        st.markdown("#### Rules-based red-flag checks")
        st.caption("These thresholds are simple prototype screening rules, not validated fraud probabilities. Thresholds should be reviewed and calibrated before research or regulatory use.")
        if flags:
            for flag in flags:
                st.markdown(f"<div class='alert-card'><b>{flag['title']}</b><br>{flag['evidence']}<br><span class='small-note'>{flag['followup']}</span></div>", unsafe_allow_html=True)
        else:
            st.info("No current rule-based alerts. Missing data can also prevent an alert from being generated.")

    elif screen == "ai":
        st.markdown("#### AI investigation and recommendation chatbot")
        st.write("Ask what a financial pattern may indicate, which supporting figures matter, or what the analyst should inspect next. The assistant is instructed to distinguish evidence from hypotheses and not to allege fraud.")
        if not api_key:
            st.warning("Gemini is not configured yet. The developer can set GEMINI_API_KEY in Streamlit app secrets (cloud) or the private .env file (local), then restart the app. No API-key field is shown to the analyst.")
        if st.button("Test Gemini connection", key="gemini_connection_test", disabled=not bool(api_key)):
            with st.spinner("Testing Gemini with a short message..."):
                reply, used_model, problem = gemini_generate(api_key, "Reply with the word OK only.")
            if reply:
                st.success(f"Gemini connection successful · {used_model}")
            else:
                st.error(problem)
        st.caption("The assistant may try Flash-Lite if the configured model is unavailable or rate limited. API usage follows your Google project quota and pricing.")
        context_json = latest_metrics_text(history, info, flags, beneish, altman) + "\nFIEWS (prototype, not validated): " + json.dumps(result,default=str)
        if "chat_messages" not in st.session_state:
            st.session_state["chat_messages"] = []
        for message in st.session_state["chat_messages"]:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])
        st.caption("Suggested questions")
        suggestions = ["What are the key warning signs?", "How strong is earnings quality?", "What should I verify in the annual report?"]
        chosen = None
        for i, col in enumerate(st.columns(3)):
            if col.button(suggestions[i], key=f"suggestion_{i}", use_container_width=True): chosen = suggestions[i]
        typed = st.chat_input("Ask about a red flag, financial ratio, score or next investigation step...")
        question = typed or chosen
        if question:
            st.session_state["chat_messages"].append({"role": "user", "content": question})
            with st.chat_message("user"):
                st.markdown(question)
            with st.chat_message("assistant"):
                if not api_key:
                    answer = template_investigation(flags)
                    st.markdown(answer)
                else:
                    try:
                        recent_history = st.session_state["chat_messages"][-8:]
                        prompt = f"""You are a cautious financial-statement-analysis and forensic-screening research assistant for an analyst reviewing an NSE/BSE-listed company. Use only the company facts in the data snapshot below for company-specific factual claims. Do not invent missing figures. Explain concepts in plain finance language. Distinguish (1) observed data, (2) possible explanations, and (3) follow-up procedures. Never state or imply that fraud has been proven. A Beneish or Altman score is only a screening indicator and may not be suitable for every sector. Do not give buy/sell investment advice. When recommending actions, recommend investigation procedures only. If data is incomplete, say so.

COMPANY DATA SNAPSHOT:
{context_json}

RECENT CONVERSATION:
{json.dumps(recent_history, ensure_ascii=False)}

ANALYST QUESTION:
{question}

Connect at least two available signals when supported, explain whether they reinforce or contradict one another, prioritise the next review procedure for a regulatory surveillance analyst, and cite the period and values. Never treat missing data as favorable. Answer with: Key observation; Connected signals; Alternative explanations; Prioritised verification procedures; Limitations."""
                        reply, used_model, problem = gemini_generate(api_key, prompt)
                        if reply:
                            answer = f"**AI response · {used_model}**\n\n{reply}"
                        else:
                            answer = f"**Gemini unavailable:** {problem}\n\n" + template_investigation(flags)
                        st.markdown(answer)
                    except Exception as exc:
                        answer = "**Gemini unavailable:** " + gemini_error(exc)[1] + "\n\n" + template_investigation(flags)
                        st.markdown(answer)
                st.session_state["chat_messages"].append({"role": "assistant", "content": answer})
        if st.button("Clear chat history"):
            st.session_state["chat_messages"] = []
            st.rerun()


    elif screen == "data":
        st.subheader("Data coverage")
        for col, (label,key) in zip(st.columns(3),[("Income statement","income"),("Balance sheet","balance"),("Cash flow","cashflow")]):
            frame=data.get(key,pd.DataFrame())
            col.metric(label, f"{len(frame.columns)} periods" if not frame.empty else "Unavailable")
        st.caption("Period counts are the returned statement columns; line-item completeness may vary.")
        st.markdown("#### Retrieved Yahoo Finance statements")
        for title, key in [("Income statement", "income"), ("Balance sheet", "balance"), ("Cash-flow statement", "cashflow")]:
            with st.expander(title):
                frame = data.get(key, pd.DataFrame())
                if isinstance(frame, pd.DataFrame) and not frame.empty:
                    st.dataframe(frame, use_container_width=True)
                else:
                    st.info(f"Yahoo Finance did not return a {title.lower()} for this symbol.")
        with st.expander("Company profile returned by Yahoo Finance"):
            safe_info = {k: info.get(k) for k in ["longName", "shortName", "symbol", "exchange", "quoteType", "sector", "industry", "country", "currency", "financialCurrency", "marketCap", "website", "longBusinessSummary"] if info.get(k) is not None}
            st.json(safe_info)
        with st.expander("Latest Yahoo Finance news (if available)"):
            news_items = data.get("news", []) or []
            if news_items:
                for item in news_items[:8]:
                    content = item.get("content", item) if isinstance(item, dict) else {}
                    title = content.get("title") or item.get("title") or "News item"
                    publisher = content.get("provider", {}).get("displayName") if isinstance(content.get("provider"), dict) else content.get("publisher")
                    link = content.get("canonicalUrl", {}).get("url") if isinstance(content.get("canonicalUrl"), dict) else content.get("link")
                    st.markdown(f"**{title}**  ")
                    if publisher:
                        st.caption(str(publisher))
                    if link:
                        st.markdown(f"[Open article]({link})")
            else:
                st.info("No Yahoo Finance news items were returned for this symbol.")
        st.markdown("#### Data and methodology notes")
        st.caption("FIEWS v1 uses fixed proposed weights, explicitly documented benchmarks and evidence-coverage safeguards. Financial-sector companies are not graded by generic industrial benchmarks.")
        st.markdown(
            """
            - Financial statements, company profile and share-price history are retrieved through **yfinance**, an open-source interface to Yahoo Finance.
            - Yahoo Finance is a secondary data platform, not an official NSE/BSE exchange feed or audited filing repository. Coverage, labels, units and history can vary by company.
            - The application uses Yahoo's returned statement rows and maps them to common financial concepts. A missing field is shown as unavailable; it is not silently treated as zero.
            - The Beneish M-Score is calculated only when the complete set of required inputs is available. Otherwise it is withheld.
            - The Altman Z'' non-manufacturing variant is shown only when required inputs are present and should be interpreted cautiously for sector-specific suitability.
            - Simple red-flag thresholds are prototype screening rules. They are not validated predictions or probabilities of fraud.
            - Always verify important findings against audited annual reports, notes to accounts and relevant exchange disclosures.
            """
        )
        st.download_button("Download complete evidence & calculation package (ZIP)", evidence_zip(data, history, result, flags, beneish, altman, beneish_components, selected_symbol), file_name=f"{selected_symbol}_evidence.zip", mime="application/zip")
        st.download_button(
            "Download analysed financial indicators (CSV)",
            data=history.to_csv(index=False).encode("utf-8"),
            file_name=f"{selected_symbol.replace('.', '_')}_financial_indicators.csv",
            mime="text/csv",
        )


    st.divider()
    st.caption("FinScope · MBA decision-support prototype · Yahoo Finance secondary data. Screening alerts require verification and do not establish fraud.")
