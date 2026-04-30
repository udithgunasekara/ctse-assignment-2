from crewai import Task


def create_tasks(
    quant_agent,
    fundamental_agent,
    financial_agent,
    lead_analyst,
    ticker: str,
    quant_data: str = "",
    fundamental_data: str = "",
    financial_data: str = "",
    macro_data: str = "",
):
    """
    Create the four CrewAI tasks for the Equity Research Pipeline.

    Tool outputs are pre-computed in Python and injected directly into each
    task description. This eliminates the risk of the small local SLM
    hallucinating numbers by bypassing the unreliable ReAct tool-calling loop
    for data retrieval — the LLM's sole job is to write the analysis prose.

    Args:
        quant_agent:        CrewAI Agent — Quantitative Flow Analyst.
        fundamental_agent:  CrewAI Agent — Corporate Sentiment Analyst.
        financial_agent:    CrewAI Agent — Financial Statement Analyst.
        lead_analyst:       CrewAI Agent — Chief Investment Officer.
        ticker (str):       CSE stock ticker symbol (e.g., 'COMB').
        quant_data (str):   Pre-computed output of CSEMarketCruncher._run(ticker).
        fundamental_data (str): Pre-computed output of TextChunker._run(ticker).
        financial_data (str):   Pre-computed output of FinancialCruncher._run(ticker).
        macro_data (str):       Pre-computed output of MacroRiskAnalyzer._run(ticker).

    Returns:
        tuple: (quant_task, fundamental_task, financial_task, synthesis_task)
    """

    # Task 1 (Student 1) — Quantitative Flow Analyst
    quant_task = Task(
        description=(
            f"You are analyzing the stock ticker: {ticker}.\n\n"
            f"The CSE Market Cruncher tool has already been run. "
            f"Here is the VERIFIED, REAL tool output — do NOT invent or modify any numbers:\n\n"
            f"--- TOOL OUTPUT START ---\n{quant_data}\n--- TOOL OUTPUT END ---\n\n"
            f"Write a 2-paragraph analysis using ONLY the numbers above:\n"
            f"Paragraph 1: Describe the price trend and whether the closing price is above "
            f"or below the VWAP, and what that implies for momentum.\n"
            f"Paragraph 2: Describe the foreign flow direction (inflow or outflow), the "
            f"cumulative LKR amount, and whether this creates a bullish or bearish divergence "
            f"with the price trend."
        ),
        expected_output=(
            "Two plain prose paragraphs of technical and flow analysis grounded entirely "
            "in the tool output numbers provided above. "
            "Example: 'COMB's closing price of LKR 208.50 equals its VWAP, suggesting... "
            "Foreign investors have been net sellers with a cumulative outflow of LKR 873M...' "
            "NO JSON. NO code blocks. NO function calls. NO invented numbers. Plain text only."
        ),
        agent=quant_agent
    )

    # Task 2 (Student 2) — Corporate Sentiment Analyst
    fundamental_task = Task(
        description=(
            f"You are analyzing the stock ticker: {ticker}.\n\n"
            f"The Text Chunker tool has already been run. "
            f"Here is the REAL corporate narrative text — this is from the actual Chairperson's message:\n\n"
            f"--- CORPORATE NARRATIVE START ---\n{fundamental_data}\n--- CORPORATE NARRATIVE END ---\n\n"
            f"Write a 2-paragraph analysis using ONLY the text above:\n"
            f"Paragraph 1: Describe the overall management tone — is it optimistic, cautious, "
            f"or defensive? Quote or closely reference specific phrases from the text as evidence.\n"
            f"Paragraph 2: List the key operational highlights mentioned (e.g., sectors supported, "
            f"strategic initiatives) and the key challenges or risks acknowledged by management."
        ),
        expected_output=(
            "Two plain prose paragraphs of corporate sentiment analysis grounded in the "
            "corporate narrative provided above. "
            "Example: 'Management presents a cautiously optimistic tone, noting that... "
            "Key operational highlights include support for exports and SMEs...' "
            "NO JSON. NO code blocks. NO function calls. Plain text paragraphs only."
        ),
        agent=fundamental_agent
    )

    # Task 3 (Student 3) — Financial Statement Analyst
    financial_task = Task(
        description=(
            f"You are analyzing the stock ticker: {ticker}.\n\n"
            f"The Financial Statement Cruncher tool has already been run. "
            f"Here are the VERIFIED, REAL financial metrics — do NOT invent or modify any numbers:\n\n"
            f"--- FINANCIAL DATA START ---\n{financial_data}\n--- FINANCIAL DATA END ---\n\n"
            f"Write a 2-paragraph analysis using ONLY the numbers above:\n"
            f"Paragraph 1: Describe the Revenue and Profit After Tax trend across the 4 quarters "
            f"shown. State whether the trend is growing, stagnating, or declining, and calculate "
            f"the approximate percentage change.\n"
            f"Paragraph 2: Describe the EPS (Basic) and ROE trend. Explain what the direction "
            f"of these metrics means for the company's financial health and shareholder returns."
        ),
        expected_output=(
            "Two plain prose paragraphs of financial health analysis grounded entirely "
            "in the financial data provided above. "
            "Example: 'COMB revenue grew from 88.10B to 97.00B LKR, a gain of approximately 10%... "
            "ROE contracted from 21.29% to 19.51%, suggesting...' "
            "NO JSON. NO code blocks. NO function calls. NO invented numbers. Plain text only."
        ),
        agent=financial_agent
    )

    # Task 4 (Student 4) — Chief Investment Officer / Lead Synthesiser
    synthesis_task = Task(
        description=(
            f"You are writing the final investment memo for stock ticker: {ticker}.\n\n"
            f"The Macro Risk Analyzer tool has already been run. "
            f"Here is the REAL macro risk profile for {ticker}'s sector:\n\n"
            f"--- MACRO RISK DATA START ---\n{macro_data}\n--- MACRO RISK DATA END ---\n\n"
            f"You also have the completed analyses from three sub-agents available as task context.\n\n"
            f"Write a complete Markdown investment memo using EXACTLY these section headers, "
            f"in this exact order:\n\n"
            f"# Executive Summary\n"
            f"## Macroeconomic & Sector Context\n"
            f"## Financial Health & Earnings\n"
            f"## Quantitative/Flow Analysis\n"
            f"## Fundamental Corporate Outlook\n"
            f"## Conclusion\n\n"
            f"Rules:\n"
            f"- Each section must have 2-3 sentences of real analysis.\n"
            f"- The Macroeconomic section must directly reference the macro risk data above.\n"
            f"- The Executive Summary must identify any contradictions between the sub-analyses "
            f"and give an overall investment stance (bullish / cautious / bearish).\n"
            f"- The Conclusion must include a clear recommendation."
        ),
        expected_output=(
            "A complete Markdown investment memo starting with '# Executive Summary' "
            "and containing all 5 section headers in order. "
            "Each section must contain real written content — not placeholders. "
            "The memo must end after the Conclusion section. "
            "NO JSON. NO code blocks. NO function call syntax. NO delegation blocks. "
            "NO 'The Macro Risk Analyzer tool response:' lines. "
            "Return ONLY the Markdown text."
        ),
        agent=lead_analyst,
        context=[quant_task, fundamental_task, financial_task]
    )

    return quant_task, fundamental_task, financial_task, synthesis_task
