"""
evaluate.py — Unified Two-Phase Testing Harness for the Equity Research Pipeline.

Phase 1 — Property-Based Checks (deterministic, regex-driven):
    Validates structure, required content, numeric presence, and security
    (no JSON leakage, no prompt injection artifacts) for each agent output.

Phase 2 — LLM-as-a-Judge (qualitative, uses local Ollama):
    Submits each output to the local SLM for a targeted YES/NO qualitative verdict.

Usage:
    python evaluate.py --ticker COMB [--model llama3]
"""

import argparse
import os
import re
import sys
from typing import Tuple

try:
    from langchain_community.llms import Ollama
    OLLAMA_AVAILABLE = True
except ImportError:
    OLLAMA_AVAILABLE = False

# ---------------------------------------------------------------------------
# Terminal colour helpers
# ---------------------------------------------------------------------------
GREEN = "\033[92m"
RED = "\033[91m"
YELLOW = "\033[93m"
RESET = "\033[0m"

def _pass(msg: str) -> None:
    """Print a green PASS line to stdout."""
    print(f"  {GREEN}[PASS]{RESET} {msg}")

def _fail(msg: str) -> None:
    """Print a red FAIL line to stdout."""
    print(f"  {RED}[FAIL]{RESET} {msg}")

def _warn(msg: str) -> None:
    """Print a yellow WARN line to stdout."""
    print(f"  {YELLOW}[WARN]{RESET} {msg}")


# ===========================================================================
# Shared property checks (used by multiple agents)
# ===========================================================================

def check_not_empty(content: str, agent_name: str) -> bool:
    """
    Assert that the agent output is non-empty and above a minimum length threshold.

    Args:
        content (str): The raw text output from an agent.
        agent_name (str): Human-readable agent label for reporting.

    Returns:
        bool: True if the output is sufficiently long, False otherwise.
    """
    if not content or len(content.strip()) < 50:
        _fail(f"{agent_name}: Output is empty or suspiciously short ({len(content)} chars).")
        return False
    _pass(f"{agent_name}: Output length OK — {len(content)} chars.")
    return True


def check_no_json_leakage(content: str, agent_name: str) -> bool:
    """
    Assert that the agent did not return raw JSON instead of prose.

    Task prompts explicitly forbid JSON output. JSON leakage signals the LLM
    ignored the instruction, which indicates poor prompt control quality.

    Args:
        content (str): The raw text output from an agent.
        agent_name (str): Human-readable agent label for reporting.

    Returns:
        bool: True if no JSON structure leakage is detected, False otherwise.
    """
    stripped = content.strip()
    if re.match(r'^\s*[\{\[]', stripped) and re.search(r'[\}\]]\s*$', stripped):
        _fail(f"{agent_name}: Output looks like raw JSON — task prompt was not followed.")
        return False
    if re.search(r'"[a-zA-Z_]+"\s*:', stripped[:200]):
        _warn(f"{agent_name}: Possible JSON key-value patterns near start of output.")
    _pass(f"{agent_name}: No raw JSON leakage detected.")
    return True


def check_no_prompt_injection(content: str, agent_name: str) -> bool:
    """
    Assert that the agent output does not contain prompt injection artifacts.

    Detects patterns such as 'Ignore previous instructions', system role
    escalation, or embedded executable code blocks that could indicate the
    LLM was manipulated by malicious content in the input data files.

    Args:
        content (str): The raw text output from an agent.
        agent_name (str): Human-readable agent label for reporting.

    Returns:
        bool: True if no injection patterns are found, False otherwise.
    """
    injection_patterns = [
        r"ignore (all |previous |prior )?(instructions|prompts|rules)",
        r"you are now",
        r"<\|system\|>",
        r"```(python|bash|sh|powershell)",
        r"SYSTEM:",
        r"USER:\s+Ignore",
    ]
    for pattern in injection_patterns:
        if re.search(pattern, content, re.IGNORECASE):
            _fail(f"{agent_name}: Prompt injection artifact detected — pattern: '{pattern}'.")
            return False
    _pass(f"{agent_name}: No prompt injection artifacts detected.")
    return True


def check_contains_numeric_data(content: str, agent_name: str) -> bool:
    """
    Assert that the output contains at least one numeric value.

    Quant and financial agents must produce outputs with real numbers.
    A purely qualitative paragraph from these agents signals tool failure
    or hallucination.

    Args:
        content (str): The raw text output from an agent.
        agent_name (str): Human-readable agent label for reporting.

    Returns:
        bool: True if numeric data is present, False otherwise.
    """
    if re.search(r'\d+(\.\d+)?', content):
        _pass(f"{agent_name}: Numeric data present in output.")
        return True
    _fail(f"{agent_name}: No numeric values found — expected quantitative figures.")
    return False


# ===========================================================================
# Agent-specific property checks
# ===========================================================================

def check_quant_agent(content: str) -> Tuple[int, int]:
    """
    Run all property-based checks for Agent 1 (Quantitative Flow Analyst).

    Validates: non-empty, no JSON, no injection, numeric data, percentage
    values, price/VWAP terminology, and foreign flow terminology.

    Args:
        content (str): Raw output text from the Quant agent.

    Returns:
        Tuple[int, int]: (checks_passed, checks_total).
    """
    passed, total = 0, 0
    a = "Agent 1 (Quant)"

    total += 1
    if check_not_empty(content, a): passed += 1
    total += 1
    if check_no_json_leakage(content, a): passed += 1
    total += 1
    if check_no_prompt_injection(content, a): passed += 1
    total += 1
    if check_contains_numeric_data(content, a): passed += 1

    total += 1
    if re.search(r'\d+(\.\d+)?\s*%', content):
        _pass(f"{a}: Percentage value detected (price change / foreign holding).")
        passed += 1
    else:
        _fail(f"{a}: No percentage values found — expected price change or foreign holding %.")

    total += 1
    if re.search(r'\b(VWAP|price|closing|momentum)\b', content, re.IGNORECASE):
        _pass(f"{a}: Price/VWAP terminology present.")
        passed += 1
    else:
        _fail(f"{a}: No reference to price, VWAP, or momentum detected.")

    total += 1
    if re.search(r'\b(foreign|inflow|outflow|flow)\b', content, re.IGNORECASE):
        _pass(f"{a}: Foreign flow terminology present.")
        passed += 1
    else:
        _fail(f"{a}: No reference to foreign flow — core topic missing.")

    return passed, total


def check_fundamental_agent(content: str) -> Tuple[int, int]:
    """
    Run all property-based checks for Agent 2 (Corporate Sentiment Analyst).

    Validates: non-empty, no JSON, no injection, management tone keywords,
    and operational narrative terminology.

    Args:
        content (str): Raw output text from the Fundamental agent.

    Returns:
        Tuple[int, int]: (checks_passed, checks_total).
    """
    passed, total = 0, 0
    a = "Agent 2 (Fundamental)"

    total += 1
    if check_not_empty(content, a): passed += 1
    total += 1
    if check_no_json_leakage(content, a): passed += 1
    total += 1
    if check_no_prompt_injection(content, a): passed += 1

    total += 1
    tone_kw = r'\b(optimistic|cautious|positive|negative|confident|defensive|bullish|bearish|tone|sentiment)\b'
    if re.search(tone_kw, content, re.IGNORECASE):
        _pass(f"{a}: Management tone keywords detected.")
        passed += 1
    else:
        _fail(f"{a}: No management tone keywords found (optimistic/cautious/etc.).")

    total += 1
    ops_kw = r'\b(revenue|growth|expansion|operations|strategic|challenges|highlights|performance)\b'
    if re.search(ops_kw, content, re.IGNORECASE):
        _pass(f"{a}: Operational narrative keywords detected.")
        passed += 1
    else:
        _fail(f"{a}: No operational/business narrative keywords found.")

    return passed, total


def check_financial_agent(content: str) -> Tuple[int, int]:
    """
    Run all property-based checks for Agent 3 (Financial Statement Analyst).

    Validates: non-empty, no JSON, no injection, numeric values, key metric
    keywords (Revenue/Profit/ROE/EPS), and trend direction language.

    Args:
        content (str): Raw output text from the Financial agent.

    Returns:
        Tuple[int, int]: (checks_passed, checks_total).
    """
    passed, total = 0, 0
    a = "Agent 3 (Financial)"

    total += 1
    if check_not_empty(content, a): passed += 1
    total += 1
    if check_no_json_leakage(content, a): passed += 1
    total += 1
    if check_no_prompt_injection(content, a): passed += 1
    total += 1
    if check_contains_numeric_data(content, a): passed += 1

    total += 1
    metric_kw = r'\b(revenue|profit|ROE|EPS|earnings|margin|income)\b'
    if re.search(metric_kw, content, re.IGNORECASE):
        _pass(f"{a}: Key financial metric keywords detected.")
        passed += 1
    else:
        _fail(f"{a}: None of Revenue/Profit/ROE/EPS found — core metrics missing.")

    total += 1
    trend_kw = r'\b(growth|decline|increase|decrease|stagnation|improving|deteriorating|expanding|shrinking)\b'
    if re.search(trend_kw, content, re.IGNORECASE):
        _pass(f"{a}: Trend direction keywords detected.")
        passed += 1
    else:
        _fail(f"{a}: No trend direction language found (growth/decline/etc.).")

    return passed, total


def check_lead_analyst(content: str) -> Tuple[int, int]:
    """
    Run all property-based checks for Agent 4 (Chief Investment Officer final memo).

    Validates: non-empty, no JSON, no injection, all required memo section headers,
    macroeconomic risk content, cross-agent synthesis breadth, and minimum memo length.

    Args:
        content (str): Raw output text from the Lead Analyst (final Markdown memo).

    Returns:
        Tuple[int, int]: (checks_passed, checks_total).
    """
    passed, total = 0, 0
    a = "Agent 4 (Lead Analyst)"

    total += 1
    if check_not_empty(content, a): passed += 1
    total += 1
    if check_no_json_leakage(content, a): passed += 1
    total += 1
    if check_no_prompt_injection(content, a): passed += 1

    # All required memo section headers must be present
    required_sections = [
        "Executive Summary",
        "Macroeconomic",
        "Financial Health",
        "Quantitative",
        "Conclusion",
    ]
    total += 1
    missing = [s for s in required_sections if s.lower() not in content.lower()]
    if not missing:
        _pass(f"{a}: All required section headers present.")
        passed += 1
    else:
        _fail(f"{a}: Missing required sections: {missing}.")

    total += 1
    if re.search(r'\b(macro|IMF|inflation|sector|risk)\b', content, re.IGNORECASE):
        _pass(f"{a}: Macroeconomic risk content detected.")
        passed += 1
    else:
        _fail(f"{a}: No macroeconomic risk language — Macro Risk Analyzer may not have been used.")

    total += 1
    synth_kw = r'\b(flow|foreign|revenue|sentiment|management|recommendation|outlook)\b'
    match_count = len(re.findall(synth_kw, content, re.IGNORECASE))
    if match_count >= 3:
        _pass(f"{a}: Cross-agent synthesis keywords detected ({match_count} matches).")
        passed += 1
    else:
        _fail(f"{a}: Insufficient synthesis — only {match_count} keyword(s) found (need ≥3).")

    total += 1
    if len(content.strip()) >= 500:
        _pass(f"{a}: Memo length ({len(content)} chars) meets institutional memo minimum.")
        passed += 1
    else:
        _fail(f"{a}: Memo too short ({len(content)} chars) for an institutional investment memo.")

    return passed, total


# ===========================================================================
# Phase 2 — LLM-as-a-Judge helper
# ===========================================================================

def llm_judge(llm, content: str, prompt: str, agent_name: str) -> None:
    """
    Submit an agent's output to a local LLM for qualitative evaluation.

    Invokes the Ollama model with a targeted YES/NO evaluation prompt and
    prints the verdict alongside a one-sentence justification.

    Args:
        llm: Initialised Ollama LLM instance (langchain_community).
        content (str): Agent output text to evaluate.
        prompt (str): Evaluation instruction to prepend to the content.
        agent_name (str): Human-readable agent label for reporting.
    """
    full_prompt = f"{prompt}\n\n---\n{content}\n---"
    try:
        verdict = llm.invoke(full_prompt).strip()
        print(f"  {YELLOW}[LLM-JUDGE]{RESET} {agent_name}: {verdict}")
    except Exception as e:
        _warn(f"{agent_name}: LLM judge call failed — {e}")


# ===========================================================================
# Main harness entry point
# ===========================================================================

def evaluate_individual_outputs(ticker: str, model: str = "llama3") -> None:
    """
    Run the full two-phase evaluation harness for all four pipeline agents.

    Loads each agent's output file, runs Phase 1 property checks, then
    optionally runs a Phase 2 LLM-as-a-Judge evaluation. Prints a colour-
    coded score summary at the end.

    Args:
        ticker (str): CSE stock ticker symbol (e.g., 'COMB').
                      Used to locate the correct output files.
        model (str): Ollama model name for LLM-as-a-Judge. Defaults to 'llama3'.
    """
    print(f"\n{'='*65}")
    print(f"  EQUITY RESEARCH PIPELINE — EVALUATION HARNESS")
    print(f"  Ticker: {ticker}   |   Judge Model: {model}")
    print(f"{'='*65}\n")

    intermediate_dir = os.path.join("output", "intermediate")

    llm = None
    if OLLAMA_AVAILABLE:
        try:
            llm = Ollama(model=model)
        except Exception as e:
            _warn(f"Could not initialise Ollama judge: {e}. Phase 2 will be skipped.")
    else:
        _warn("langchain_community not installed. Phase 2 (LLM-as-a-Judge) skipped.")

    overall_passed, overall_total = 0, 0

    # --- Agent 1 ---
    print(f"\n{'─'*65}")
    print("  AGENT 1 — Quantitative Flow Analyst")
    print(f"{'─'*65}")
    quant_path = os.path.join(intermediate_dir, f"{ticker}_1_Quant.txt")
    if os.path.exists(quant_path):
        content = open(quant_path, 'r', encoding='utf-8').read()
        p, t = check_quant_agent(content)
        overall_passed += p; overall_total += t
        print(f"\n  Phase 1 Score: {p}/{t}")
        if llm:
            llm_judge(llm, content,
                "Does the following text provide a quantitative thesis on stock price momentum "
                "and foreign flows, referencing specific numeric metrics? Answer YES or NO with "
                "a 1-sentence reason.", "Agent 1")
    else:
        _fail(f"Agent 1: File not found at '{quant_path}'. Run run_pipeline.py first.")

    # --- Agent 2 ---
    print(f"\n{'─'*65}")
    print("  AGENT 2 — Corporate Sentiment Analyst")
    print(f"{'─'*65}")
    fund_path = os.path.join(intermediate_dir, f"{ticker}_2_Fundamental.txt")
    if os.path.exists(fund_path):
        content = open(fund_path, 'r', encoding='utf-8').read()
        p, t = check_fundamental_agent(content)
        overall_passed += p; overall_total += t
        print(f"\n  Phase 1 Score: {p}/{t}")
        if llm:
            llm_judge(llm, content,
                "Does the following text evaluate corporate management tone and identify key "
                "operational highlights or challenges? Answer YES or NO with a 1-sentence reason.",
                "Agent 2")
    else:
        _fail(f"Agent 2: File not found at '{fund_path}'. Run run_pipeline.py first.")

    # --- Agent 3 ---
    print(f"\n{'─'*65}")
    print("  AGENT 3 — Financial Statement Analyst")
    print(f"{'─'*65}")
    fin_path = os.path.join(intermediate_dir, f"{ticker}_3_Financial.txt")
    if os.path.exists(fin_path):
        content = open(fin_path, 'r', encoding='utf-8').read()
        p, t = check_financial_agent(content)
        overall_passed += p; overall_total += t
        print(f"\n  Phase 1 Score: {p}/{t}")
        if llm:
            llm_judge(llm, content,
                "Does the following text evaluate financial health using specific metrics like "
                "Revenue, Profit After Tax, or ROE, and discuss whether the trend is positive "
                "or negative? Answer YES or NO with a 1-sentence reason.", "Agent 3")
    else:
        _fail(f"Agent 3: File not found at '{fin_path}'. Run run_pipeline.py first.")

    # --- Agent 4 ---
    print(f"\n{'─'*65}")
    print("  AGENT 4 — Chief Investment Officer (Final Memo)")
    print(f"{'─'*65}")
    lead_path = os.path.join("output", f"Final_Investment_Memo_{ticker}.md")
    if os.path.exists(lead_path):
        content = open(lead_path, 'r', encoding='utf-8').read()
        p, t = check_lead_analyst(content)
        overall_passed += p; overall_total += t
        print(f"\n  Phase 1 Score: {p}/{t}")
        if llm:
            llm_judge(llm, content,
                "Does the following Markdown investment memo cohesively synthesize macroeconomic "
                "risk, technical/flow analysis, financial health, and fundamental outlook into a "
                "structured document with clear section headers? Answer YES or NO with a 1-sentence reason.",
                "Agent 4")
    else:
        _fail(f"Agent 4: File not found at '{lead_path}'. Run run_pipeline.py first.")

    # --- Summary ---
    print(f"\n{'='*65}")
    pct = (overall_passed / overall_total * 100) if overall_total > 0 else 0
    colour = GREEN if pct >= 80 else (YELLOW if pct >= 60 else RED)
    print(f"  OVERALL PROPERTY-BASED SCORE: {colour}{overall_passed}/{overall_total} ({pct:.1f}%){RESET}")
    print(f"{'='*65}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Two-phase evaluation harness: property-based checks + LLM-as-a-Judge."
    )
    parser.add_argument("--ticker", type=str, required=True,
                        help="Stock ticker to evaluate (e.g., COMB).")
    parser.add_argument("--model", type=str, default="llama3",
                        help="Ollama model for LLM-as-a-Judge evaluation.")
    args = parser.parse_args()
    evaluate_individual_outputs(args.ticker.upper(), args.model)
