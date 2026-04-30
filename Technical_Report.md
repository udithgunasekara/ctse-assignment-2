# Technical Report: Localized Multi-Agent Equity Research Pipeline (CSE Edition)

## 1. Problem Domain

Developing automated investment research systems for emerging markets like the Colombo Stock Exchange (CSE) presents several unique engineering and data challenges:

1.  **API Scarcity:** Unlike developed markets, the CSE lacks free, reliable, real-time APIs for market data and financial disclosures. This necessitates a file-driven ingestion pipeline capable of handling static CSVs and text-based reports.
2.  **The Analytical Bottleneck:** Human analysts face a significant burden in correlating quantitative market flows (e.g., foreign accumulation) with qualitative management sentiment hidden in dense interim financial reports.
3.  **LLM Hallucination Risks:** Large Language Models (LLMs) frequently struggle with precise mathematical calculations and can "hallucinate" financial figures when parsing complex tabular data in PDFs or CSVs.

To address these challenges, this system implements a **Localized Multi-Agent System (MAS)** that enforces a strict boundary between deterministic Python-based calculations and probabilistic LLM-based reasoning.

## 2. System Architecture

The system utilizes a sequential multi-agent orchestration model built on the **CrewAI** framework. It is designed to run entirely locally using **Ollama** and Small Language Models (SLMs) like Llama 3.1, ensuring zero cloud costs and absolute data privacy.

### 2.1 Multi-Agent Architecture & Roles

The architecture consists of four specialized agents that collaborate to produce an institutional-grade investment memo:

1.  **Quantitative Flow Analyst (Agent 1):** Focuses on technical price action and foreign investor flows.
2.  **Corporate Sentiment Analyst (Agent 2):** Evaluates management tone and operational narrative from corporate disclosures.
3.  **Financial Statement Analyst (Agent 3):** Analyzes profitability, revenue trends, and key efficiency metrics (ROE, EPS).
4.  **Chief Investment Officer (Agent 4):** Acts as the lead synthesizer, injecting macroeconomic context and resolving conflicts between sub-agents to draft the final recommendation.

### 2.2 Workflow Diagram

The following Mermaid diagram illustrates the sequential data flow and agent interactions:

```mermaid
graph TD
    A[Start: Ticker Input] --> B[Validation: Check CSV/TXT Files]
    B --> C[Deterministic Tool Layer]

    subgraph "Deterministic Processing (Python/Pandas)"
        C --> C1[CSE Market Cruncher]
        C --> C2[Text Chunker]
        C --> C3[Financial Cruncher]
        C --> C4[Macro Risk Analyzer]
    end

    C1 --> D1[Agent 1: Quant Analyst]
    C2 --> D2[Agent 2: Fundamental Analyst]
    C3 --> D3[Agent 3: Financial Analyst]

    D1 & D2 & D3 --> E[Agent 4: CIO / Synthesizer]
    C4 --> E

    E --> F[Final Investment Memo .md]
    F --> G[End]
```

This architecture ensures that all numerical data is pre-processed by deterministic Python scripts before being passed to agents as verified context, effectively eliminating mathematical hallucinations.

## 3. Agent Design

Each agent is designed with a specific persona, system prompt, and set of constraints to ensure high-quality, grounded output from local SLMs.

### 3.1 Interaction Strategy
The system uses a **Sequential Process** managed by CrewAI. However, to enhance reliability on smaller models, it employs a "Pre-Computed Context" strategy:
1.  Deterministic tools run first in Python.
2.  The resulting plain-English data is injected directly into the Task descriptions.
3.  This bypasses the unreliable LLM tool-calling loop for data retrieval, using the LLM strictly for narrative synthesis.

### 3.2 Agent Detailed Design

| Agent | Persona & Reasoning Logic | Constraints |
| :--- | :--- | :--- |
| **Quant Analyst** | Focuses on the relationship between price momentum (vs VWAP) and foreign capital flows. | 2 paragraphs only; No JSON; No code blocks; Plain prose. |
| **Fundamental Analyst** | Extracts sentiment from management speech; correlates tone with specific operational highlights. | 2 paragraphs only; Must quote or reference specific text; No JSON. |
| **Financial Analyst** | Evaluates the trajectory of Revenue, PAT, and ROE over a 4-quarter window. | 2 paragraphs only; Mathematical grounding from tool only; No JSON. |
| **Lead Analyst (CIO)** | Orchestrates the final synthesis; resolves contradictions between sub-agents; applies macro filters. | Markdown format; Specific headers required; 2-3 sentences per section. |

---

## 4. Custom Tools

The system implements four custom Python tools to provide agents with real-world data.

### 4.1 CSE Market Cruncher (`cse_market_cruncher.py`)
- **Description:** Uses Pandas to process historical OHLCV and Foreign Flow CSVs.
- **Example Usage:** `cruncher.run(ticker="COMB")`
- **Output:** "Over the entire recorded period, the stock price changed by 12.50%... Cumulative Net Foreign Inflow was 873,000,000 LKR..."

### 4.2 Text Chunker (`text_chunker.py`)
- **Description:** Loads pre-extracted corporate narratives from text files, implementing context-window safety via truncation (15,000 character limit).
- **Example Usage:** `chunker.run(ticker="HAYL")`
- **Output:** "Qualitative narrative for HAYL: [Extracted Chairperson's Message text...]"

### 4.3 Financial Statement Cruncher (`financial_cruncher.py`)
- **Description:** Extracts key-value pairs for Revenue, PAT, EPS, and ROE from a metric-labeled CSV.
- **Example Usage:** `finance_tool.run(ticker="DIAL")`
- **Output:** "Financial Metrics for DIAL (Last 4 Quarters): - Revenue: 2023-Q3: 45.2B, 2023-Q4: 48.1B..."

### 4.4 Macro Risk Analyzer (`macro_risk_analyzer.py`)
- **Description:** A simulated local database that maps tickers to sectors (Banking, Manufacturing, Telco, Diversified) and provides Sri Lankan macro-risk narratives.
- **Example Usage:** `macro_tool.run(ticker="JKH")`
- **Output:** "Macroeconomic Risk Profile for JKH (DIVERSIFIED Sector): Leisure and FMCG sectors see strong tailwinds due to peak tourism..."

---

## 5. State Management

The system maintains a centralized `PipelineState` object (defined in `state_manager.py`) to ensure seamless data flow and observability.

-   **Context Passing:** While CrewAI handles task context implicitly, our system explicitly populates the `PipelineState` after each agent's execution. This object is then persisted to a local JSON file (`output/state_{TICKER}.json`).
-   **Structure:** The global state tracks the ticker, run ID, individual agent summaries, the macro risk profile, and a list of completed agents.
-   **Observability:** All tool calls, agent inputs, and outputs are logged in `logs/agent_execution.log`, providing a complete audit trail of the reasoning process.

---

## 6. Evaluation Methodology

The pipeline includes a unified, two-phase testing harness (`evaluate.py`) to ensure reliability and accuracy.

1.  **Phase 1: Property-Based Testing:** Uses deterministic regex-driven checks to validate output structure, ensure no JSON leakage, verify the presence of numeric data, and detect potential prompt injection artifacts.
2.  **Phase 2: LLM-as-a-Judge:** Utilizes the local Ollama instance to perform a qualitative review of the agent's prose, ensuring it aligns with the provided financial context and maintains a professional tone.

---

## 7. Individual Contributions

Each student was responsible for the end-to-end development of one agent, one custom tool, and the corresponding test cases in the unified harness.

| Student | Agent Developed | Tool Implemented | Challenges Faced |
| :--- | :--- | :--- | :--- |
| **Student 1** | Quantitative Flow Analyst | CSE Market Cruncher | Handling malformed/missing data in legacy CSE CSV exports. |
| **Student 2** | Corporate Sentiment Analyst | Text Chunker | Managing context window limits for long chairperson messages. |
| **Student 3** | Financial Statement Analyst | Financial Statement Cruncher | Parsing varied metric labels across different company reports. |
| **Student 4** | Chief Investment Officer | Macro Risk Analyzer | Orchestrating multi-agent context without inducing SLM "JSON loops". |

---

## 8. Repository Link
The complete source code and implementation history can be found at:
[https://github.com/udithgunasekara/ctse-assignment-2](https://github.com/udithgunasekara/ctse-assignment-2)
