from typing import Type
from crewai.tools import BaseTool
from pydantic import BaseModel, Field

class MacroRiskAnalyzerInput(BaseModel):
    """Input schema for MacroRiskAnalyzer."""
    ticker: str = Field(..., description="The stock ticker symbol (e.g., 'COMB', 'HAYL').")

class MacroRiskAnalyzer(BaseTool):
    name: str = "Macro Risk Analyzer"
    description: str = (
        "Looks up predefined or simulated macroeconomic risks for the Sri Lankan market "
        "and contextualizes them for a specific ticker's sector."
    )
    args_schema: Type[BaseModel] = MacroRiskAnalyzerInput

    def _run(self, ticker: str) -> str:
        # A static dictionary simulating a lookup database 
        # In a real environment, this might call an API. We simulate it here locally.
        macro_database = {
            "BANKING": "Inflation moderation and easing monetary policy reduces loan default risk but tightens Net Interest Margins (NIM). Sovereign debt restructuring progress is a strong positive.",
            "MANUFACTURING": "Currency appreciation reduces export competitiveness slightly, but lowers imported raw material costs. Corporate taxation remains a margin pressure.",
            "TELCO": "High utility costs and taxation impact margins, but recovery in consumer spending improves ARPU (Average Revenue Per User).",
            "DIVERSIFIED": "Leisure and FMCG sectors see strong tailwinds due to peak tourism and consumer recovery, though high direct taxes temper full demand revival."
        }
        
        # Simple sector mapping
        ticker_upper = ticker.upper()
        if ticker_upper in ["COMB", "HNB", "SAMP", "NDB"]:
            sector = "BANKING"
        elif ticker_upper in ["HAYL", "DPL", "TJL"]:
            sector = "MANUFACTURING"
        elif ticker_upper in ["DIAL", "SLTL"]:
            sector = "TELCO"
        elif ticker_upper in ["JKH", "HHL", "SPEN"]:
            sector = "DIVERSIFIED"
        else:
            sector = "DIVERSIFIED" # Default fallback
            
        risk_profile = macro_database.get(sector, "General macroeconomic conditions apply.")
        
        summary = (
            f"Macroeconomic Risk Profile for {ticker} ({sector} Sector):\n"
            f"{risk_profile}\n"
            f"General Risk: Sri Lanka's IMF program targets must be met consistently to ensure continued external financing and avoid rapid currency depreciation."
        )
        return summary
