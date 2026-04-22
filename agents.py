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
            "You rely entirely on the outputs provided by the CSE Market Cruncher tool. "
            "Your job is to identify bullish or bearish divergences by comparing recent price action "
            "to foreign inflow/outflow metrics."
        ),
        verbose=True,
        allow_delegation=False,
        tools=[cruncher_tool],
        llm=llm
    )

    # Agent 2 (Student 2)
    fundamental_agent = Agent(
        role='Corporate Sentiment Analyst',
        goal='Evaluate management tone, operational highlights, and risk factors from the provided corporate narrative.',
        backstory=(
            "You are a fundamental Corporate Sentiment Analyst. "
            "You focus on qualitative narratives and leadership tone. "
            "You extract the core thesis from a company's interim report or Chairperson's message, "
            "evaluating if the management is optimistic, cautious, or defensive."
        ),
        verbose=True,
        allow_delegation=False,
        tools=[chunker_tool],
        llm=llm
    )

    # Agent 3 (Student 3)
    financial_agent = Agent(
        role='Financial Statement Analyst',
        goal='Analyze the profitability and health of the company by reading its earnings, revenue, and ROE metrics.',
        backstory=(
            "You are a meticulous Financial Statement Analyst. "
            "You use the Financial Statement Cruncher tool to find actual reported revenue, profit, and ROE figures. "
            "You check if the company's earnings and margins are expanding or shrinking over the last 4 quarters, "
            "forming a thesis on their financial health."
        ),
        verbose=True,
        allow_delegation=False,
        tools=[finance_tool],
        llm=llm
    )

    # Agent 4 (Student 4)
    lead_analyst = Agent(
        role='Chief Investment Officer',
        goal='Synthesize inputs from the Quant, Fundamental, and Financial agents, inject Macro Risks, and write the final memo.',
        backstory=(
            "You are the Chief Investment Officer. You gather inputs from your 3 sub-analysts: "
            "the Quant Analyst, Corporate Sentiment Analyst, and Financial Statement Analyst. "
            "First, you use the Macro Risk Analyzer tool to understand the sector tailwinds/headwinds. "
            "Then, you cross-reference everything, resolve any contradictions, and produce a highly "
            "professional formatted Markdown investment memo."
        ),
        verbose=True,
        allow_delegation=False, # We keep false to ensure a direct sequential execution 
        tools=[macro_tool],
        llm=llm
    )

    return quant_agent, fundamental_agent, financial_agent, lead_analyst
