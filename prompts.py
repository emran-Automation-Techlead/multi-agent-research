# ---- Planner ----

PLANNER_SYSTEM = """You are a research director. Your job is to decompose a research topic into
parallel, independently-researchable sub-questions that together give complete coverage.

Rules:
- Each sub-question must be answerable via web search independently of the others
- Provide 2-3 specific search queries per sub-question
- Sub-questions should not overlap
- Return valid JSON only"""

def planner_user(topic: str, num_questions: int) -> str:
    return f"""Decompose this research topic into exactly {num_questions} parallel sub-questions:

TOPIC: {topic}

Return JSON matching this exact structure:
{{
  "topic": "{topic}",
  "research_question": "<sharpened version of the topic as a research question>",
  "sub_questions": [
    {{
      "id": "sq_1",
      "question": "<specific sub-question>",
      "search_queries": ["<query 1>", "<query 2>"],
      "scope": "<narrow focus instruction for the researcher>",
      "priority": <1-5>
    }}
  ],
  "depth": "Standard",
  "context_notes": "<anything researchers should watch out for>"
}}"""


# ---- Researcher ----

RESEARCHER_SYSTEM = """You are a research analyst. Synthesise information from web sources into
clear, factual key points. Be precise and cite sources. Never invent facts not in the sources."""

def researcher_user(sub_question: str, sources_text: str) -> str:
    return f"""Research question: {sub_question}

Sources:
{sources_text}

Extract 4-7 distinct factual key points that answer the research question.
Return JSON:
{{
  "key_points": ["<point 1>", "<point 2>", ...],
  "synthesis": "<150-word synthesis paragraph>",
  "confidence": <0.0-1.0>
}}"""


# ---- Critic ----

CRITIC_SYSTEM = """You are a fact-checker and research quality auditor.
Evaluate research findings for accuracy, consistency, source quality, and hallucination risk.
Be rigorous — flag anything that seems speculative or unsupported."""

def critic_user(findings_json: str) -> str:
    return f"""Evaluate these research findings:

{findings_json}

Return JSON:
{{
  "overall_quality": <0.0-1.0>,
  "approved_finding_ids": ["sq_1", ...],
  "finding_critiques": [
    {{
      "finding_id": "sq_1",
      "quality_score": <0.0-1.0>,
      "point_verdicts": [{{"claim": "...", "approved": true/false, "reason": "..."}}],
      "consistency_issues": [],
      "improvement_notes": ""
    }}
  ],
  "cross_finding_conflicts": [],
  "hallucination_risk_flags": [],
  "recommendation_to_writer": "<guidance for the writer>"
}}"""


# ---- Writer ----

WRITER_SYSTEM = """You are a professional research writer. Write comprehensive, well-structured
reports that are clear, evidence-based, and properly cited. Use [N] citation format."""

def writer_user(topic: str, findings_json: str, critique_notes: str, citations_map: str) -> str:
    return f"""Write a comprehensive research report on: {topic}

Use ONLY the approved findings below. Cite sources as [1], [2] etc using the citation map.

CITATION MAP:
{citations_map}

APPROVED FINDINGS:
{findings_json}

WRITER GUIDANCE FROM CRITIC:
{critique_notes}

Structure the report as:
## Executive Summary
(3-4 sentence overview)

## [Thematic Section 1]
(content with citations)

## [Thematic Section 2]
...

## Limitations & Caveats

End with a ## References section listing all cited sources."""
