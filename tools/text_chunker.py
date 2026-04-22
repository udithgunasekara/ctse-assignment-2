from typing import Type
from crewai.tools import BaseTool
from pydantic import BaseModel, Field
import os

class TextChunkerInput(BaseModel):
    """Input schema for TextChunker."""
    ticker: str = Field(..., description="The stock ticker symbol (e.g., 'COMB', 'HAYL').")

class TextChunker(BaseTool):
    name: str = "Text Chunker"
    description: str = (
        "Reads qualitative text chunks from the pre-extracted corporate report (e.g., Chairperson's Message) "
        "for a given ticker. Use this tool to gather corporate sentiment and fundamental narrative information."
    )
    args_schema: Type[BaseModel] = TextChunkerInput

    def _run(self, ticker: str) -> str:
        # The user mentioned qualitative files are like 'Reports/{TICKER}_msg.txt'
        filepath = os.path.join("Reports", f"{ticker}_msg.txt")
        if not os.path.exists(filepath):
            return f"Error: The qualitative text report for {ticker} does not exist at {filepath}."
        
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                content = f.read()

            # For safety and LLM context limits, we chunk or simply pass the whole text if it's reasonably small
            # (assuming manual extraction yielded high-signal small texts based on the PRD).
            # If the length is beyond e.g., 5000 words, we might truncate, but let's assume it's pre-processed.
            max_chars = 15000
            if len(content) > max_chars:
                content = content[:max_chars] + "\n...[TRUNCATED FOR CONTEXT SIZE]"

            return f"Qualitative narrative for {ticker}:\n{content}"
        except Exception as e:
            return f"Error while reading qualitative report for {ticker}: {str(e)}"
