import asyncio
import json
from typing import Optional
import openai
from models import SubQuestion, ResearchFinding, ResearchDepth
from prompts import RESEARCHER_SYSTEM, researcher_user
from tools.web_search import search
from tools.scraper import fetch_multiple
from config import settings

_oai = openai.AsyncOpenAI(api_key=settings.openai_api_key)

_DEPTH_TO_SOURCES = {
    ResearchDepth.QUICK: 2,
    ResearchDepth.STANDARD: 4,
    ResearchDepth.DEEP: 6
}


async def research(agent_id: str, sub_q: SubQuestion, depth: ResearchDepth) -> Optional[ResearchFinding]:
    """Research a single sub-question: search → scrape → synthesise."""
    print(f"[{agent_id}] Researching: {sub_q.question}")
    max_sources = _DEPTH_TO_SOURCES[depth]

    # ---- Phase 1: Search ----
    all_results = []
    for query in sub_q.search_queries:
        results = await asyncio.to_thread(search, query, 4)
        all_results.extend(results)

    # Deduplicate by URL
    seen_urls = set()
    unique_results = []
    for r in all_results:
        if r.url and r.url not in seen_urls:
            seen_urls.add(r.url)
            unique_results.append(r)

    # Prioritise by source type
    priority_order = {"Academic": 0, "Official": 1, "News": 2, "Blog": 3, "Unknown": 4}
    unique_results.sort(key=lambda r: priority_order.get(r.source_type, 4))
    top_urls = [r.url for r in unique_results[:max_sources + 2]]  # fetch extra, keep best

    # ---- Phase 2: Scrape ----
    scraped = await fetch_multiple(top_urls)
    scraped.sort(key=lambda s: s.credibility_score, reverse=True)
    top_scraped = scraped[:max_sources]

    if not top_scraped:
        print(f"[{agent_id}] No content scraped — using search snippets")
        sources_text = "\n\n".join(
            f"Source {i+1} ({r.url}):\n{r.snippet}"
            for i, r in enumerate(unique_results[:4])
        )
    else:
        sources_text = "\n\n".join(
            f"Source {i+1} (credibility: {s.credibility_score:.2f}) - {s.url}\n"
            f"Title: {s.title}\n"
            f"{s.content[:settings.max_content_chars]}"
            for i, s in enumerate(top_scraped)
        )

    # ---- Phase 3: Synthesise ----
    response = await _oai.chat.completions.create(
        model=settings.openai_research_model,
        messages=[
            {"role": "system", "content": RESEARCHER_SYSTEM},
            {"role": "user", "content": researcher_user(sub_q.question, sources_text)}
        ],
        response_format={"type": "json_object"},
        max_tokens=1200
    )

    raw = response.choices[0].message.content or "{}"
    data = json.loads(raw)

    finding = ResearchFinding(
        sub_question_id=sub_q.id,
        sub_question=sub_q.question,
        agent_id=agent_id,
        key_points=data.get("key_points", []),
        supporting_sources=top_scraped,
        synthesis=data.get("synthesis", ""),
        confidence=float(data.get("confidence", 0.5)),
        sources_used=len(top_scraped)
    )
    print(f"[{agent_id}] Complete — {len(finding.key_points)} key points, {finding.sources_used} sources")
    return finding
