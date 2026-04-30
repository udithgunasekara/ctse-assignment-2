import pandas as pd
from typing import Type
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import os

class FinancialCruncherInput(BaseModel):
    """Input schema for FinancialCruncher."""
    ticker: str = Field(..., description="The stock ticker symbol (e.g., 'COMB', 'HAYL').")

class FinancialCruncher(BaseTool):
    name: str = "Financial Statement Cruncher"
    description: str = (
        "Calculates and extracts deterministic financial statement metrics from the Financials CSV data. "
        "Use this tool to get profit, revenue, EPS, and ROE metrics for fundamental analysis."
    )
    args_schema: Type[BaseModel] = FinancialCruncherInput

    def _run(self, ticker: str) -> str:
        """
        Extract and summarize key financial statement metrics for the given stock ticker.

        Reads the corresponding CSV file from the 'Financials/' directory. The CSV is
        expected to follow a 'Metric' row-label format where the first column is the
        metric name and subsequent columns represent quarterly periods.

        Metrics extracted (if present in the CSV):
            - Revenue: Total revenue reported per quarter.
            - Profit After Tax (PAT): Net profit after taxation per quarter.
            - EPS (Basic): Earnings per share (basic) per quarter.
            - ROE: Return on equity per quarter.

        The tool always reports the most recent 4 quarters available in the dataset,
        enabling trajectory analysis (growth, stagnation, or decline).

        Args:
            ticker (str): The CSE stock ticker symbol (e.g., 'COMB', 'HAYL').
                          Must correspond to a CSV file at 'Financials/{ticker}.csv'.

        Returns:
            str: A multi-line formatted string of the extracted financial metrics
                 across the last 4 quarters, or an error message string prefixed
                 with 'Error:' if the file is missing or the metrics cannot be parsed.
        """
        filepath = os.path.join("Financials", f"{ticker}.csv")
        if not os.path.exists(filepath):
            return f"Error: The financial data file for {ticker} does not exist at {filepath}."
        
        try:
            df = pd.read_csv(filepath)
            
            # The CSV structure is 'Metric', 'YYYY-MM', etc.
            # We want to extract key metrics like Revenue, Profit After Tax, ROE, EPS
            
            metrics_to_extract = ["Revenue", "Profit After Tax", "EPS (Basic)", "ROE"]
            extracted_data = {}
            
            # Find columns representing the last 4 quarters (last 4 columns)
            quarter_cols = df.columns[-4:]
            
            for index, row in df.iterrows():
                metric_name_raw = str(row['Metric'])
                
                for target in metrics_to_extract:
                    if target in metric_name_raw:
                        # Grab the last 4 quarters
                        values = [str(row[col]) for col in quarter_cols]
                        extracted_data[target] = dict(zip(quarter_cols, values))

            if not extracted_data:
                return f"Could not parse standard metrics for {ticker}."

            summary = f"Financial Metrics for {ticker} (Last 4 Quarters):\n"
            for m, data in extracted_data.items():
                summary += f"- {m}: " + ", ".join([f"{q}: {val}" for q, val in data.items()]) + "\n"
                
            return summary
        except Exception as e:
            return f"Error while crunching financial data for {ticker}: {str(e)}"
