import asyncio
import os
import tempfile
from dotenv import load_dotenv
load_dotenv()

import gradio as gr
from models import ResearchDepth, AgentStatus, AgentStatusUpdate
from orchestrator import ResearchOrchestrator
from report_service import generate_markdown_export, generate_pdf_export

# ---- Status dashboard HTML renderer ----

_STATUS_ICONS = {
    AgentStatus.IDLE: ("○", "#9ca3af"),
    AgentStatus.PLANNING: ("◎", "#3b82f6"),
    AgentStatus.SEARCHING: ("↻", "#3b82f6"),
    AgentStatus.ANALYZING: ("◈", "#8b5cf6"),
    AgentStatus.CRITIQUING: ("◉", "#f59e0b"),
    AgentStatus.WRITING: ("✍", "#8b5cf6"),
    AgentStatus.COMPLETE: ("✓", "#22c55e"),
    AgentStatus.ERROR: ("✗", "#ef4444"),
}

_PULSE_STATUSES = {AgentStatus.PLANNING, AgentStatus.SEARCHING,
                   AgentStatus.ANALYZING, AgentStatus.CRITIQUING, AgentStatus.WRITING}


def render_dashboard(statuses: dict) -> str:
    if not statuses:
        return """<div style="padding:16px; background:#0f172a; border-radius:10px; color:#94a3b8;
        font-family:monospace; font-size:13px;">Waiting to start...</div>"""

    rows = []
    for agent_id, upd in statuses.items():
        if isinstance(upd, dict):
            upd = AgentStatusUpdate(**upd)
        icon, color = _STATUS_ICONS.get(upd.status, ("?", "#fff"))
        pulse = "animation: pulse 1s infinite;" if upd.status in _PULSE_STATUSES else ""
        elapsed = f"{upd.elapsed_seconds:.1f}s" if upd.elapsed_seconds > 0 else ""
        rows.append(f"""
        <div style="display:flex; align-items:center; padding:6px 0; border-bottom:1px solid #1e293b;">
          <span style="color:{color}; font-size:16px; width:24px; {pulse}">{icon}</span>
          <span style="color:#e2e8f0; width:140px; font-weight:500;">{upd.agent_name}</span>
          <span style="color:{color}; flex:1; font-size:12px;">{upd.message}</span>
          <span style="color:#64748b; font-size:11px; width:50px; text-align:right;">{elapsed}</span>
        </div>""")

    return f"""
    <style>@keyframes pulse {{ 0%,100%{{opacity:1}} 50%{{opacity:0.4}} }}</style>
    <div style="padding:14px 16px; background:#0f172a; border-radius:10px;
    font-family:'JetBrains Mono',monospace; font-size:13px;">
      <div style="color:#3b82f6; font-weight:700; font-size:11px; letter-spacing:0.1em;
      margin-bottom:10px;">AGENT PIPELINE STATUS</div>
      {"".join(rows)}
    </div>"""


# ---- Main pipeline runner ----

async def run_pipeline(topic: str, depth_label: str):
    if not topic or len(topic.strip()) < 5:
        yield render_dashboard({}), "", "", gr.update(value=None)
        return

    depth = ResearchDepth(depth_label)
    orchestrator = ResearchOrchestrator()

    sources_md = ""
    quality_md = ""

    async for statuses, report_text in orchestrator.run(topic, depth):
        yield render_dashboard(statuses), report_text, sources_md, gr.update(value=None)

    # Build sources table after completion
    if orchestrator.last_report:
        rep = orchestrator.last_report
        sources_md = "## Sources Used\n\n" + "\n".join(
            f"{c.index}. [{c.title}]({c.url})" for c in rep.citations
        )
        quality_md = f"""## Research Quality Report

**Overall Quality Score:** {rep.quality_score:.0%}
**Total Sources:** {rep.total_sources}
**Citations:** {len(rep.citations)}
"""
        yield render_dashboard(orchestrator.get_statuses()), rep.full_text, sources_md, gr.update(value=None)


# ---- Export handlers ----

_last_orchestrator = None


def export_md_handler(topic: str, report_text: str):
    if not report_text:
        return gr.update(value=None)
    from models import ResearchReport
    rep = ResearchReport(
        title=f"Research Report: {topic}",
        executive_summary="",
        full_text=report_text,
        citations=[],
        total_sources=0,
        quality_score=0.0
    )
    content = generate_markdown_export(rep)
    path = os.path.join(tempfile.gettempdir(), "agentflow_report.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(content)
    return gr.update(value=path)


def export_pdf_handler(topic: str, report_text: str):
    if not report_text:
        return gr.update(value=None)
    from models import ResearchReport
    rep = ResearchReport(
        title=f"Research Report: {topic}",
        executive_summary="",
        full_text=report_text,
        citations=[],
        total_sources=0,
        quality_score=0.0
    )
    pdf = generate_pdf_export(rep)
    path = os.path.join(tempfile.gettempdir(), "agentflow_report.pdf")
    with open(path, "wb") as f:
        f.write(pdf)
    return gr.update(value=path)


# ---- UI ----

CUSTOM_CSS = """
#header { text-align:center; padding:20px 0 10px; }
#header h1 { font-size:2.2em; color:#1e40af; margin:0; }
#header p  { color:#6b7280; margin:4px 0 0; }
"""

with gr.Blocks(theme=gr.themes.Soft(), css=CUSTOM_CSS, title="AgentFlow Research") as demo:

    gr.HTML("""
    <div id="header">
      <h1>🔬 AgentFlow Research</h1>
      <p>Multi-Agent Autonomous Research System — Planner · Researchers · Critic · Writer</p>
    </div>
    """)

    with gr.Row():
        # ---- Left: Controls ----
        with gr.Column(scale=1):
            gr.Markdown("### Research Topic")
            topic_input = gr.Textbox(
                label="What do you want to research?",
                placeholder="e.g. The future of AI agents in enterprise software",
                lines=4
            )
            depth_radio = gr.Radio(
                choices=["Quick", "Standard", "Deep"],
                value="Standard",
                label="Research Depth",
                info="Quick: 3 agents | Standard: 4 | Deep: 5"
            )
            launch_btn = gr.Button("Launch Research", variant="primary")

        # ---- Right: Output ----
        with gr.Column(scale=2):
            dashboard_html = gr.HTML(render_dashboard({}))

            with gr.Tabs():
                with gr.Tab("Live Report"):
                    report_output = gr.Markdown("")
                with gr.Tab("Sources"):
                    sources_output = gr.Markdown("")

    with gr.Row():
        export_md_btn = gr.Button("Export Markdown")
        export_pdf_btn = gr.Button("Export PDF")
        download_file = gr.File(label="Download")

    # ---- Event wiring ----
    launch_btn.click(
        fn=run_pipeline,
        inputs=[topic_input, depth_radio],
        outputs=[dashboard_html, report_output, sources_output, download_file],
        queue=True
    )

    export_md_btn.click(
        fn=export_md_handler,
        inputs=[topic_input, report_output],
        outputs=[download_file]
    )
    export_pdf_btn.click(
        fn=export_pdf_handler,
        inputs=[topic_input, report_output],
        outputs=[download_file]
    )


if __name__ == "__main__":
    demo.queue()
    demo.launch(server_name="0.0.0.0", server_port=7861, share=False)
