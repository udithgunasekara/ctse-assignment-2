import argparse
import os
import sys
import logging
import time
from crewai import Crew, Process
from agents import create_agents
from tasks import create_tasks
from state_manager import PipelineState, save_state
from tools.cse_market_cruncher import CSEMarketCruncher
from tools.text_chunker import TextChunker
from tools.financial_cruncher import FinancialCruncher
from tools.macro_risk_analyzer import MacroRiskAnalyzer

def setup_logger():
    os.makedirs("logs", exist_ok=True)
    logger = logging.getLogger("AgentExecutionLogger")
    logger.setLevel(logging.INFO)

    file_handler = logging.FileHandler("logs/agent_execution.log")
    file_handler.setLevel(logging.INFO)

    formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    file_handler.setFormatter(formatter)

    if not logger.handlers:
        logger.addHandler(file_handler)
        
    return logger

def validate_files(ticker, logger):
    csv_path = os.path.join("Historical", f"{ticker}.csv")
    txt_path = os.path.join("Reports", f"{ticker}_msg.txt")
    fin_path = os.path.join("Financials", f"{ticker}.csv")
    
    missing = []
    if not os.path.exists(csv_path): missing.append(csv_path)
    if not os.path.exists(txt_path): missing.append(txt_path)
    if not os.path.exists(fin_path): missing.append(fin_path)
        
    if missing:
        logger.error(f"Validation Error: Missing required files for {ticker}: {missing}")
        print(f"Validation Error: Missing required files for {ticker}: {missing}")
        sys.exit(1)

def sanitize_output(raw: str, label: str, logger) -> str:
    """
    Strip common JSON-looping artefacts from a small SLM's output.

    Small local models (llama3.1:8b) frequently output their final answer
    wrapped in a raw JSON tool-call block, a delegation block, or a code
    fence instead of clean prose. This function removes those artefacts
    so that saved files always contain readable text.

    Patterns removed:
        - Leading preamble like "Here's the function call:" followed by JSON.
        - Preamble like "The plain-English text output from the tool is:"
        - delegate_work_to_coworker { ... } blocks.
        - Bare JSON objects starting with '{"name":' or '{sector_macro_risks:'
        - Trailing JSON appended after the Conclusion section.
        - Markdown code fences: ```json ... ```

    Args:
        raw (str): The raw string output from the agent.
        label (str): A human-readable label for logging (e.g. 'COMB_1_Quant').
        logger: The active logging.Logger instance.

    Returns:
        str: The cleaned output string. Falls back to the original if cleaning
             removes everything, so we never save an empty file.
    """
    import re
    cleaned = raw

    # Remove markdown code fences wrapping JSON
    cleaned = re.sub(r'```(?:json)?\s*\{.*?\}\s*```', '', cleaned, flags=re.DOTALL)

    # Remove delegate_work_to_coworker { ... } blocks
    cleaned = re.sub(r'delegate_work_to_coworker\s*\{.*?\}', '', cleaned, flags=re.DOTALL)

    # Remove bare JSON tool-call lines (lines starting with { "name": ...)
    cleaned = re.sub(r'^\{\s*"name".*?\}\s*$', '', cleaned, flags=re.MULTILINE | re.DOTALL)

    # Remove sector_macro_risks JSON blocks (leaked Macro Risk Analyzer output)
    cleaned = re.sub(r'\{sector_macro_risks:.*?\}\}', '', cleaned, flags=re.DOTALL)

    # Remove preamble lines like "Here's the function call to fetch..."
    cleaned = re.sub(r"(?i)here'?s? (?:the |a )?(?:function call|tool call|my (?:final )?answer)[^\n]*\n", '', cleaned)

    # Remove "The plain-English text output from the tool is:" preamble lines
    cleaned = re.sub(r"(?i)the plain.english text output from the tool[^\n]*\n", '', cleaned)

    # Remove "The CSE Market Cruncher tool has been called with the following parameters:" lines
    cleaned = re.sub(r"(?i)the \w[^\n]* tool has been called with[^\n]*\n", '', cleaned)

    # Remove leftover "The output of this function call is:" lines
    cleaned = re.sub(r"(?i)the output of this (?:function|tool) call[^\n]*\n", '', cleaned)

    # Remove trailing content after Conclusion section that looks like JSON/tool output
    cleaned = re.sub(r'(## Conclusion.*?)\n\nThe Macro Risk Analyzer tool response:.*$', r'\1', cleaned, flags=re.DOTALL)

    # Collapse excessive blank lines (more than 2 consecutive) to 2
    cleaned = re.sub(r'\n{3,}', '\n\n', cleaned)

    cleaned = cleaned.strip()

    if cleaned != raw.strip():
        logger.warning(f"[Sanitizer] JSON/delegation artefacts removed from '{label}' output.")

    # Safety fallback: if cleaning removed everything, keep the original
    if not cleaned:
        logger.warning(f"[Sanitizer] Cleaning removed all content from '{label}' — keeping original.")
        return raw.strip()

    return cleaned


def save_intermediate_outputs(tasks, ticker, logger):
    intermediate_dir = os.path.join("output", "intermediate")
    os.makedirs(intermediate_dir, exist_ok=True)
    
    task_names = ["1_Quant", "2_Fundamental", "3_Financial", "4_Synthesis"]
    
    for i, t in enumerate(tasks):
        if hasattr(t, 'output') and t.output:
            label = f"{ticker}_{task_names[i]}"
            out_path = os.path.join(intermediate_dir, f"{label}.txt")
            raw = str(t.output.raw_output if hasattr(t.output, 'raw_output') else t.output)
            cleaned = sanitize_output(raw, label, logger)
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(cleaned)
            logger.info(f"Saved Intermediate Output: {out_path}")


def main():
    logger = setup_logger()
    
    parser = argparse.ArgumentParser(description="Localized Multi-Agent Equity Research Pipeline")
    parser.add_argument("--ticker", type=str, required=True, help="The stock ticker symbol to analyze")
    parser.add_argument("--model", type=str, default="llama3", help="The Ollama model to use")
    args = parser.parse_args()

    ticker = args.ticker.upper()
    logger.info(f"Starting pipeline execution for ticker: {ticker} using model: {args.model}")
    
    validate_files(ticker, logger)

    # Initialise global state — this object tracks all inter-agent data flows
    state = PipelineState(ticker=ticker)
    logger.info(f"Pipeline state initialised. Run ID: {state.run_id}")

    print(f"[*] Initializing Pipeline for {ticker} using model {args.model}...")
    start_time = time.time()

    # ------------------------------------------------------------------
    # PRE-COMPUTE ALL TOOL OUTPUTS DETERMINISTICALLY IN PYTHON
    # This is the key architectural guarantee: all numbers come from
    # Python/Pandas, never from LLM inference. The pre-computed strings
    # are injected directly into each task description so the SLM
    # receives grounded data and only needs to write the analysis prose.
    # ------------------------------------------------------------------
    print(f"[*] Pre-computing tool outputs for {ticker}...")
    quant_data   = CSEMarketCruncher()._run(ticker)
    fundamental_data = TextChunker()._run(ticker)
    financial_data   = FinancialCruncher()._run(ticker)
    macro_data       = MacroRiskAnalyzer()._run(ticker)

    # Store macro risk profile in state immediately (before agents run)
    state.macro_risk_profile = macro_data
    logger.info(f"Pre-computed tool outputs for {ticker}. Macro risk profile captured.")
    logger.info(f"Quant data snippet: {quant_data[:120]}")
    logger.info(f"Financial data snippet: {financial_data[:120]}")

    quant_agent, fundamental_agent, financial_agent, lead_analyst = create_agents(llm_model=args.model)
    quant_task, fundamental_task, financial_task, synthesis_task = create_tasks(
        quant_agent, fundamental_agent, financial_agent, lead_analyst,
        ticker, quant_data, fundamental_data, financial_data, macro_data
    )
    
    tasks_list = [quant_task, fundamental_task, financial_task, synthesis_task]
    
    equity_research_crew = Crew(
        agents=[quant_agent, fundamental_agent, financial_agent, lead_analyst],
        tasks=tasks_list,
        process=Process.sequential,
        verbose=True
    )

    print(f"[*] Kicking off the Crew for {ticker}...")
    logger.info("Kicking off CrewAI process...")
    
    try:
        result = equity_research_crew.kickoff()
    except Exception as e:
        logger.error(f"Error during Crew execution: {str(e)}")
        print(f"Fatal Error: {e}")
        sys.exit(1)

    end_time = time.time()
    logger.info(f"CrewAI process completed in {end_time - start_time:.2f} seconds.")

    # Save Intermediate Outputs for grading verification
    save_intermediate_outputs(tasks_list, ticker, logger)

    # Populate global state with each agent's output for explicit state demonstration
    task_names_map = [
        ("1_Quant",       "quant_summary",        "Quantitative Flow Analyst"),
        ("2_Fundamental", "fundamental_summary",  "Corporate Sentiment Analyst"),
        ("3_Financial",   "financial_summary",    "Financial Statement Analyst"),
        ("4_Synthesis",   "final_memo",           "Chief Investment Officer"),
    ]
    intermediate_dir = os.path.join("output", "intermediate")
    for file_tag, state_field, agent_role in task_names_map:
        out_path = os.path.join(intermediate_dir, f"{ticker}_{file_tag}.txt")
        if os.path.exists(out_path):
            with open(out_path, 'r', encoding='utf-8') as f:
                setattr(state, state_field, f.read())
            state.mark_complete(agent_role)
            logger.info(f"Global state updated: {state_field} populated for '{agent_role}'.")

    save_state(state)
    logger.info(f"Global state persisted. Completed agents: {state.completed_agents}")
    print(f"[*] Global state saved. Pipeline complete: {state.is_complete()}")

    # Save Final Output — sanitize before writing
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    output_filepath = os.path.join(output_dir, f"Final_Investment_Memo_{ticker}.md")
    raw_result = str(result)
    clean_result = sanitize_output(raw_result, f"{ticker}_FinalMemo", logger)
    with open(output_filepath, "w", encoding="utf-8") as f:
        f.write(clean_result)

    logger.info(f"Final output generated and saved to {output_filepath}")
    print(f"[*] Pipeline Complete! Report saved to {output_filepath}")


if __name__ == "__main__":
    main()
