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
        """
        Read and return the qualitative corporate narrative text for the given stock ticker.

        Loads the pre-extracted Chairperson's Message or interim report narrative from
        the 'Reports/' directory. These files are manually curated high-signal text
        chunks, expected to be small enough to fit within a local SLM context window.

        To guard against context window overflow, the content is hard-truncated at
        15,000 characters. A truncation notice is appended when this limit is hit.

        File naming convention:
            Reports/{ticker}_msg.txt  (e.g., 'Reports/COMB_msg.txt')

        Args:
            ticker (str): The CSE stock ticker symbol (e.g., 'COMB', 'HAYL').
                          Must correspond to a .txt file at 'Reports/{ticker}_msg.txt'.

        Returns:
            str: The full qualitative narrative content (up to 15,000 characters),
                 prefixed with 'Qualitative narrative for {ticker}:\n', or an error
                 message string prefixed with 'Error:' if the file is missing or
                 cannot be read.
        """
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
