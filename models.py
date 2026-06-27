from enum import Enum
from typing import List, Optional
from pydantic import BaseModel, Field


# ---- Enums ----

class AgentStatus(str, Enum):
    IDLE = "idle"
    PLANNING = "planning"
    SEARCHING = "searching"
    ANALYZING = "analyzing"
    CRITIQUING = "critiquing"
    WRITING = "writing"
    COMPLETE = "complete"
    ERROR = "error"

class ResearchDepth(str, Enum):
    QUICK = "Quick"
    STANDARD = "Standard"
    DEEP = "Deep"

class SourceType(str, Enum):
    ACADEMIC = "Academic"
    NEWS = "News"
    OFFICIAL = "Official"
    BLOG = "Blog"
    UNKNOWN = "Unknown"


# ---- Planner output ----

class SubQuestion(BaseModel):
    id: str
    question: str
    search_queries: List[str]
    scope: str
    priority: int = Field(ge=1, le=5)

class ResearchPlan(BaseModel):
    topic: str
    research_question: str
    sub_questions: List[SubQuestion]
    depth: ResearchDepth
    context_notes: str = ""


# ---- Tool outputs ----

class SearchResult(BaseModel):
    url: str
    title: str
    snippet: str
    source_type: SourceType = SourceType.UNKNOWN

class ScrapedContent(BaseModel):
    url: str
    title: str
    content: str
    word_count: int
    credibility_score: float = Field(ge=0.0, le=1.0)


# ---- Researcher output ----

class ResearchFinding(BaseModel):
    sub_question_id: str
    sub_question: str
    agent_id: str
    key_points: List[str]
    supporting_sources: List[ScrapedContent]
    synthesis: str
    confidence: float = Field(ge=0.0, le=1.0)
    sources_used: int


# ---- Critic output ----

class PointVerdict(BaseModel):
    claim: str
    approved: bool
    reason: str

class FindingCritique(BaseModel):
    finding_id: str
    quality_score: float = Field(ge=0.0, le=1.0)
    point_verdicts: List[PointVerdict]
    consistency_issues: List[str] = []
    improvement_notes: str = ""

class CritiqueReport(BaseModel):
    overall_quality: float = Field(ge=0.0, le=1.0)
    approved_finding_ids: List[str]
    finding_critiques: List[FindingCritique]
    cross_finding_conflicts: List[str] = []
    hallucination_risk_flags: List[str] = []
    recommendation_to_writer: str = ""


# ---- Final report ----

class Citation(BaseModel):
    index: int
    url: str
    title: str

class ResearchReport(BaseModel):
    title: str
    executive_summary: str
    full_text: str
    citations: List[Citation]
    total_sources: int
    quality_score: float
    limitations: List[str] = []


# ---- Status broadcasting ----

class AgentStatusUpdate(BaseModel):
    agent_id: str
    agent_name: str
    status: AgentStatus
    message: str
    elapsed_seconds: float = 0.0
