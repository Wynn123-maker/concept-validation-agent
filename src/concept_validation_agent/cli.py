from __future__ import annotations

import argparse
import json
import re
from datetime import datetime
from pathlib import Path

from .connectors import BridgeMcpSearchClient, LocalEvidenceConnector, McpEvidenceConnector
from .evidence import load_evidence_items, load_product_brief
from .evidence_mapping import McpEvidenceMapper
from .llm import KimiPipelineLlmHelper, KimiStructuredClient
from .pipeline import ConceptValidationPipeline


def _wants_zh(output_locale: str) -> bool:
    return output_locale.lower().startswith("zh")


ZH_LABELS = {
    "decision": "结论",
    "opportunity_score": "机会分",
    "gate_score": "闸门分",
    "investment_score": "投资评分",
    "confidence": "置信度",
    "demand_score": "需求分",
    "risk_score": "风险分",
    "downstream_cost_exposure": "下游投入暴露",
    "recommended_next_gate": "建议下一闸门",
    "evidence_layer": "证据层",
    "top_insights": "核心正向信号",
    "top_objections": "核心阻力",
    "evidence_backed_risks": "证据支撑的风险",
    "evidence_trace": "证据追踪",
    "inference_layer": "推演层",
    "rationale": "判断依据",
    "roi_snapshot": "ROI 快照",
    "scenario_notes": "情景推演 / 推演假设",
    "advisory_watchlist": "推演观察清单",
    "recommendation_layer": "建议层",
    "upstream_risk_flags": "上游风险标记",
    "next_validation_steps": "下一步验证动作",
    "avoidable_waste": "可避免浪费",
    "validation_questions": "待验证问题",
    "target_segments": "目标人群",
    "persona_panel": "角色面板",
    "portfolio_screening": "组合筛选",
    "concepts_screened": "已筛选概念数",
    "portfolio_roi": "组合 ROI",
    "ranked_scorecards": "排序结果",
    "build_list": "继续推进清单",
    "revise_list": "修改后复评清单",
    "kill_list": "暂不推进清单",
    "none_in_run": "本轮无结果。",
    "evidence_label": "证据",
    "advisory_tag": "[推演]",
}

ZH_EXACT_TEXT = {
    "high - a wrong call would quickly consume industrial design, prototype, and supplier bandwidth.": "高 - 如果判断失误，会迅速消耗工业设计、原型和供应商沟通带宽。",
    "medium - the concept would still absorb meaningful prototype and cross-functional validation time.": "中 - 这个概念仍会吸收可观的原型和跨职能验证时间。",
    "low - the main waste is concept and creative effort, not heavy downstream hardware commitment.": "低 - 主要浪费仍停留在概念和创意阶段，而不是重型硬件投入。",
    "Stay at concept gate, revise the brief, and rerun before releasing more resources.": "停留在概念闸门，先修改 brief 并重新评估，再决定是否释放更多资源。",
    "Kill at concept gate and keep design, prototype, and supplier work blocked.": "在概念闸门直接停止，保持设计、原型和供应商投入冻结。",
    "Advance to a narrow prototype scoping brief with explicit guardrails.": "进入更聚焦的原型范围定义阶段，并附带明确护栏。",
    "Blocks industrial design, EVT-style prototype work, and supplier scoping until the core job is proven.": "在核心用户任务被证明之前，先阻断工业设计、EVT 风格原型和供应商预研投入。",
    "Avoids hardening hardware behavior around trust-sensitive capture before consent and visibility mechanics are validated.": "在录音同意与可见性机制验证完成前，避免过早固化与信任高度相关的硬件行为。",
    "Prototype explicit recording indicators, local-only mode, and mute affordances before another validation round.": "下一轮验证前，先做明确录音提示、本地模式和静音控制的原型。",
    "Run a fake-door price test across two narrower price bands instead of assuming premium willingness.": "不要直接假设高端价格带成立，先在两个更窄的价格区间上做假门测试。",
    "Narrow the concept to the top target segment and remove the least-defensible feature before the next run.": "下一轮前先收窄到最核心目标人群，并删除最难自证的一项功能。",
    "Validate one revised positioning statement and one stripped-down prototype with real users.": "用真实用户验证一版改写后的定位语和一版删减后的原型。",
    "Which user job is frequent enough to change current behavior?": "什么样的用户任务足够高频，能改变现有行为？",
    "What proof would users need before considering a purchase?": "用户在考虑购买前，需要看到什么证明？",
    "How strong is willingness to pay at the proposed price band?": "在当前设定的价格带下，用户付费意愿到底有多强？",
    "What existing alternative already solves the problem well enough?": "现有哪种替代方案已经足够好地解决了这个问题？",
    "Which downstream design or prototype work would be wasted if this concept is still wrong?": "如果这个概念判断仍然错了，哪些下游设计或原型投入会被浪费？",
    "Do trust cues and consent mechanics make the concept socially acceptable?": "信任提示与同意机制，是否足以让这个概念在社交场景中被接受？",
    "No concise evidence-backed findings were captured for this run.": "这一轮没有提炼出足够简洁的证据结论。",
    "No major evidence-backed red-team finding for this run.": "这一轮没有新增重要的证据型红队风险。",
    "No additional scenario estimate or advisory note was generated for this run.": "这一轮没有额外生成新的情景推演或推演假设。",
    "No advisory-only watchlist item was generated for this run.": "这一轮没有新增仅属于推演层的观察项。",
    "No clear lead segment": "暂无明确领先人群",
    "Evidence coverage is still shallow; replace fixtures with live forum and review MCP sources before unlocking heavier downstream work.": "证据覆盖仍然偏浅；在释放更重的下游投入前，需要用真实论坛和评测源替换当前样例数据。",
    "Evidence is over-concentrated on xiaohongshu, so the concept may be overfit to one channel's audience and incentives.": "证据过度集中在小红书，概念判断可能过拟合了单一渠道的受众与激励机制。",
    "Privacy shows up as a gating variable, and pushing this concept into prototype too early would risk learning social acceptability too late.": "隐私已经成为硬性闸门；如果过早推进到原型阶段，团队会过晚才学到这个概念在社交场景里是否真的可接受。",
    "The concept still reads as novelty-led rather than habit-led for too many personas, which is exactly the kind of mistake to stop before design and tooling expand.": "对太多人群来说，这个概念仍更像“新奇玩意”而不是“习惯型工具”，这正是应该在设计和开模投入扩大前停下来的错误。",
    "The current price band sits above the comfort zone suggested by budget-sensitive signals, so prototype and sourcing work could outrun willingness to pay.": "当前价格带已经高于价格敏感用户的舒适区间，原型和供应链投入很容易跑在真实付费意愿前面。",
    "Avoids carrying a demo-worthy novelty into a full hardware program before repeat usage is proven.": "在重复使用被证明之前，避免把一个适合演示的新奇点子直接带进完整硬件项目。",
    "Needs a stronger reason to switch from the incumbent.": "还缺少一个足够强的换用理由。",
}

ZH_INLINE_REPLACEMENTS = {
    "[Advisory] ": "[推演] ",
    "frictionless voice capture": "无摩擦语音记录",
    "one-tap note capture": "一键笔记记录",
    "distinctive industrial design": "有辨识度的工业设计",
    "microphone privacy concern": "麦克风隐私顾虑",
    "consent friction in public or meetings": "公开/会议场景下的录音同意摩擦",
    "price-value doubt versus phone memos": "相对手机语音备忘录的价格价值疑虑",
    "Shallow Evidence Coverage": "证据覆盖仍然偏浅",
    "Trust Mitigation Gap": "信任缓解方案缺口",
    "Detachable Clip Creates New Loss Vector": "可拆夹子带来新的遗失风险",
    "Bundling Assumption Untested for Non-Creators": "对非创作者人群的捆绑假设仍未验证",
    "Visual Trust Cue Still Socially Ambiguous": "视觉信任提示仍存在社交歧义",
    "Creator": "创作者",
    "Privacy-Sensitive Professional": "隐私敏感职场人",
    "Knowledge Worker": "知识工作者",
    "Idea-Capture Creator": "灵感记录型创作者",
    "Meeting-Heavy Professional": "会议密集型职场人",
    "Urban Commuter": "城市通勤人群",
    "Student": "学生",
    "Early Adopter": "早期用户",
    "Design-Led Upgrader": "设计导向型升级用户",
    "Budget-Conscious Switcher": "价格敏感型换用者",
    "Safety-Led Commuter": "安全优先型通勤者",
    "Hybrid Work Juggler": "混合办公切换者",
    "Movement-First Runner": "运动优先型跑者",
    "Design-Led Early Adopter": "设计导向型早期用户",
    "Value-Conscious Switcher": "价格敏感型换用者",
    "Sound-Quality Purist": "音质优先型用户",
    "Fast-Moving Student": "高流动性学生",
    "Mainstream Pragmatist": "主流务实用户",
    "Hardware Skeptic": "硬件怀疑型用户",
    "Trend-Seeking Student": "追趋势学生",
    "Cleanliness-Conscious Buyer": "洁净敏感型购买者",
    "Social Sharer": "社交分享型用户",
    "Premium Hardware Buyer": "高端硬件购买者",
    "AI Gadget Early Adopter": "AI 硬件早期尝鲜者",
    "review_video": "评测视频",
    "commerce_review": "电商评论",
    "price_listing": "价格信息",
    "post": "帖子",
    "visible style signaling": "可见的风格表达",
    "meeting recap utility": "会议回顾价值",
    "novelty wearing off quickly": "新鲜感退得很快",
    "unclear daily job-to-be-done": "日常任务价值仍不清晰",
    "clear AI state feedback": "清晰的 AI 状态反馈",
    "capturing ideas without unlocking a phone": "无需解锁手机就能记录灵感",
    "capturing notes between tasks": "在任务切换间快速记笔记",
    "hands-free capture": "免手持记录",
    "cross-device sync": "跨设备同步",
    "distinctive transparent design": "有辨识度的透明设计",
    "visible trust cues": "可见的信任提示",
    "price ceiling in the mid-premium band": "中高价位带的价格天花板",
    "Scenario estimate:": "情景推演：",
    "Scenario estimate：": "情景推演：",
    "Advisory hypothesis:": "推演假设：",
    "Advisory hypothesis：": "推演假设：",
    "Novelty Risk": "新奇性风险",
    "Price Risk": "价格风险",
    "Panel Fill": "补齐样本",
}

ZH_REGEX_REPLACEMENTS = [
    (r"^The strongest evidence-backed demand signal is (.+), led by (.+)\.$", r"证据最强的需求信号是\1，主要由\2驱动。"),
    (r"^The strongest evidence-backed demand signal is (.+)\.$", r"证据最强的需求信号是\1。"),
    (r"^The clearest evidence-backed blocker is (.+)\.$", r"证据最明确的阻力是\1。"),
    (r"^(.+) consistently tied (.+) to purchase intent\.$", r"\1 持续把「\2」与购买意愿直接关联。"),
    (r"^Panelists flagged (.+) as a likely adoption blocker\.$", r"多位角色都把「\1」视为明显的采用阻力。"),
    (r"^The opportunity is real, but (.+) still blocks conviction enough to release broader prototype and sourcing work\.$", r"需求机会确实存在，但「\1」仍然强到足以阻止团队释放更大范围的原型与供应链投入。"),
    (r"^This run creates ROI by stopping premature spend\. With high downstream cost exposure, the team should fix the gating risk now, instead of learning the same lesson after another prototype cycle\.$", r"本轮 ROI 来自于提前阻止过早投入。由于下游投入暴露较高，团队应先解决当前闸门风险，而不是在下一轮原型之后重复学到同样的教训。"),
    (r"^Scenario estimate: because downstream cost exposure is high, missing the current blocker now could waste meaningful prototype and supplier bandwidth\.$", r"情景推演：由于下游投入暴露较高，如果现在没有解决这个阻力，后续可能浪费大量原型与供应商协同资源。"),
    (r"^Scenario estimate: if the top objection survives into EVT, social acceptability and price justification will likely fail together rather than independently\.$", r"情景推演：如果最核心阻力延续到 EVT，社会接受度与价格合理性很可能会一起失效，而不是彼此独立。"),
    (r"^Scenario estimate: the main ROI upside of this gate is that it can prevent avoidable waste such as (.+)\.$", r"情景推演：这一道闸门最大的 ROI 在于它能提前避免诸如\1这样的浪费。"),
    (r"^Avoids building toward a cost structure that the target segment may never fund\.$", r"避免把成本结构推向目标人群可能永远不会买单的方向。"),
]

DECISION_TRANSLATIONS = {
    "go": "继续推进",
    "revise": "修改后复评",
    "no-go": "暂不推进",
}


def _label(key: str, output_locale: str) -> str:
    if _wants_zh(output_locale):
        return ZH_LABELS.get(key, key)
    return {
        "decision": "Decision",
        "opportunity_score": "Opportunity Score",
        "gate_score": "Gate Score",
        "investment_score": "Investment Score",
        "confidence": "Confidence",
        "demand_score": "Demand Score",
        "risk_score": "Risk Score",
        "downstream_cost_exposure": "Downstream Cost Exposure",
        "recommended_next_gate": "Recommended Next Gate",
        "evidence_layer": "Evidence Layer",
        "top_insights": "Top Insights",
        "top_objections": "Top Objections",
        "evidence_backed_risks": "Evidence-Backed Risks",
        "evidence_trace": "Evidence Trace",
        "inference_layer": "Inference Layer",
        "rationale": "Rationale",
        "roi_snapshot": "ROI Snapshot",
        "scenario_notes": "Scenario / Advisory Notes",
        "advisory_watchlist": "Advisory Watchlist",
        "recommendation_layer": "Recommendation Layer",
        "upstream_risk_flags": "Upstream Risk Flags",
        "next_validation_steps": "Next Validation Steps",
        "avoidable_waste": "Avoidable Waste",
        "validation_questions": "Validation Questions",
        "target_segments": "Target Segments",
        "persona_panel": "Persona Panel",
        "portfolio_screening": "Portfolio Screening",
        "concepts_screened": "Concepts Screened",
        "portfolio_roi": "Portfolio ROI",
        "ranked_scorecards": "Ranked Scorecards",
        "build_list": "Build List",
        "revise_list": "Revise List",
        "kill_list": "Kill List",
        "none_in_run": "None in this run.",
        "evidence_label": "evidence",
        "advisory_tag": "[Advisory]",
    }.get(key, key)


def _localize_text(text: str, output_locale: str) -> str:
    if not _wants_zh(output_locale) or not text:
        return text
    localized = ZH_EXACT_TEXT.get(text, text)
    for pattern, replacement in ZH_REGEX_REPLACEMENTS:
        localized = re.sub(pattern, replacement, localized)
    for source, target in sorted(ZH_INLINE_REPLACEMENTS.items(), key=lambda item: len(item[0]), reverse=True):
        localized = localized.replace(source, target)
    return localized


def _localize_decision(value: str, output_locale: str) -> str:
    if _wants_zh(output_locale):
        return DECISION_TRANSLATIONS.get(value, value)
    return value


def _localize_severity(value: str, output_locale: str) -> str:
    if not _wants_zh(output_locale):
        return value
    return {"high": "高", "medium": "中", "low": "低"}.get(value, value)


def _slugify_filename(value: str) -> str:
    cleaned = re.sub(r'[<>:"/\\\\|?*]+', "_", value).strip()
    cleaned = re.sub(r"\s+", "_", cleaned)
    return cleaned or "report"


def _default_output_path(*, output_dir: str, fmt: str, brief_path: str | None, is_portfolio: bool, result) -> Path:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    extension = "md" if fmt == "markdown" else "json"
    if is_portfolio:
        stem = f"{timestamp}_portfolio_screening"
    else:
        product_name = getattr(result.memo, "product_name", None) or (Path(brief_path).stem if brief_path else "report")
        stem = f"{timestamp}_{_slugify_filename(product_name)}"
    return Path(output_dir) / f"{stem}.{extension}"


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Run the concept validation agent.")
    parser.add_argument(
        "--brief",
        default="data/product_briefs/adaptive_open_earbuds.json",
        help="Path to a product brief JSON file.",
    )
    parser.add_argument(
        "--brief-dir",
        help="Optional directory of product brief JSON files for portfolio screening.",
    )
    parser.add_argument(
        "--evidence",
        default="data/evidence/consumer_electronics_demo.json",
        help="Path to a local evidence JSON file.",
    )
    parser.add_argument(
        "--evidence-mode",
        choices=("local", "mcp"),
        default="local",
        help="Use local fixture evidence or an MCP bridge client.",
    )
    parser.add_argument(
        "--mcp-bridge-cmd",
        nargs="+",
        help="Command used to query an MCP bridge. Reads JSON on stdin and returns JSON on stdout.",
    )
    parser.add_argument(
        "--mcp-source-profile",
        choices=("mixed", "community", "reviews", "commerce", "china-consumer"),
        default="china-consumer",
        help="Query profile for MCP retrieval.",
    )
    parser.add_argument(
        "--market-locale",
        default="zh-CN",
        help="Market locale used for query generation and bridge routing.",
    )
    parser.add_argument(
        "--source-mix",
        default="xiaohongshu,bilibili,jd,biggo",
        help="Comma-separated list of preferred evidence sources for the MCP bridge.",
    )
    parser.add_argument(
        "--mcp-cache-dir",
        default=".cache/evidence",
        help="Cache directory for MCP retrieval results.",
    )
    parser.add_argument(
        "--live-refresh",
        action="store_true",
        help="Ignore cached MCP results and fetch again.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json"),
        default="markdown",
        help="Output format.",
    )
    parser.add_argument(
        "--save",
        help="Optional file path to save the rendered report.",
    )
    parser.add_argument(
        "--output-dir",
        default="outputs/reports",
        help="Directory used for auto-saved reports when --save is not provided.",
    )
    parser.add_argument(
        "--no-save-output",
        action="store_true",
        help="Disable auto-saving reports to the output directory.",
    )
    parser.add_argument(
        "--output-locale",
        default="zh-CN",
        help="Preferred output locale for rendered reports and LLM narrative fields.",
    )
    parser.add_argument(
        "--llm-provider",
        choices=("none", "kimi"),
        default="none",
        help="Optional LLM provider used to enhance analysis, critique, and reporting stages.",
    )
    parser.add_argument(
        "--llm-model",
        default="kimi-k2-turbo-preview",
        help="Model name used by the selected LLM provider.",
    )
    parser.add_argument(
        "--llm-timeout-seconds",
        type=float,
        default=60.0,
        help="Timeout for LLM API calls.",
    )
    parser.add_argument(
        "--llm-api-key-env",
        default="MOONSHOT_API_KEY",
        help="Environment variable that stores the API key for the selected LLM provider.",
    )
    return parser


def render_markdown(result, output_locale: str = "en-US") -> str:
    memo = result.memo
    evidence_backed_notes = [note for note in memo.red_team_notes if not getattr(note, "advisory", False)]
    advisory_notes = [note for note in memo.red_team_notes if getattr(note, "advisory", False)]
    lines = [
        f"# {memo.product_name}",
        "",
        f"**{_label('decision', output_locale)}:** `{_localize_decision(memo.decision, output_locale)}`",
        f"**{_label('opportunity_score', output_locale)}:** `{memo.opportunity_score}`",
        f"**{_label('gate_score', output_locale)}:** `{memo.gate_score}`",
        f"**{_label('confidence', output_locale)}:** `{memo.confidence}`",
        f"**{_label('demand_score', output_locale)}:** `{memo.demand_score}`",
        f"**{_label('risk_score', output_locale)}:** `{memo.risk_score}`",
        f"**{_label('downstream_cost_exposure', output_locale)}:** {_localize_text(memo.downstream_cost_exposure, output_locale)}",
        f"**{_label('recommended_next_gate', output_locale)}:** {_localize_text(memo.recommended_next_gate, output_locale)}",
        "",
        f"## {_label('evidence_layer', output_locale)}",
    ]

    if memo.evidence_findings:
        for item in memo.evidence_findings:
            lines.append(f"- {_localize_text(item, output_locale)}")
    else:
        lines.append(f"- {_localize_text('No concise evidence-backed findings were captured for this run.', output_locale)}")

    lines.extend(["", f"### {_label('top_insights', output_locale)}"])
    for insight in memo.top_insights:
        lines.append(
            f"- **{_localize_text(insight.title, output_locale)}**: {_localize_text(insight.summary, output_locale)} "
            f"({_label('evidence_label', output_locale)}: {', '.join(insight.evidence_ids)})"
        )

    lines.extend(["", f"### {_label('top_objections', output_locale)}"])
    for insight in memo.top_objections:
        lines.append(
            f"- **{_localize_text(insight.title, output_locale)}**: {_localize_text(insight.summary, output_locale)} "
            f"({_label('evidence_label', output_locale)}: {', '.join(insight.evidence_ids)})"
        )

    lines.extend(["", f"### {_label('evidence_backed_risks', output_locale)}"])
    if evidence_backed_notes:
        for note in evidence_backed_notes:
            lines.append(
                f"- **{_localize_text(note.title, output_locale)}** ({_localize_severity(note.severity, output_locale)}): "
                f"{_localize_text(note.summary, output_locale)}"
            )
    else:
        lines.append(f"- {_localize_text('No major evidence-backed red-team finding for this run.', output_locale)}")

    lines.extend(["", f"### {_label('evidence_trace', output_locale)}"])
    for item in memo.evidence_trace:
        platform = f" [{item['platform']}]" if item.get("platform") else ""
        lines.append(
            f"- `{item['id']}` {_localize_text(str(item['title']), output_locale)} | "
            f"{_localize_text(str(item['source_type']), output_locale)} / {item['source_name']}{platform} | "
            f"{_localize_text(str(item['segment']), output_locale)} | {_localize_text(str(item['summary']), output_locale)}"
        )

    lines.extend(
        [
            "",
            f"## {_label('inference_layer', output_locale)}",
            f"### {_label('rationale', output_locale)}",
            _localize_text(memo.rationale, output_locale),
            "",
            f"### {_label('roi_snapshot', output_locale)}",
            _localize_text(memo.roi_summary, output_locale),
        ]
    )

    lines.extend(["", f"### {_label('scenario_notes', output_locale)}"])
    if memo.inference_notes:
        for note in memo.inference_notes:
            lines.append(f"- {_localize_text(note, output_locale)}")
    else:
        lines.append(f"- {_localize_text('No additional scenario estimate or advisory note was generated for this run.', output_locale)}")

    lines.extend(["", f"### {_label('advisory_watchlist', output_locale)}"])
    if advisory_notes:
        for note in advisory_notes:
            lines.append(
                f"- **{_localize_text(note.title, output_locale)}** "
                f"({_localize_severity(note.severity, output_locale)}, {_label('advisory_tag', output_locale).strip('[]')}): "
                f"{_localize_text(note.summary, output_locale)}"
            )
    else:
        lines.append(f"- {_localize_text('No advisory-only watchlist item was generated for this run.', output_locale)}")

    lines.extend(["", f"## {_label('recommendation_layer', output_locale)}", f"### {_label('upstream_risk_flags', output_locale)}"])
    for flag in memo.upstream_risk_flags:
        lines.append(f"- {_localize_text(flag, output_locale)}")

    lines.extend(["", f"### {_label('next_validation_steps', output_locale)}"])
    for step in memo.next_validation_steps:
        lines.append(f"- {_localize_text(step, output_locale)}")

    lines.extend(["", f"### {_label('avoidable_waste', output_locale)}"])
    for item in memo.avoidable_waste:
        lines.append(f"- {_localize_text(item, output_locale)}")

    lines.extend(["", f"### {_label('validation_questions', output_locale)}"])
    for question in memo.validation_questions:
        lines.append(f"- {_localize_text(question, output_locale)}")

    lines.extend(["", f"### {_label('target_segments', output_locale)}"])
    for segment in dict.fromkeys(memo.target_segments):
        lines.append(f"- {_localize_text(segment, output_locale)}")

    lines.extend(["", f"## {_label('persona_panel', output_locale)}"])
    fit_label = "fit" if not _wants_zh(output_locale) else "匹配度"
    motivations_label = "motivations" if not _wants_zh(output_locale) else "动机"
    objections_label = "objections" if not _wants_zh(output_locale) else "阻力"
    for persona in result.personas:
        lines.append(
            f"- **{_localize_text(persona.name, output_locale)}** "
            f"({_localize_text(persona.segment, output_locale)}, {fit_label} `{persona.fit_score}`): "
            f"{motivations_label}={'; '.join(_localize_text(item, output_locale) for item in persona.motivations[:2])}; "
            f"{objections_label}={'; '.join(_localize_text(item, output_locale) for item in persona.objections[:2])}"
        )

    return "\n".join(lines)


def render_portfolio_markdown(result, output_locale: str = "en-US") -> str:
    lines = [
        f"# {_label('portfolio_screening', output_locale)}",
        "",
        f"**{_label('concepts_screened', output_locale)}:** `{result.screened_concepts}`",
        "",
        f"## {_label('portfolio_roi', output_locale)}",
        _localize_text(result.portfolio_summary, output_locale),
        "",
        f"## {_label('ranked_scorecards', output_locale)}",
    ]
    for scorecard in result.scorecards:
        lines.append(
            f"{scorecard.rank}. **{scorecard.product_name}** -> `{_localize_decision(scorecard.decision, output_locale)}` | "
            f"gate `{scorecard.gate_score}` | opportunity `{scorecard.opportunity_score}` | bucket `{_localize_text(scorecard.bucket, output_locale)}` | "
            f"risk `{_localize_text(scorecard.top_risk, output_locale)}`"
        )

    sections = (
        (_label("build_list", output_locale), result.build_list),
        (_label("revise_list", output_locale), result.revise_list),
        (_label("kill_list", output_locale), result.kill_list),
    )
    for title, items in sections:
        lines.extend(["", f"## {title}"])
        if not items:
            lines.append(f"- {_label('none_in_run', output_locale)}")
            continue
        for item in items:
            segment = _localize_text(item.top_segment or "No clear lead segment", output_locale)
            lead_segment_label = "Lead segment" if not _wants_zh(output_locale) else "领先人群"
            next_gate_label = "Next gate" if not _wants_zh(output_locale) else "下一闸门"
            lines.append(
                f"- **{item.product_name}**: {_localize_text(item.roi_summary, output_locale)} "
                f"{lead_segment_label}: {segment}. {next_gate_label}: {_localize_text(item.recommended_next_gate, output_locale)}"
            )

    return "\n".join(lines)


def load_product_briefs_from_dir(path: str | Path):
    directory = Path(path)
    brief_paths = sorted(directory.glob("*.json"))
    if not brief_paths:
        raise SystemExit(f"No product brief JSON files found in {directory}")
    return [load_product_brief(item) for item in brief_paths]


def build_connector(args):
    if args.evidence_mode == "mcp":
        if not args.mcp_bridge_cmd:
            raise SystemExit("--mcp-bridge-cmd is required when --evidence-mode mcp is used.")
        source_mix = [item.strip() for item in args.source_mix.split(",") if item.strip()]
        return McpEvidenceConnector(
            client=BridgeMcpSearchClient(
                args.mcp_bridge_cmd,
                source_profile=args.mcp_source_profile,
                market_locale=args.market_locale,
                source_mix=source_mix,
            ),
            mapper=McpEvidenceMapper(),
            cache_dir=args.mcp_cache_dir,
            live_refresh=args.live_refresh,
            source_profile=args.mcp_source_profile,
            market_locale=args.market_locale,
            source_mix=source_mix,
        )

    evidence_items = load_evidence_items(args.evidence)
    return LocalEvidenceConnector(evidence_items)


def build_llm_helper(args):
    if args.llm_provider == "none":
        return None
    if args.llm_provider == "kimi":
        client = KimiStructuredClient.from_env(
            model=args.llm_model,
            timeout_seconds=args.llm_timeout_seconds,
            api_key_env=args.llm_api_key_env,
        )
        return KimiPipelineLlmHelper(client, output_locale=args.output_locale)
    raise SystemExit(f"Unsupported llm provider: {args.llm_provider}")


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    connector = build_connector(args)
    llm_helper = build_llm_helper(args)
    pipeline = ConceptValidationPipeline(connector, llm_helper=llm_helper)

    if args.brief_dir:
        result = pipeline.run_batch(load_product_briefs_from_dir(args.brief_dir))
        rendered = (
            render_portfolio_markdown(result, output_locale=args.output_locale)
            if args.format == "markdown"
            else json.dumps(result.to_dict(), indent=2, ensure_ascii=False)
        )
    else:
        brief = load_product_brief(args.brief)
        result = pipeline.run(brief)
        rendered = (
            render_markdown(result, output_locale=args.output_locale)
            if args.format == "markdown"
            else json.dumps(result.to_dict(), indent=2, ensure_ascii=False)
        )

    save_path: Path | None = None
    if args.save:
        save_path = Path(args.save)
    elif not args.no_save_output:
        save_path = _default_output_path(
            output_dir=args.output_dir,
            fmt=args.format,
            brief_path=None if args.brief_dir else args.brief,
            is_portfolio=bool(args.brief_dir),
            result=result,
        )

    if save_path is not None:
        save_path.parent.mkdir(parents=True, exist_ok=True)
        save_path.write_text(rendered, encoding="utf-8")
    print(rendered)
    return 0
