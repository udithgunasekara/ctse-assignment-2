import pandas as pd
from typing import Type
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import os
import re

class CSEMarketCruncherInput(BaseModel):
    """Input schema for CSEMarketCruncher."""
    ticker: str = Field(..., description="The stock ticker symbol (e.g., 'COMB', 'HAYL').")

class CSEMarketCruncher(BaseTool):
    name: str = "CSE Market Cruncher"
    description: str = (
        "Calculates deterministic quantitative metrics from the historical CSV market data "
        "for a given ticker. Use this tool to get mathematically precise summaries of price "
        "changes, VWAP, foreign flows, and volume."
    )
    args_schema: Type[BaseModel] = CSEMarketCruncherInput

    def _clean_numeric(self, val: object) -> float:
        """
        Sanitize a raw cell value from a CSV into a clean float.

        Handles common data-quality issues encountered in CSE market data exports,
        including NaN values, dash placeholders ('-'), comma-formatted numbers,
        and non-parseable strings.

        Args:
            val (object): The raw value read from a pandas DataFrame cell.
                          Can be float, int, str, or NaN.

        Returns:
            float: The cleaned numeric value, or 0.0 if the value is
                   missing, a placeholder, or cannot be parsed.
        """
        if pd.isna(val):
            return 0.0
        val_str = str(val).strip().replace(',', '')
        if val_str in ['-', 'N/A', '']:
            return 0.0
        try:
            return float(val_str)
        except ValueError:
            return 0.0

    def _run(self, ticker: str) -> str:
        """
        Execute the CSE Market Cruncher analysis for the given stock ticker.

        Reads the corresponding historical CSV file from the 'Historical/' directory,
        computes deterministic quantitative metrics, and returns a formatted summary
        string for the LLM agent to reason over. No LLM inference is performed here;
        all outputs are mathematically derived from raw data.

        Metrics computed:
            - Full-period percentage price change (start → latest close).
            - 14-trading-day rolling percentage price change.
            - Latest closing price vs. Volume-Weighted Average Price (VWAP).
            - Average daily traded volume across the full recorded period.
            - Cumulative net foreign buying/selling flow (LKR) and latest foreign holding %.

        Args:
            ticker (str): The CSE stock ticker symbol (e.g., 'COMB', 'HAYL').
                          Must correspond to a CSV file at 'Historical/{ticker}.csv'.

        Returns:
            str: A multi-line quantitative summary string, or an error message string
                 prefixed with 'Error:' if the file is missing or data is malformed.
        """
        # Load the CSV
        filepath = os.path.join("Historical", f"{ticker}.csv")
        if not os.path.exists(filepath):
            return f"Error: The historical data file for {ticker} does not exist at {filepath}."
        
        try:
            df = pd.read_csv(filepath)
            # Strip whitespace from column names
            df.columns = [col.strip() for col in df.columns]
            
            # Keep only rows where Date is parseable and not empty
            df = df[df['Date'].notna()]
            df['Date'] = pd.to_datetime(df['Date'], format='%d/%m/%Y', errors='coerce')
            df = df.dropna(subset=['Date'])
            df = df.sort_values(by='Date').reset_index(drop=True)

            if len(df) == 0:
                return f"Error: No valid data found for {ticker}."

            df['Close(LKR)'] = df['Close(LKR)'].apply(self._clean_numeric)
            df['VWAP(LKR)'] = df['VWAP(LKR)'].apply(self._clean_numeric)
            df['Volume'] = df['Volume'].apply(self._clean_numeric)
            df['Net Foreign Flow'] = df['Net Foreign Buying/Selling(LKR)'].apply(self._clean_numeric)
            df['Foreign Holding %'] = df['Foreign Holding %'].apply(self._clean_numeric)

            # Calculations
            start_price = df['Close(LKR)'].iloc[0]
            current_price = df['Close(LKR)'].iloc[-1]
            current_vwap = df['VWAP(LKR)'].iloc[-1]
            total_change_pct = ((current_price - start_price) / start_price * 100) if start_price != 0 else 0

            # Last 14 days (or trading days)
            recent_df = df.tail(14)
            recent_start_price = recent_df['Close(LKR)'].iloc[0]
            recent_change_pct = ((current_price - recent_start_price) / recent_start_price * 100) if recent_start_price != 0 else 0

            cumulative_foreign_flow = df['Net Foreign Flow'].sum()
            avg_daily_volume = df['Volume'].mean()
            latest_foreign_holding = df['Foreign Holding %'].iloc[-1]

            flow_direction = "Inflow" if cumulative_foreign_flow >= 0 else "Outflow"

            summary = (
                f"Quantitative Summary for {ticker}:\n"
                f"- Over the entire recorded period, the stock price changed by {total_change_pct:.2f}%, moving from {start_price:,.2f} LKR to {current_price:,.2f} LKR.\n"
                f"- Over the last 14 trading days, the price changed by {recent_change_pct:.2f}%.\n"
                f"- The latest closing price is {current_price:,.2f} LKR, compared to the VWAP of {current_vwap:,.2f} LKR.\n"
                f"- Average daily volume is {avg_daily_volume:,.0f} shares.\n"
                f"- Cumulative Net Foreign {flow_direction} was {abs(cumulative_foreign_flow):,.2f} LKR, leading to a latest foreign holding of {latest_foreign_holding:.2f}%."
            )
            return summary
        except Exception as e:
            return f"Error while crunching market data for {ticker}: {str(e)}"
