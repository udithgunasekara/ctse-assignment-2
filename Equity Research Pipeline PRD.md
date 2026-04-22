# **Product Requirements Document (PRD)**

## **Product Name: Localized Multi-Agent Equity Research Pipeline (CSE Edition)**

**Document Status:** Approved for Implementation

**Target Release:** v1.0 (Local Prototype)

## ---

**1\. Executive Summary & Vision**

The Localized Multi-Agent Equity Research Pipeline is an automated, file-driven AI system designed to synthesize localized equity data for the Colombo Stock Exchange (CSE). It bypasses the lack of real-time CSE APIs by ingesting static CSV market data and pre-extracted corporate text files (e.g., Interim Reports).

The system's core innovation lies in its strict architectural boundary: it utilizes deterministic Python scripts (Tools) to process quantitative market flows and mathematical calculations, while deploying specialized Large Language Model (LLM) Agents strictly for qualitative reasoning, conflict resolution, and narrative generation. The final output is a cohesive, institutional-grade investment memo.

## ---

**2\. Problem Statement & Reality Grounding**

Developing automated research pipelines for emerging markets presents unique engineering challenges:

1. **API Scarcity:** Reliable, free APIs for real-time CSE data do not exist, making traditional cloud-based ingestion pipelines unfeasible.  
2. **The Analytical Bottleneck:** Human analysts struggle to quickly correlate raw foreign accumulation data (from CSVs) with management tone hidden inside dense, multi-page interim financial PDFs.  
3. **LLM Hallucination Risks:** Out-of-the-box LLMs fail at executing mathematical trend analysis on raw tabular data, and their context windows break down when parsing complex PDF tables.

**The Solution:** A localized, decoupled architecture where hard math is handled by Python/Pandas, and narrative synthesis is handled by orchestrated AI agents.

## ---

**3\. High-Level System Architecture**

The architecture enforces a strict "Deterministic vs. Probabilistic" boundary.

### **3.1 Architecture Block Diagram (Conceptual)**

Plaintext

\[Local File System\]  
  ├── HAYL\_Market\_Data.csv (OHLCV \+ Foreign Flows)  
  └── HAYL\_Interim\_Q3.txt  (Extracted Chairperson's Message)  
         │  
         ▼  
\[Preprocessing & Tool Layer (Deterministic)\]  
  ├── CSE Market Cruncher (Pandas Script) \--\> Outputs Quantitative Text Summary  
  └── Text Chunker (Retrieval Prep)       \--\> Outputs Qualitative Text Chunks  
         │  
         ▼  
\[Multi-Agent Orchestration Layer (Probabilistic)\]  
  ├── Quant Agent        \<-- Consumes Quantitative Text Summary  
  ├── Fundamental Agent  \<-- Consumes Qualitative Text Chunks  
  └── Lead Analyst Agent \<-- Consumes Outputs from Quant & Fundamental Agents  
         │  
         ▼  
\[Output Layer\]  
  └── Final\_Investment\_Memo\_HAYL.md

## ---

**4\. Data Schemas & Ingestion Requirements**

### **4.1 Quantitative Input Schema (CSV)**

The system requires a local CSV file adhering strictly to the following schema. The presence of VWAP, Net Foreign Buying/Selling(LKR), and Foreign Holding % are critical for institutional flow analysis.

* Date (YYYY-MM-DD)  
* Opening(LKR), High(LKR), Low(LKR), Close(LKR)  
* VWAP(LKR), Adj. VWAP\* (LKR)  
* Volume, Turnover(LKR), No.Of Trades  
* Issued Share Quantity, Market Cap(LKR)  
* Foreign Holding Shares, Foreign Holding %, Net Foreign Buying/Selling(LKR)

### **4.2 Qualitative Input Schema (Text)**

To prevent PDF parsing failures and context window overflow, financial reports must be pre-processed.

* **Format:** .txt (UTF-8 encoded)  
* **Content:** Only narrative sections (e.g., Chairperson's Message, Management Discussion & Analysis) are permitted. Tabular financial statements are strictly excluded from the text feed to prevent hallucinated math.

## ---

**5\. Agent Roles & Deterministic Tooling**

### **5.1 Deterministic Tool: cse\_market\_cruncher.py**

Agents must *never* read the raw CSV directly. This tool acts as the interface.

* **Input:** Filepath to the target ticker's CSV.  
* **Logic:**  
  * Sorts data chronologically.  
  * Calculates % price change over the total period and a localized recent window (e.g., last 7 days).  
  * Aggregates Net Foreign Buying/Selling.  
  * Averages daily Volume.  
* **Output:** A structured, plain-English text string summarizing the math.  
  * *Example Output:* "Over the recorded period, the stock price dropped by 2.0% from 73.5 LKR to 72.0 LKR. The latest closing price is slightly below the VWAP of 72.1 LKR. Notably, there was a cumulative Net Foreign Inflow of 3,868,092 LKR, resulting in a stable foreign holding of 20.07%."

### **5.2 The LLM Agent Roster**

| Agent Persona | Inputs Consumed | System Prompt Directive | Expected Output |
| :---- | :---- | :---- | :---- |
| **Quant Agent** | Text output from the cse\_market\_cruncher tool. | "You are a Quantitative Flow Analyst. Analyze the relationship between price action and foreign flows based strictly on the provided summary. Identify bullish/bearish divergences." | A 1-2 paragraph technical and flow thesis. |
| **Fundamental Agent** | Extracted .txt chunks from the interim reports. | "You are a Corporate Sentiment Analyst. Evaluate management tone, operational highlights, and macroeconomic risk factors mentioned in the text." | A 1-2 paragraph business sentiment and operational thesis. |
| **Lead Analyst (Orchestrator)** | Outputs from both the Quant and Fundamental Agents. | "You are the Chief Investment Officer. Cross-reference the technical flow with the business fundamentals. Resolve any contradictions and draft a cohesive final investment memo." | The final formatted Markdown report. |

## ---

**6\. Execution Flow (The Pipeline State Machine)**

1. **Initialization:** The orchestrator script is triggered via CLI, accepting a ticker symbol (e.g., python run\_pipeline.py \--ticker HAYL).  
2. **Validation:** The system checks the local directory for the required ${TICKER}\_data.csv and ${TICKER}\_report.txt. If missing, the pipeline halts with an error.  
3. **Data Processing (Synchronous):** The cse\_market\_cruncher tool processes the CSV and holds the text string in memory.  
4. **Agent Execution (Parallel Routing):**  
   * The orchestrator passes the cruncher's output to the Quant Agent.  
   * The orchestrator passes the .txt content to the Fundamental Agent.  
   * *Note: These agents execute concurrently to reduce total pipeline latency.*  
5. **Synthesis (Synchronous):** The orchestrator waits for both agents to return their payloads. Once received, both payloads are injected into the Lead Analyst Agent's context window.  
6. **Formatting & Output:** The Lead Analyst generates the final Markdown file, which is saved to an /output directory.

## ---

**7\. Functional Requirements (FRs)**

* **FR1 \- Tool Execution:** The system must successfully load a CSV matching the defined schema and calculate accurate aggregates without relying on LLM math.  
* **FR2 \- Prompt Isolation:** The Quant Agent must not have access to the qualitative text, and the Fundamental Agent must not have access to the CSV summary. Separation of concerns must be enforced at the prompt level.  
* **FR3 \- Conflict Resolution:** The Lead Analyst Agent's system prompt must explicitly contain instructions on how to handle conflicting signals (e.g., "If price is dropping but foreign inflow is high, highlight this as a potential accumulation divergence").  
* **FR4 \- Artifact Generation:** The system must output a valid .md file containing distinct sections: Executive Summary, Quantitative/Flow Analysis, Fundamental Outlook, and Conclusion.

## ---

**8\. Non-Functional Requirements (NFRs)**

* **NFR1 \- Determinism:** All mathematical calculations must be 100% reproducible and handled by Python. Hallucination rate on financial figures must be 0%.  
* **NFR2 \- Latency:** The entire pipeline execution from CLI trigger to final .md output must complete in under 60 seconds.  
* **NFR3 \- Localized Data:** The system must not attempt outward network calls for data fetching; all inputs must be resolved locally.

## ---

**9\. Known Limitations & Mitigation Strategies**

| Limitation | Impact | Mitigation Strategy |
| :---- | :---- | :---- |
| **PDF Table Extraction** | LLMs cannot reliably read standard financial tables from PDFs, leading to hallucinated P\&L numbers. | **Strictly scope out tabular data.** Feed only the narrative text (Chairperson's message) to the Fundamental Agent. |
| **Context Window Saturation** | Feeding an entire 50-page annual report will cause the LLM to lose focus on key details. | **Manual Pre-processing.** The user must manually extract only the highest-signal text into the .txt file before running the pipeline. |
| **Static Time Horizons** | A simple sum/average of a 5-year CSV masks recent trend reversals. | **Programmatic Windowing.** The Python tool should calculate two sets of metrics: "All-Time" and "Last 14 Days" to provide the Quant Agent with comparative trend data. |

## ---

**10\. Recommended Tech Stack**

* **Language:** Python 3.10+  
* **Data Processing:** pandas (for CSV manipulation and rolling averages).  
* **Orchestration Framework:** LangGraph or CrewAI. (CrewAI is highly recommended for defining explicit agent personas and task delegation).  
* **LLM Provider:** Local models (via Ollama/Llama 3\) for privacy, or API-based (OpenAI/Anthropic/Gemini) for higher reasoning capabilities during the synthesis phase.