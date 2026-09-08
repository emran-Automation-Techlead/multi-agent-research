# 🔬 Multi-Agent Research

> **AI-Powered Research Engine — 4 specialized agents working in parallel to deliver deep, cited research reports**

Multi-Agent Research decomposes any topic into sub-questions, dispatches parallel researcher agents to web-search each one, critiques the findings for quality, then streams a polished research report — all driven by OpenAI GPT-4o.

![Python](https://img.shields.io/badge/Python-3.10+-3776AB?style=flat&logo=python&logoColor=white)
![OpenAI](https://img.shields.io/badge/OpenAI-GPT--4o-412991?style=flat&logo=openai&logoColor=white)
![Gradio](https://img.shields.io/badge/Gradio-6.0+-FF7C00?style=flat)
![License](https://img.shields.io/badge/License-MIT-green?style=flat)

---

## 🧠 What is Multi-Agent Research?

Most AI research tools send one query and return one answer. Multi-Agent Research works differently:

1. **Planner** decomposes the topic into N focused sub-questions
2. **N Researchers** run in parallel — each web-searches their sub-question independently
3. **Critic** evaluates every finding for depth, accuracy, and relevance — approves or rejects
4. **Writer** synthesizes only approved findings into a structured, cited report — streamed live

The result is a research report with the depth of multiple domain experts, produced in the time it takes a single query to complete.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🧠 **Planner Agent** | Decomposes topic into N focused sub-questions based on research depth |
| 🔍 **Parallel Researchers** | Each sub-question gets its own researcher running concurrently |
| ⚖️ **Critic Agent** | Quality gate — approves, rejects, or flags findings for the writer |
| ✍️ **Writer Agent** | Synthesizes approved findings into a structured report with citations |
| 📊 **Live Agent Status** | Real-time dashboard showing each agent's state |
| 🌊 **Streaming Report** | Writer streams the report token-by-token as it's generated |
| 📥 **Export** | Download the final report as Markdown or PDF |
| 🎚️ **Research Depth** | Choose Quick / Standard / Deep — controls number of sub-questions |

---

## 🏗️ Project Structure

```
multi-agent-research/
│
├── app.py                  ← Gradio UI: agent status cards, streaming report
├── orchestrator.py         ← ResearchOrchestrator: 4-phase async pipeline
├── config.py               ← Pydantic settings from .env
├── models.py               ← ResearchPlan, ResearchFinding, CritiqueReport, ResearchReport
├── prompts.py              ← All prompt templates for the 4 agents
├── report_service.py       ← Markdown + PDF export
│
├── agents/
│   ├── planner_agent.py    ← GPT-4o: topic → structured sub-questions list
│   ├── research_agent.py   ← GPT-4o + web search: sub-question → finding + sources
│   ├── critic_agent.py     ← GPT-4o: evaluate findings quality + approve/reject
│   └── writer_agent.py     ← GPT-4o streaming: findings + critique → final report
│
└── tools/
    ├── web_search.py       ← Web search wrapper
    └── scraper.py          ← URL content extractor for deeper source reading
```

---

## 🔄 Full Research Pipeline

```
┌─────────────────────────────────────────────────────────────────────────┐
│     USER: Enter research topic + select depth → click "Research"        │
└──────────────────────────────┬──────────────────────────────────────────┘
                               │
                               ▼
         orchestrator.py — ResearchOrchestrator.run(topic, depth)
         Async generator: yields (agent_status_dict, report_text)
                               │
╔══════════════════════════════════════════════════════════════════════════╗
║  PHASE 1 — PLANNING                                                      ║
║                                                                          ║
║  agents/planner_agent.py — create_research_plan(topic, depth)           ║
║                                                                          ║
║  GPT-4o prompt:                                                          ║
║    "Decompose '{topic}' into {N} focused sub-questions.                  ║
║     Each must be independently researchable. Return JSON."               ║
║                                                                          ║
║  Returns: ResearchPlan                                                   ║
║    sub_questions: [{id, question, search_terms[]}, ...]                  ║
║                                                                          ║
║  Depth controls N:   Quick = 2  |  Standard = 4  |  Deep = 6            ║
╚══════════════════════════════════════════════════════════════════════════╝
                               │
╔══════════════════════════════════════════════════════════════════════════╗
║  PHASE 2 — PARALLEL RESEARCH                                             ║
║                                                                          ║
║  asyncio.gather(*[run_research(sq) for sq in plan.sub_questions])       ║
║                                                                          ║
║  All researchers run concurrently:                                       ║
║                                                                          ║
║   ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐   ║
║   │Researcher 1 │  │Researcher 2 │  │Researcher 3 │  │Researcher 4 │   ║
║   │             │  │             │  │             │  │             │   ║
║   │1. web_search│  │1. web_search│  │1. web_search│  │1. web_search│   ║
║   │2. scrape    │  │2. scrape    │  │2. scrape    │  │2. scrape    │   ║
║   │3. GPT-4o    │  │3. GPT-4o    │  │3. GPT-4o    │  │3. GPT-4o    │   ║
║   │  synthesize │  │  synthesize │  │  synthesize │  │  synthesize │   ║
║   └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘   ║
║          └────────────────┴─────────────────┴────────────────┘          ║
║                                    │                                     ║
║  Each returns: ResearchFinding                                           ║
║    {sub_question_id, content, sources_used, key_facts[]}                ║
╚══════════════════════════════════════════════════════════════════════════╝
                               │
╔══════════════════════════════════════════════════════════════════════════╗
║  PHASE 3 — CRITIQUE                                                      ║
║                                                                          ║
║  agents/critic_agent.py — evaluate(findings)                            ║
║                                                                          ║
║  GPT-4o evaluates all findings together:                                 ║
║    - Overall quality score (0.0 to 1.0)                                 ║
║    - Per-finding: approved / rejected / needs_revision                   ║
║    - Instruction to writer: "Focus on X, highlight Z, skip Y"           ║
║                                                                          ║
║  Fallback: if critique fails → all findings auto-approved (0.7 quality) ║
╚══════════════════════════════════════════════════════════════════════════╝
                               │
╔══════════════════════════════════════════════════════════════════════════╗
║  PHASE 4 — STREAMING REPORT                                              ║
║                                                                          ║
║  agents/writer_agent.py — stream_report(topic, findings, critique)      ║
║                                                                          ║
║  GPT-4o streaming:                                                       ║
║    - Only approved findings from critic                                  ║
║    - Follows critic's writer directive                                   ║
║    - Structure: Executive Summary → Sections → Sources                  ║
║                                                                          ║
║  Yields text chunks → accumulated live in UI                            ║
║  Final: build_report_object() → saved to orchestrator.last_report       ║
╚══════════════════════════════════════════════════════════════════════════╝
                               │
                               ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  COMPLETE: Full report displayed + export (Markdown / PDF) available    │
└─────────────────────────────────────────────────────────────────────────┘
```

---

## 📊 Live Agent Status Dashboard

Every agent reports its state in real-time:

```
┌─────────────────────────────────────────────────────────────────────┐
│  Planner      ✓ Complete — 4 sub-questions              (2.3s)      │
│  Researcher 1 ✓ Complete — 3 sources                    (8.1s)      │
│  Researcher 2 ✓ Complete — 5 sources                    (9.4s)      │
│  Researcher 3 ✗ Error    — Search failed                (3.0s)      │
│  Researcher 4 ✓ Complete — 4 sources                    (7.8s)      │
│  Critic       ✓ Complete — Quality: 84%, 3/3 approved   (4.2s)      │
│  Writer       ◉ Writing  — Drafting report...                       │
└─────────────────────────────────────────────────────────────────────┘
```

States: `IDLE → PLANNING / SEARCHING / CRITIQUING / WRITING → COMPLETE / ERROR`

---

## 🧩 Module Reference

### `orchestrator.py` — ResearchOrchestrator

```python
class ResearchOrchestrator:
    async def run(self, topic: str, depth: ResearchDepth) -> AsyncGenerator:
        # Phase 1: plan
        # Phase 2: asyncio.gather() parallel research
        # Phase 3: critique
        # Phase 4: stream writer
        # Yields (status_dict, accumulated_text) on every update
```

### `agents/planner_agent.py`

```python
def create_research_plan(topic: str, depth: ResearchDepth) -> ResearchPlan:
    # GPT-4o JSON mode — structured sub-question list
    # Depth controls N: Quick=2, Standard=4, Deep=6
```

### `agents/research_agent.py`

```python
async def research(sq_id: str, sub_question: SubQuestion, depth) -> ResearchFinding:
    # 1. web_search() → top N search results
    # 2. scraper() → extract text from top URLs
    # 3. GPT-4o → synthesize into ResearchFinding with citations
```

### `agents/critic_agent.py`

```python
def evaluate(findings: List[ResearchFinding]) -> CritiqueReport:
    # GPT-4o evaluates all findings collectively
    # Returns: quality_score, approved_ids[], finding_critiques[], writer_directive
    # Auto-approves on error (0.7 quality fallback)
```

### `agents/writer_agent.py`

```python
def stream_report(topic, findings, critique) -> Generator[str, None, None]:
    # GPT-4o streaming — approved findings only + critic directive
    # Yields text chunks for live display

def build_report_object(topic, text, findings, critique) -> ResearchReport:
    # Wraps completed text into ResearchReport model for export
```

---

## 🎚️ Research Depth Guide

| Depth | Sub-questions | Approx. Time | Best For |
|---|---|---|---|
| **Quick** | 2 | ~30s | Fast overview, well-known topics |
| **Standard** | 4 | ~60s | Balanced depth for most topics |
| **Deep** | 6 | ~90s | Comprehensive analysis, complex topics |

---

## 🚀 Quick Start

### 1. Clone & install

```bash
git clone https://github.com/emran-Automation-Techlead/multi-agent-research.git
cd multi-agent-research
pip install -r requirements.txt
```

### 2. Configure

```bash
cp .env.example .env
```

Edit `.env`:
```env
OPENAI_API_KEY=sk-proj-...
```

### 3. Launch

```bash
python app.py
```

Open **http://localhost:7861**

---

## 🛠️ Tech Stack

| Layer | Technology |
|---|---|
| **UI** | Gradio 6+ · Custom dark CSS · Agent status cards |
| **AI** | OpenAI GPT-4o (all 4 agents) |
| **Search** | Web search + URL scraper |
| **Async** | asyncio + asyncio.gather (parallel researchers) |
| **Config** | Pydantic Settings v2 · python-dotenv |

---

## ⚙️ Configuration

| Variable | Default | Description |
|---|---|---|
| `OPENAI_API_KEY` | required | OpenAI API key |
| `default_model` | `gpt-4o` | Model used by all agents |
| `max_search_results` | `5` | URLs searched per sub-question |
| `port` | `7861` | Gradio server port |

---

## 🤖 ARIA — Internal Knowledge & Ticketing Assistant

This repo also includes **ARIA**, an MCP-connected chatbot for internal IT operations teams — Service Desk, Command Center, Network, Linux, Database, and Windows Engineering. It answers from each team's Confluence space, drafts and publishes a new article when nothing exists, and turns a chat conversation into a clean, well-formed Jira Service Desk ticket via a "Log as Ticket" action. All Jira/Confluence/Okta calls go through a PHI-safe redaction wrapper, and every capability is also exposed as an MCP tool.

```bash
cd aria
python main.py   # http://localhost:7862
```

See [`aria/README.md`](aria/README.md) for the full architecture, flow diagrams, and how to point it at a real Jira/Confluence/Okta tenant.

---

## 📄 License

MIT
