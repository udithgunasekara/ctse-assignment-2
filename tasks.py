from crewai import Task

def create_tasks(quant_agent, fundamental_agent, financial_agent, lead_analyst, ticker):

    # Task 1 (Student 1)
    quant_task = Task(
        description=(
            f"Use the CSE Market Cruncher tool to fetch the mathematical summary for {ticker}. "
            "Analyze the output to identify technical trends, price momentum vs VWAP, "
            "and map it against the net foreign flow. Highlight any bullish or bearish divergences."
        ),
        expected_output="A 1-2 paragraph technical and flow thesis. CRITICAL: Return ONLY raw natural language text. DO NOT output JSON. DO NOT wrap your answer in a dictionary.",
        agent=quant_agent
    )

    # Task 2 (Student 2)
    fundamental_task = Task(
        description=(
            f"Use the Text Chunker tool to fetch the Chairperson's message or interim "
            f"narrative for {ticker}. Evaluate the management tone, identify key operational "
            "highlights, and list internal challenges mentioned in the text."
        ),
        expected_output="A 1-2 paragraph corporate sentiment narrative and operational thesis. CRITICAL: Return ONLY raw natural language text. DO NOT output JSON.",
        agent=fundamental_agent
    )

    # Task 3 (Student 3)
    financial_task = Task(
        description=(
            f"Use the Financial Statement Cruncher tool to retrieve recent metrics for {ticker}. "
            "Look specifically at Revenue, Profit After Tax, and ROE over the last 4 quarters. "
            "Determine if there is a pattern of growth, stagnation, or decline."
        ),
        expected_output="A 1-2 paragraph hard analysis on financial health and earnings trajectory. CRITICAL: Return ONLY raw natural language text. DO NOT output JSON.",
        agent=financial_agent
    )

    # Task 4 (Student 4)
    synthesis_task = Task(
        description=(
            f"First, use the Macro Risk Analyzer tool to fetch the sector risk profile for {ticker}. "
            f"Then, review the completed analyses from the Quant, Fundamental, and Financial agents. "
            "Draft a cohesive final investment memo for the stock. "
            "The memo must explicitly evaluate the Macro Risk against the Financial, Quant, and Corporate summaries.\n"
            "Include the following sections:\n"
            "- Executive Summary\n"
            "- Macroeconomic & Sector Context\n"
            "- Financial Health & Earnings\n"
            "- Quantitative/Flow Analysis\n"
            "- Fundamental Corporate Outlook\n"
            "- Conclusion"
        ),
        expected_output="A final, institutional-grade Markdown investment memo formatted clearly with headers. CRITICAL: Return RAW MARKDOWN TEXT. DO NOT OUTPUT JSON. DO NOT output code blocks.",
        agent=lead_analyst,
        context=[quant_task, fundamental_task, financial_task]
    )

    return quant_task, fundamental_task, financial_task, synthesis_task
