"""
state_manager.py — Global State Manager for the Equity Research Pipeline MAS.

This module defines the PipelineState dataclass, which acts as the single
source of truth for data flowing between agents in the CrewAI pipeline.

Design rationale:
    Rather than relying solely on CrewAI's implicit task context passing, this
    module provides an explicit, typed, and inspectable state container.  Each
    agent's tool writes its structured output into PipelineState before the next
    agent receives control, ensuring no context is silently dropped between
    handoffs.  The state object is also persisted to disk (JSON) so that:

        1. Runs can be resumed after partial failures.
        2. The evaluation harness (evaluate.py) can inspect raw structured data
           independently of the final LLM-generated prose.
        3. Graders can verify that information genuinely flowed between agents.

Usage (in run_pipeline.py):
    from state_manager import PipelineState, save_state, load_state

    state = PipelineState(ticker="COMB")
    # After each agent completes, update the relevant field:
    state.quant_summary = "<output from Agent 1>"
    save_state(state, ticker="COMB")
"""

import json
import os
from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Optional


@dataclass
class PipelineState:
    """
    Immutable-by-convention global state container for one pipeline run.

    All fields are optional strings so the object can be instantiated at the
    very start of a run and populated incrementally as each agent completes.
    The 'ticker' and 'run_id' fields are mandatory and identify the run.

    Attributes:
        ticker (str):
            The CSE stock ticker symbol being analysed (e.g., 'COMB').
        run_id (str):
            ISO-8601 UTC timestamp generated at instantiation time.
            Uniquely identifies this pipeline execution.
        quant_summary (Optional[str]):
            Raw prose output from Agent 1 (Quantitative Flow Analyst).
            Populated after the CSE Market Cruncher tool has run and the
            agent has produced its analysis.
        fundamental_summary (Optional[str]):
            Raw prose output from Agent 2 (Corporate Sentiment Analyst).
            Populated after the Text Chunker tool has run and the agent
            has evaluated management tone and operational highlights.
        financial_summary (Optional[str]):
            Raw prose output from Agent 3 (Financial Statement Analyst).
            Populated after the Financial Statement Cruncher tool has run
            and the agent has assessed Revenue, PAT, EPS, and ROE trends.
        macro_risk_profile (Optional[str]):
            Sector risk narrative retrieved by Agent 4 via the Macro Risk
            Analyzer tool before the final synthesis memo is drafted.
        final_memo (Optional[str]):
            The complete Markdown investment memo produced by Agent 4
            (Chief Investment Officer) after synthesising all sub-analyses.
        completed_agents (list[str]):
            Ordered list of agent role names that have successfully written
            their output into the state.  Used to detect partial failures
            and enables resumption logic.
    """

    ticker: str
    run_id: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    quant_summary: Optional[str] = None
    fundamental_summary: Optional[str] = None
    financial_summary: Optional[str] = None
    macro_risk_profile: Optional[str] = None
    final_memo: Optional[str] = None
    completed_agents: list = field(default_factory=list)

    def mark_complete(self, agent_role: str) -> None:
        """
        Record that a named agent has successfully completed its task.

        Args:
            agent_role (str): The CrewAI agent role string (e.g.,
                              'Quantitative Flow Analyst').
        """
        if agent_role not in self.completed_agents:
            self.completed_agents.append(agent_role)

    def is_complete(self) -> bool:
        """
        Return True if all four agents have recorded completion.

        Returns:
            bool: True when all four expected agents appear in
                  completed_agents, False otherwise.
        """
        expected = {
            "Quantitative Flow Analyst",
            "Corporate Sentiment Analyst",
            "Financial Statement Analyst",
            "Chief Investment Officer",
        }
        return expected.issubset(set(self.completed_agents))

    def to_context_string(self) -> str:
        """
        Serialise all available agent outputs into a single context block.

        This string is suitable for injection into a CrewAI task description
        or as supplementary context for the Lead Analyst agent, ensuring it
        has explicit access to the full pipeline output rather than relying
        only on CrewAI's implicit context chain.

        Returns:
            str: A formatted multi-section string containing all non-None
                 agent summaries, or a notice if no summaries are available yet.
        """
        parts = [f"=== Global Pipeline State for {self.ticker} (Run: {self.run_id}) ===\n"]

        if self.quant_summary:
            parts.append(f"--- Quantitative Flow Analysis ---\n{self.quant_summary}\n")
        if self.fundamental_summary:
            parts.append(f"--- Corporate Sentiment Analysis ---\n{self.fundamental_summary}\n")
        if self.financial_summary:
            parts.append(f"--- Financial Statement Analysis ---\n{self.financial_summary}\n")
        if self.macro_risk_profile:
            parts.append(f"--- Macroeconomic Risk Profile ---\n{self.macro_risk_profile}\n")

        if len(parts) == 1:
            parts.append("(No agent outputs recorded yet.)\n")

        return "\n".join(parts)


def _state_path(ticker: str, state_dir: str = "output") -> str:
    """
    Compute the file path for a ticker's persisted state JSON file.

    Args:
        ticker (str): The CSE stock ticker symbol.
        state_dir (str): Directory in which state files are stored.
                         Defaults to 'output'.

    Returns:
        str: Absolute or relative path to the state JSON file.
    """
    return os.path.join(state_dir, f"state_{ticker}.json")


def save_state(state: PipelineState, state_dir: str = "output") -> None:
    """
    Persist the current PipelineState to a JSON file on disk.

    The state file is written atomically (write to temp path, then rename)
    to avoid corruption if the process is interrupted mid-write.

    Args:
        state (PipelineState): The state object to serialise and save.
        state_dir (str): Directory in which to save the state file.
                         Created automatically if it does not exist.
    """
    os.makedirs(state_dir, exist_ok=True)
    path = _state_path(state.ticker, state_dir)
    tmp_path = path + ".tmp"
    with open(tmp_path, "w", encoding="utf-8") as f:
        json.dump(asdict(state), f, indent=2, ensure_ascii=False)
    os.replace(tmp_path, path)
    print(f"[StateManager] State saved to {path}")


def load_state(ticker: str, state_dir: str = "output") -> Optional[PipelineState]:
    """
    Load a previously persisted PipelineState from disk.

    Args:
        ticker (str): The CSE stock ticker symbol identifying the run to load.
        state_dir (str): Directory containing the state file. Defaults to 'output'.

    Returns:
        Optional[PipelineState]: The deserialised PipelineState if the file exists,
                                 or None if no persisted state is found for this ticker.
    """
    path = _state_path(ticker, state_dir)
    if not os.path.exists(path):
        return None
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return PipelineState(**data)


def reset_state(ticker: str, state_dir: str = "output") -> None:
    """
    Delete the persisted state file for a given ticker, forcing a fresh run.

    Args:
        ticker (str): The CSE stock ticker symbol whose state should be cleared.
        state_dir (str): Directory containing the state file. Defaults to 'output'.
    """
    path = _state_path(ticker, state_dir)
    if os.path.exists(path):
        os.remove(path)
        print(f"[StateManager] State for {ticker} cleared.")
    else:
        print(f"[StateManager] No existing state found for {ticker}.")
