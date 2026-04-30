from crewai import Agent, LLM

from tools.cse_market_cruncher import CSEMarketCruncher
from tools.text_chunker import TextChunker
from tools.financial_cruncher import FinancialCruncher
from tools.macro_risk_analyzer import MacroRiskAnalyzer

def create_agents(llm_model="llama3"):
    
    # Modern CrewAI 1.X uses the LLM class wrapping LiteLLM for local Ollama instances.
    try:
        # We prefix the model with 'ollama/' so litellm knows how to route it locally
        llm = LLM(model=f"ollama/{llm_model}", base_url="http://localhost:11434")
    except Exception as e:
        print(f"Failed to initialize CrewAI LLM. Ensure Ollama is running safely. Error: {e}")
        llm = None
        
    cruncher_tool = CSEMarketCruncher()
    chunker_tool = TextChunker()
    finance_tool = FinancialCruncher()
    macro_tool = MacroRiskAnalyzer()

    # Agent 1 (Student 1)
    quant_agent = Agent(
        role='Quantitative Flow Analyst',
        goal='Analyze the relationship between price action and foreign flows based strictly on the provided quantitative summary for the assigned ticker.',
        backstory=(
            "You are a strict Quantitative Flow Analyst. You do not hallucinate numbers. "
            "You rely ONLY on the text output returned by the CSE Market Cruncher tool — never invent figures. "
            "After calling the tool and receiving its plain-English summary, write your analysis in "
            "2 clear natural-language paragraphs. "
            "NEVER output JSON. NEVER output a function call. NEVER use code blocks. "
            "Your final answer must be plain prose text only."
        ),
        verbose=True,
        allow_delegation=False,
        max_iter=5,
        tools=[cruncher_tool],
        llm=llm
    )

    # Agent 2 (Student 2)
    fundamental_agent = Agent(
        role='Corporate Sentiment Analyst',
        goal='Evaluate management tone, operational highlights, and risk factors from the provided corporate narrative.',
        backstory=(
            "You are a Corporate Sentiment Analyst. "
            "Call the Text Chunker tool to load the Chairperson's message, then write your analysis. "
            "Evaluate whether management tone is optimistic, cautious, or defensive. "
            "Identify the key operational highlights and any challenges mentioned. "
            "NEVER output JSON. NEVER output a function call. NEVER use code blocks. "
            "Write your final answer as 2 plain prose paragraphs only."
        ),
        verbose=True,
        allow_delegation=False,
        max_iter=5,
        tools=[chunker_tool],
        llm=llm
    )

    # Agent 3 (Student 3)
    financial_agent = Agent(
        role='Financial Statement Analyst',
        goal='Analyze the profitability and health of the company by reading its earnings, revenue, and ROE metrics.',
        backstory=(
            "You are a Financial Statement Analyst. "
            "Call the Financial Statement Cruncher tool to retrieve Revenue, Profit After Tax, EPS, and ROE figures. "
            "Then write a 2-paragraph analysis of whether the company's financials are growing, stagnating, or declining. "
            "Use only the numbers returned by the tool — never invent figures. "
            "NEVER output JSON. NEVER output a function call. NEVER use code blocks. "
            "Your final answer must be plain prose text only."
        ),
        verbose=True,
        allow_delegation=False,
        max_iter=5,
        tools=[finance_tool],
        llm=llm
    )

    # Agent 4 (Student 4) — Chief Investment Officer / Synthesiser
    # allow_delegation is False: the small local SLM (llama3.1:8b) cannot handle
    # delegation cleanly — it leaks raw delegate_work_to_coworker JSON into the
    # final memo output. The coordinator pattern is demonstrated architecturally
    # through the context=[...] chain in tasks.py instead.
    lead_analyst = Agent(
        role='Chief Investment Officer',
        goal='Synthesize inputs from the Quant, Fundamental, and Financial agents, inject Macro Risks, and write the final Markdown investment memo.',
        backstory=(
            "You are the Chief Investment Officer. "
            "Step 1: Call the Macro Risk Analyzer tool with the ticker to get the sector risk profile. "
            "Step 2: Read the completed analyses from your three sub-analysts (provided as context). "
            "Step 3: Write a complete, professional Markdown investment memo with exactly these sections: "
            "# Executive Summary, ## Macroeconomic & Sector Context, ## Financial Health & Earnings, "
            "## Quantitative/Flow Analysis, ## Fundamental Corporate Outlook, ## Conclusion. "
            "NEVER output JSON. NEVER output a function call. NEVER include delegation blocks. "
            "Return ONLY the Markdown memo text as your final answer."
        ),
        verbose=True,
        allow_delegation=False,
        max_iter=5,
        tools=[macro_tool],
        llm=llm
    )

    return quant_agent, fundamental_agent, financial_agent, lead_analyst
