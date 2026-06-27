import json
import openai
from typing import List
from models import ResearchFinding, CritiqueReport
from prompts import CRITIC_SYSTEM, critic_user
from config import settings

_oai = openai.OpenAI(api_key=settings.openai_api_key)


def evaluate(findings: List[ResearchFinding]) -> CritiqueReport:
    """Use GPT-4o to quality-check all research findings."""
    print(f"[critic] Evaluating {len(findings)} findings")

    # Build compact findings summary for the prompt
    findings_json = json.dumps([{
        "id": f.sub_question_id,
        "question": f.sub_question,
        "key_points": f.key_points,
        "synthesis": f.synthesis,
        "confidence": f.confidence,
        "sources_used": f.sources_used
    } for f in findings], indent=2)

    response = _oai.chat.completions.create(
        model=settings.openai_critic_model,
        messages=[
            {"role": "system", "content": CRITIC_SYSTEM},
            {"role": "user", "content": critic_user(findings_json)}
        ],
        response_format={"type": "json_object"},
        max_tokens=2000
    )

    raw = response.choices[0].message.content or "{}"
    data = json.loads(raw)

    # Ensure all findings are approved if critic returns empty list
    if not data.get("approved_finding_ids"):
        data["approved_finding_ids"] = [f.sub_question_id for f in findings]

    critique = CritiqueReport.model_validate(data)
    print(f"[critic] {len(critique.approved_finding_ids)}/{len(findings)} findings approved, quality: {critique.overall_quality:.2f}")
    return critique
