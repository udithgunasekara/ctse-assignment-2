import argparse
import os
import sys
import logging
import time
from crewai import Crew, Process
from agents import create_agents
from tasks import create_tasks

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

def save_intermediate_outputs(tasks, ticker, logger):
    intermediate_dir = os.path.join("output", "intermediate")
    os.makedirs(intermediate_dir, exist_ok=True)
    
    task_names = ["1_Quant", "2_Fundamental", "3_Financial", "4_Synthesis"]
    
    for i, t in enumerate(tasks):
        if hasattr(t, 'output') and t.output:
            out_path = os.path.join(intermediate_dir, f"{ticker}_{task_names[i]}.txt")
            with open(out_path, "w", encoding="utf-8") as f:
                # Based on CrewAI version, task.output might be an object
                f.write(str(t.output.raw_output if hasattr(t.output, 'raw_output') else t.output))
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

    print(f"[*] Initializing Pipeline for {ticker} using model {args.model}...")
    start_time = time.time()

    quant_agent, fundamental_agent, financial_agent, lead_analyst = create_agents(llm_model=args.model)
    quant_task, fundamental_task, financial_task, synthesis_task = create_tasks(
        quant_agent, fundamental_agent, financial_agent, lead_analyst, ticker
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

    # Save Final Output
    output_dir = "output"
    os.makedirs(output_dir, exist_ok=True)
    output_filepath = os.path.join(output_dir, f"Final_Investment_Memo_{ticker}.md")
    
    with open(output_filepath, "w", encoding="utf-8") as f:
        # In modern CrewAI, `result` contains the final string output implicitly or explicitly
        f.write(str(result))

    logger.info(f"Final output generated and saved to {output_filepath}")
    print(f"[*] Pipeline Complete! Report saved to {output_filepath}")

if __name__ == "__main__":
    main()
