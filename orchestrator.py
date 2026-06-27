import asyncio
import time
from typing import Generator, List, Dict, Callable

from models import (ResearchPlan, ResearchFinding, CritiqueReport,
                    ResearchReport, ResearchDepth, AgentStatus, AgentStatusUpdate)
from agents.planner_agent import create_research_plan
from agents.research_agent import research as run_research
from agents.critic_agent import evaluate as run_critique
from agents.writer_agent import stream_report, build_report_object


class ResearchOrchestrator:

    def __init__(self):
        self._statuses: Dict[str, AgentStatusUpdate] = {}
        self._callbacks: List[Callable] = []
        self._start_times: Dict[str, float] = {}
        self.last_report: ResearchReport = None

    # ---- Status management ----

    def register_callback(self, cb: Callable):
        self._callbacks.append(cb)

    def _update(self, agent_id: str, agent_name: str, status: AgentStatus, message: str):
        if agent_id not in self._start_times:
            self._start_times[agent_id] = time.time()
        elapsed = time.time() - self._start_times[agent_id]

        update = AgentStatusUpdate(
            agent_id=agent_id,
            agent_name=agent_name,
            status=status,
            message=message,
            elapsed_seconds=round(elapsed, 1)
        )
        self._statuses[agent_id] = update
        for cb in self._callbacks:
            cb(dict(self._statuses))

    def get_statuses(self) -> Dict[str, AgentStatusUpdate]:
        return dict(self._statuses)

    # ---- Main pipeline ----

    async def run(self, topic: str, depth: ResearchDepth) -> Generator:
        """
        Full 4-phase research pipeline.
        Yields (status_dict, accumulated_report_text) tuples for Gradio streaming.
        """
        self._statuses.clear()
        self._start_times.clear()

        # ---- Phase 1: Planning ----
        self._update("planner", "Planner", AgentStatus.PLANNING, "Decomposing topic...")
        yield self.get_statuses(), ""

        try:
            plan: ResearchPlan = await asyncio.to_thread(create_research_plan, topic, depth)
            self._update("planner", "Planner", AgentStatus.COMPLETE,
                         f"Plan ready — {len(plan.sub_questions)} sub-questions")
        except Exception as e:
            self._update("planner", "Planner", AgentStatus.ERROR, str(e))
            yield self.get_statuses(), f"❌ Planning failed: {e}"
            return

        # Register researcher slots
        for sq in plan.sub_questions:
            self._update(sq.id, f"Researcher {sq.id[-1]}", AgentStatus.IDLE, "Waiting...")

        yield self.get_statuses(), ""

        # ---- Phase 2: Parallel Research ----
        self._update("critic", "Critic", AgentStatus.IDLE, "Waiting for researchers...")
        self._update("writer", "Writer", AgentStatus.IDLE, "Waiting for critic...")
        yield self.get_statuses(), ""

        async def research_with_status(sq):
            self._update(sq.id, f"Researcher {sq.id[-1]}", AgentStatus.SEARCHING, "Searching web...")
            yield self.get_statuses(), ""
            try:
                finding = await run_research(sq.id, sq, depth)
                self._update(sq.id, f"Researcher {sq.id[-1]}", AgentStatus.COMPLETE,
                             f"{finding.sources_used} sources, {len(finding.key_points)} points")
                return finding
            except Exception as e:
                self._update(sq.id, f"Researcher {sq.id[-1]}", AgentStatus.ERROR, str(e))
                return None

        # Run all researchers in parallel
        tasks = [run_research(sq.id, sq, depth) for sq in plan.sub_questions]

        for sq in plan.sub_questions:
            self._update(sq.id, f"Researcher {sq.id[-1]}", AgentStatus.SEARCHING, "Searching...")
        yield self.get_statuses(), ""

        raw_results = await asyncio.gather(*tasks, return_exceptions=True)
        findings: List[ResearchFinding] = [r for r in raw_results if isinstance(r, ResearchFinding)]

        for sq in plan.sub_questions:
            matching = next((f for f in findings if f.sub_question_id == sq.id), None)
            if matching:
                self._update(sq.id, f"Researcher {sq.id[-1]}", AgentStatus.COMPLETE,
                             f"{matching.sources_used} sources")
            else:
                self._update(sq.id, f"Researcher {sq.id[-1]}", AgentStatus.ERROR, "Failed")

        if not findings:
            yield self.get_statuses(), "❌ All researchers failed — no findings to report."
            return

        yield self.get_statuses(), ""

        # ---- Phase 3: Critique ----
        self._update("critic", "Critic", AgentStatus.CRITIQUING, "Evaluating findings...")
        yield self.get_statuses(), ""

        try:
            critique: CritiqueReport = await asyncio.to_thread(run_critique, findings)
            self._update("critic", "Critic", AgentStatus.COMPLETE,
                         f"Quality: {critique.overall_quality:.0%}, "
                         f"{len(critique.approved_finding_ids)}/{len(findings)} approved")
        except Exception as e:
            self._update("critic", "Critic", AgentStatus.ERROR, str(e))
            # Use a permissive fallback critique
            from models import CritiqueReport
            critique = CritiqueReport(
                overall_quality=0.7,
                approved_finding_ids=[f.sub_question_id for f in findings],
                finding_critiques=[],
                recommendation_to_writer="Write a comprehensive report from the provided findings."
            )

        yield self.get_statuses(), ""

        # ---- Phase 4: Streaming Writer ----
        self._update("writer", "Writer", AgentStatus.WRITING, "Writing report...")
        yield self.get_statuses(), ""

        accumulated = ""
        try:
            for chunk in stream_report(topic, findings, critique):
                accumulated += chunk
                yield self.get_statuses(), accumulated
        except Exception as e:
            accumulated += f"\n\n_Writer error: {e}_"
            yield self.get_statuses(), accumulated

        self._update("writer", "Writer", AgentStatus.COMPLETE, "Report complete")
        self.last_report = build_report_object(topic, accumulated, findings, critique)
        yield self.get_statuses(), accumulated
