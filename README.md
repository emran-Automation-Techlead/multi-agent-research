# 🔬 AgentFlow Research — Multi-Agent Autonomous Research System

> A 4-agent AI pipeline that researches any topic with parallel web intelligence,
> adversarial quality checking, and a streamed, cited professional report.

---

## Architecture

```
User Input (Topic)
      │
      ▼
┌─────────────┐
│   Planner   │  Claude Sonnet — Decomposes topic into N parallel sub-questions
└──────┬──────┘
       │  ResearchPlan (Pydantic)
       ▼
┌──────────────────────────────────────┐
│  Researcher 1 │ Researcher 2 │ ... N │  GPT-4o-mini (async parallel)
│  Web Search + Scrape + Synthesise    │
└──────────────────┬───────────────────┘
                   │  List[ResearchFinding] (Pydantic)
                   ▼
            ┌─────────────┐
            │   Critic    │  GPT-4o — Quality eval, hallucination flags,
            └──────┬──────┘  cross-finding consistency check
                   │  CritiqueReport (Pydantic)
                   ▼
            ┌─────────────┐
            │   Writer    │  Claude Sonnet (streaming) — Final cited report
            └─────────────┘
```

---

## Features

- **Parallel research agents** — `asyncio.gather()` runs all researchers concurrently
- **Real-time agent dashboard** — live status panel showing each agent's progress
- **LLM-as-judge evaluation** — GPT-4o checks every finding before it reaches the writer
- **Source credibility scoring** — heuristic scoring (.edu/.gov → higher weight)
- **Streaming report** — final report appears character-by-character in the UI
- **Configurable depth** — Quick (3 agents) / Standard (4) / Deep (5)
- **Pydantic v2 contracts** — typed inter-agent communication, zero parsing errors
- **Export** — Markdown or styled PDF with full citation list
- **Docker-ready** for deployment

---

## Agent Roles

| Agent | Model | Responsibility |
|-------|-------|----------------|
| Planner | Claude Sonnet | Decomposes topic into parallel sub-questions |
| Researcher ×N | GPT-4o-mini | Web search + scraping + synthesis per sub-question |
| Critic | GPT-4o | Quality gate: hallucination check + consistency audit |
| Writer | Claude Sonnet | Streams final structured report with citations |

---

## How to Run

```bash
# 1. Clone
git clone https://github.com/emran-Automation-Techlead/multi-agent-research
cd multi-agent-research

# 2. Set up environment
cp .env.example .env
# Add your OPENAI_API_KEY and ANTHROPIC_API_KEY

# 3. Install
pip install -r requirements.txt

# 4. Launch
python app.py
# Open http://localhost:7861
```

### Docker

```bash
docker build -t agentflow-research .
docker run -p 7861:7861 --env-file .env agentflow-research
```

---

## Project Structure

```
multi-agent-research/
├── app.py                       # Gradio UI + live dashboard
├── orchestrator.py              # Async pipeline coordinator
├── agents/
│   ├── planner_agent.py         # Claude — topic decomposition
│   ├── research_agent.py        # OpenAI async — per-subtopic research
│   ├── critic_agent.py          # GPT-4o — quality evaluation
│   └── writer_agent.py          # Claude streaming — final report
├── tools/
│   ├── web_search.py            # DuckDuckGo with rate limiting
│   └── scraper.py               # trafilatura async content fetcher
├── models.py                    # Pydantic v2 inter-agent contracts
├── orchestrator.py              # Async pipeline + status broadcasting
├── report_service.py            # Markdown + PDF export
├── prompts.py                   # All LLM prompt templates
├── config.py                    # pydantic-settings config
├── requirements.txt
├── Dockerfile
└── .env.example
```

---

## Key Design Decisions

- **Strategic model assignment** — Claude for planning and long-form writing (strengths); GPT-4o-mini for parallel research (cost-efficient at scale); GPT-4o for the critic (quality gate warrants the best model)
- **Pydantic contracts between agents** — every agent speaks typed Pydantic models, not raw strings. Eliminates parsing bugs and makes the pipeline auditable
- **Deterministic ATS scoring** — source credibility scores are computed with pure Python heuristics, not LLM inference, preventing hallucinated quality assessments
- **`return_exceptions=True` in asyncio.gather** — one failed researcher never crashes the entire pipeline. The orchestrator filters out exceptions and continues with valid findings
- **Live dashboard** — the status panel re-renders on every agent state change, giving users full observability into what the system is doing at all times

---

Built by [Mohammed Imran Ali](https://github.com/emran-Automation-Techlead) · [Hugging Face](https://huggingface.co/EmranAIShaper)
