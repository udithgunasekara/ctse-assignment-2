import argparse
import os
import sys
from langchain_community.llms import Ollama

def evaluate_individual_outputs(ticker, model="llama3"):
    print(f"[*] Starting Individual Grading Harness for {ticker}...")
    
    try:
        llm = Ollama(model=model)
    except Exception as e:
        print(f"Failed to initialize Ollama: {e}")
        sys.exit(1)

    intermediate_dir = os.path.join("output", "intermediate")
    
    # 1. Student 1: Quant Agent
    quant_path = os.path.join(intermediate_dir, f"{ticker}_1_Quant.txt")
    if os.path.exists(quant_path):
        content = open(quant_path, 'r', encoding='utf-8').read()
        eval_prompt = f"Does the following text provide a quantitative thesis on stock momentum and foreign flows? Answer YES or NO with a 1-sentence reason:\n\n{content}"
        print("\n=== Agent 1 (Quant) Output Evaluation ===")
        print(llm.invoke(eval_prompt).strip())
    else:
        print("\n=== Agent 1 (Quant) Output Evaluation ===\nFAIL: Output file not found.")

    # 2. Student 2: Fundamental Agent
    fund_path = os.path.join(intermediate_dir, f"{ticker}_2_Fundamental.txt")
    if os.path.exists(fund_path):
        content = open(fund_path, 'r', encoding='utf-8').read()
        eval_prompt = f"Does the following text evaluate corporate management tone and operational highlights? Answer YES or NO with a 1-sentence reason:\n\n{content}"
        print("\n=== Agent 2 (Fundamental) Output Evaluation ===")
        print(llm.invoke(eval_prompt).strip())
    else:
         print("\n=== Agent 2 (Fundamental) Output Evaluation ===\nFAIL: Output file not found.")

    # 3. Student 3: Financial Agent
    fin_path = os.path.join(intermediate_dir, f"{ticker}_3_Financial.txt")
    if os.path.exists(fin_path):
        content = open(fin_path, 'r', encoding='utf-8').read()
        eval_prompt = f"Does the following text evaluate financial health, metrics like Revenue/Profit, or ROE? Answer YES or NO with a 1-sentence reason:\n\n{content}"
        print("\n=== Agent 3 (Financial) Output Evaluation ===")
        print(llm.invoke(eval_prompt).strip())
    else:
         print("\n=== Agent 3 (Financial) Output Evaluation ===\nFAIL: Output file not found.")

    # 4. Student 4: Lead Analyst
    lead_path = os.path.join(os.getcwd(), "output", f"Final_Investment_Memo_{ticker}.md")
    if os.path.exists(lead_path):
        content = open(lead_path, 'r', encoding='utf-8').read()
        eval_prompt = f"Does the following Markdown memo synthesize macroeconomic risk, technical flows, financial health, and fundamental outlooks cohesively? Answer YES or NO with a 1-sentence reason:\n\n{content}"
        print("\n=== Agent 4 (Lead Analyst) Final Output Evaluation ===")
        print(llm.invoke(eval_prompt).strip())
    else:
         print("\n=== Agent 4 (Lead Analyst) Final Output Evaluation ===\nFAIL: Output file not found.")

    print("\n[*] Evaluation COMPLETE.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate the generated Intermediate & Final Memos")
    parser.add_argument("--ticker", type=str, required=True, help="The stock ticker symbol to evaluate")
    parser.add_argument("--model", type=str, default="llama3", help="The Ollama model to use for evaluation")
    args = parser.parse_args()
    
    evaluate_individual_outputs(args.ticker, args.model)
