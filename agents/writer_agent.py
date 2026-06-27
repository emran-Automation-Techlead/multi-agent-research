import json
from typing import Generator, List
import anthropic
from models import ResearchFinding, CritiqueReport, ResearchReport, Citation
from prompts import WRITER_SYSTEM, writer_user
from config import settings

_claude = anthropic.Anthropic(api_key=settings.anthropic_api_key)


def _build_citations(findings: List[ResearchFinding]) -> tuple[List[Citation], str]:
    """Build citation list and citation map string from findings."""
    citations = []
    citation_map_lines = []
    idx = 1
    seen = set()

    for finding in findings:
        for source in finding.supporting_sources:
            if source.url not in seen:
                seen.add(source.url)
                citations.append(Citation(index=idx, url=source.url, title=source.title))
                citation_map_lines.append(f"[{idx}] {source.title} — {source.url}")
                idx += 1

    return citations, "\n".join(citation_map_lines)


def stream_report(topic: str,
                   findings: List[ResearchFinding],
                   critique: CritiqueReport) -> Generator[str, None, None]:
    """Stream the final research report from Claude."""
    # Filter to approved findings only
    approved_ids = set(critique.approved_finding_ids)
    approved_findings = [f for f in findings if f.sub_question_id in approved_ids]

    if not approved_findings:
        approved_findings = findings  # fallback: use all if critic approved none

    citations, citation_map = _build_citations(approved_findings)

    findings_json = json.dumps([{
        "sub_question": f.sub_question,
        "key_points": f.key_points,
        "synthesis": f.synthesis
    } for f in approved_findings], indent=2)

    print(f"[writer] Writing report from {len(approved_findings)} approved findings")

    with _claude.messages.stream(
        model=settings.claude_model,
        max_tokens=3000,
        system=WRITER_SYSTEM,
        messages=[{
            "role": "user",
            "content": writer_user(
                topic,
                findings_json,
                critique.recommendation_to_writer,
                citation_map
            )
        }]
    ) as stream:
        for text in stream.text_stream:
            yield text


def build_report_object(topic: str,
                         streamed_text: str,
                         findings: List[ResearchFinding],
                         critique: CritiqueReport) -> ResearchReport:
    """Build a ResearchReport Pydantic object from the streamed text."""
    approved_findings = [f for f in findings if f.sub_question_id in set(critique.approved_finding_ids)]
    citations, _ = _build_citations(approved_findings or findings)

    # Extract executive summary (first paragraph after "## Executive Summary")
    exec_summary = ""
    if "## Executive Summary" in streamed_text:
        parts = streamed_text.split("## Executive Summary")
        if len(parts) > 1:
            next_section = parts[1].split("##")[0].strip()
            exec_summary = next_section[:500]

    return ResearchReport(
        title=f"Research Report: {topic}",
        executive_summary=exec_summary,
        full_text=streamed_text,
        citations=citations,
        total_sources=sum(f.sources_used for f in findings),
        quality_score=critique.overall_quality,
        limitations=[]
    )
