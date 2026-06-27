import json
import anthropic
from models import ResearchPlan, ResearchDepth
from prompts import PLANNER_SYSTEM, planner_user
from config import settings

_claude = anthropic.Anthropic(api_key=settings.anthropic_api_key)

_DEPTH_TO_QUESTIONS = {
    ResearchDepth.QUICK: 3,
    ResearchDepth.STANDARD: 4,
    ResearchDepth.DEEP: 5
}


def create_research_plan(topic: str, depth: ResearchDepth) -> ResearchPlan:
    """Use Claude to decompose a topic into parallel sub-questions."""
    num_questions = _DEPTH_TO_QUESTIONS[depth]
    print(f"[planner] Creating {num_questions}-question plan for: {topic}")

    response = _claude.messages.create(
        model=settings.claude_model,
        max_tokens=2000,
        system=PLANNER_SYSTEM,
        messages=[{"role": "user", "content": planner_user(topic, num_questions)}]
    )

    raw = response.content[0].text.strip()
    if raw.startswith("```"):
        raw = raw.split("```")[1]
        if raw.startswith("json"):
            raw = raw[4:]

    data = json.loads(raw.strip())
    data["depth"] = depth.value
    plan = ResearchPlan.model_validate(data)
    print(f"[planner] Plan created: {len(plan.sub_questions)} sub-questions")
    return plan
