from __future__ import annotations

from .evidence import normalize_text, tokenize
from .models import EvidenceItem, ProductBrief, ResearchPlan, RetrievedDocument


PLATFORM_ALIASES = {
    "xiaohongshu": ("xiaohongshu", "xhs", "rednote", "小红书"),
    "bilibili": ("bilibili", "b站", "哔哩哔哩"),
    "jd": ("jd", "京东"),
    "tmall": ("tmall", "天猫"),
    "smzdm": ("smzdm", "什么值得买"),
    "biggo": ("biggo",),
    "reddit": ("reddit",),
    "youtube": ("youtube",),
}

POSITIVE_PHRASES = (
    "love",
    "great",
    "helpful",
    "useful",
    "comfortable",
    "worth it",
    "clear calls",
    "very good",
    "好用",
    "很喜欢",
    "真香",
    "舒服",
    "值",
    "通勤方便",
    "颜值高",
    "做工不错",
    "通话清晰",
    "佩戴舒服",
)

NEGATIVE_PHRASES = (
    "hate",
    "annoying",
    "overpriced",
    "creepy",
    "gimmick",
    "too expensive",
    "not worth it",
    "太贵",
    "不值",
    "鸡肋",
    "智商税",
    "漏音",
    "吃灰",
    "做工一般",
    "隐私担忧",
    "退货",
)

SEGMENT_RULES = {
    "Urban Commuter": ("commute", "commuter", "transit", "walking to work", "通勤", "地铁", "公交", "上班路上"),
    "Hybrid Worker": ("hybrid work", "calls", "zoom", "office", "remote work", "办公室", "开会", "远程办公"),
    "Knowledge Worker": ("meeting", "meetings", "recap", "notes app", "follow-up", "会议纪要", "笔记", "效率"),
    "Fitness Runner": ("runner", "running", "fitness", "workout", "gym", "跑步", "健身", "运动"),
    "Creator": ("creator", "capture ideas", "voice note", "brainstorm", "创作者", "灵感", "拍视频", "内容创作"),
    "Student": ("student", "class", "campus", "lecture", "学生", "校园", "上课"),
    "Privacy-Sensitive Professional": ("privacy", "recording", "always listening", "microphone", "隐私", "录音", "监听"),
    "Design-Led Upgrader": ("design", "premium", "look", "style", "设计", "颜值", "透明", "穿搭", "桌搭"),
    "Mainstream Pragmatist": ("good enough", "default", "another gadget", "手机已经够用", "没必要"),
    "Trend-Seeking Student": ("trend", "viral", "gen z", "shareable", "种草", "潮流", "网红"),
    "Social Sharer": ("social share", "shareable", "post it", "show friends", "晒图", "发朋友圈", "出片"),
}

TAG_KEYWORDS = {
    "open-ear": ("open-ear", "open ear", "开放式", "开放耳"),
    "comfort": ("comfort", "comfortable", "舒服", "佩戴舒服"),
    "commute": ("commute", "commuter", "transit", "通勤", "上班"),
    "fitness": ("fitness", "runner", "running", "workout", "健身", "跑步"),
    "call-quality": ("call quality", "calls", "microphone", "mic", "通话", "麦克风"),
    "battery": ("battery", "all day", "续航", "电量"),
    "voice-capture": ("voice note", "voice capture", "capture ideas", "record ideas", "语音记录", "记录灵感"),
    "notes": ("notes", "note app", "memo", "笔记", "备忘"),
    "privacy": ("privacy", "recording", "always listening", "microphone", "隐私", "录音", "监听"),
    "design": ("design", "style", "premium", "look", "设计", "颜值", "透明"),
    "gimmick": ("gimmick", "party trick", "鸡肋", "智商税"),
    "novelty": ("novelty", "fun once", "新鲜感", "吃灰"),
    "refill": ("refill", "cartridge", "replaceable scent", "补充装", "换香片"),
    "scent": ("scent", "smell", "perfume", "香味", "香薰"),
    "clip": ("clip", "clipped", "attachment", "夹子", "夹扣"),
    "multipoint": ("multipoint", "switch devices", "device switching", "多设备", "切换设备"),
    "phone-case": ("phone case", "phone-case", "手机壳"),
}

SIGNAL_RULES = {
    "situational awareness": ("hear traffic", "aware of surroundings", "通勤能听见车", "过马路更安心"),
    "all-day comfort": ("comfortable all day", "wear for hours", "戴一天不累", "佩戴舒服"),
    "lightweight design": ("lightweight", "barely notice it", "轻", "没存在感"),
    "clear calls": ("clear calls", "call quality", "mic quality", "通话清晰", "麦克风不错"),
    "multipoint switching": ("multipoint", "switch between devices", "切换设备"),
    "secure fit": ("secure fit", "stays in place", "不容易掉"),
    "street safety": ("street safe", "safer outside", "户外更安全"),
    "frictionless voice capture": ("capture ideas quickly", "voice note instantly", "一键记录灵感", "记录想法很方便"),
    "capture ideas away from phone": ("without unlocking my phone", "away from my phone", "不用掏手机", "不用解锁手机"),
    "one-tap notes": ("one tap note", "single tap", "一键记录"),
    "meeting recap": ("meeting recap", "meeting summary", "会后总结", "会议纪要"),
    "cross-device sync": ("sync to notes", "cross-device", "同步到笔记"),
    "visible recording cue improves trust": ("visible recording light", "recording indicator", "录音灯", "录音状态清晰"),
    "clear AI state reduces trust friction": ("clear ai state", "obvious device state", "ai 状态清晰", "状态很明确"),
    "design differentiation": ("looks different", "distinctive design", "颜值高", "透明设计", "出片"),
    "social signal": ("shareable", "people ask about it", "晒图", "发朋友圈", "会被问在哪里买"),
    "premium feel": ("premium feel", "feels premium", "质感好", "精致"),
}

RISK_RULES = {
    "microphone privacy concern": ("privacy concern", "always listening", "microphone is creepy", "隐私", "监听", "偷录", "录音焦虑"),
    "recording consent friction": ("need consent", "socially awkward to record", "开会不敢用", "需要征得同意", "社交尴尬"),
    "price ceiling around 149": ("too expensive", "overpriced", "not worth 149", "太贵", "不值", "价格劝退"),
    "phone accessories above 59 face steep resistance": ("too much for a case", "overpriced for a case", "手机壳太贵", "配件太贵"),
    "novelty fades fast": ("novelty wears off", "got bored", "新鲜感过去", "吃灰"),
    "hard to explain real job-to-be-done": ("hard to explain", "unclear use case", "不知道有什么用", "使用场景不清晰"),
    "phone already good enough": ("my phone already does this", "voice memos are enough", "手机已经够用", "语音备忘录就够用"),
    "extra device fatigue": ("another gadget", "one more device", "多一个设备", "不想多带"),
    "clip can feel easy to lose": ("easy to lose", "lose the clip", "夹子容易丢"),
    "scent refill friction": ("need refills", "replace cartridges", "补充装麻烦", "换香片麻烦"),
    "hygiene concern near phone face": ("hygiene", "close to my face", "卫生", "靠脸太近"),
    "battery anxiety if under 8 hours": ("battery dies", "won't last all day", "续航焦虑", "电量不够"),
    "sound leakage": ("sound leakage", "others can hear it", "漏音"),
    "bass compromise": ("weak bass", "not enough bass", "低音不够"),
    "switching reluctance without ANC": ("would rather get anc", "needs anc", "没降噪", "想要 anc"),
    "repeat usage drops after first week": ("stopped using it", "after a week", "一周后就吃灰"),
    "ambiguous AI state kills trust": ("do not know when it is on", "unclear ai state", "不清楚是不是在录音"),
    "quality-control concerns": ("build quality", "质量问题", "品控", "做工一般", "开胶", "异响", "故障"),
    "promoted content bias": ("sponsored", "paid partnership", "广告", "合作", "广子", "推广"),
}


def clamp(value: float, lower: float, upper: float) -> float:
    return max(lower, min(upper, value))


def contains_any(text: str, keywords: tuple[str, ...]) -> bool:
    return any(keyword in text for keyword in keywords)


class McpEvidenceMapper:
    def map_documents(
        self,
        documents: list[RetrievedDocument],
        brief: ProductBrief,
        plan: ResearchPlan,
    ) -> list[EvidenceItem]:
        items: list[EvidenceItem] = []
        for index, document in enumerate(documents, start=1):
            platform = self._infer_platform(document)
            metadata = dict(document.metadata)
            metadata.setdefault("platform", platform)
            text = normalize_text(
                " ".join(
                    part
                    for part in (
                        document.title,
                        document.snippet,
                        platform,
                        str(metadata.get("content_type", "")),
                    )
                    if part
                )
            )
            tags = self._infer_tags(text, brief, plan, platform)
            signals = self._infer_signals(text, platform)
            risks = self._infer_risks(text, brief, metadata)
            sentiment = self._infer_sentiment(text, signals, risks, brief, metadata)
            segment = self._infer_segment(text, brief, plan, platform)
            competitors = self._infer_competitors(text, brief)

            if not signals and sentiment > 0:
                fallback_signal = self._fallback_signal(tags)
                if fallback_signal:
                    signals.append(fallback_signal)
            if not risks and sentiment < 0:
                fallback_risk = self._fallback_risk(tags)
                if fallback_risk:
                    risks.append(fallback_risk)

            source_name = document.source_name or platform.title()
            items.append(
                EvidenceItem(
                    id=f"MCP-{index:03d}-{document.id}",
                    category=brief.category if tags else "general",
                    title=document.title,
                    source_type=document.source_type,
                    source_name=source_name,
                    summary=document.snippet,
                    sentiment=sentiment,
                    tags=sorted(tags) or [brief.category],
                    segment=segment,
                    signals=signals[:4],
                    risks=risks[:4],
                    competitors=competitors,
                    source_url=document.source_url,
                    published_at=document.published_at,
                    quote=document.snippet[:220] if document.snippet else None,
                    metadata=metadata,
                )
            )
        return items

    def _infer_platform(self, document: RetrievedDocument) -> str:
        metadata_platform = str(document.metadata.get("platform", "")).strip().lower()
        if metadata_platform:
            return metadata_platform

        source_text = normalize_text(document.source_name)
        for canonical, aliases in PLATFORM_ALIASES.items():
            if any(alias.lower() in source_text for alias in aliases):
                return canonical
        return source_text or "community"

    def _infer_tags(self, text: str, brief: ProductBrief, plan: ResearchPlan, platform: str) -> set[str]:
        tags = {brief.category}
        text_tokens = tokenize(text)
        for tag in plan.search_tags:
            tag_tokens = tokenize(tag.replace("-", " "))
            if tag_tokens and tag_tokens.intersection(text_tokens):
                tags.add(tag)
        for tag, keywords in TAG_KEYWORDS.items():
            if contains_any(text, keywords):
                tags.add(tag)
        if platform == "xiaohongshu" and contains_any(text, ("颜值", "穿搭", "桌搭", "透明")):
            tags.add("design")
        if platform in {"jd", "tmall", "smzdm"}:
            tags.add("price-sensitive")
        if platform == "biggo":
            tags.add("price-comparison")
        return tags

    def _infer_segment(self, text: str, brief: ProductBrief, plan: ResearchPlan, platform: str) -> str:
        for segment, keywords in SEGMENT_RULES.items():
            if contains_any(text, keywords):
                return segment
        if platform == "xiaohongshu" and "design" in brief.concept_tags:
            return "Design-Led Upgrader"
        if platform == "bilibili" and brief.category == "audio":
            return "Hybrid Worker"
        return plan.target_segments[0] if plan.target_segments else brief.target_market

    def _infer_signals(self, text: str, platform: str) -> list[str]:
        signals = [signal for signal, keywords in SIGNAL_RULES.items() if contains_any(text, keywords)]
        if platform == "xiaohongshu" and contains_any(text, ("颜值", "出片", "透明设计")):
            signals.append("design differentiation")
        if platform == "xiaohongshu" and contains_any(text, ("会被问", "种草", "晒图")):
            signals.append("social signal")
        return list(dict.fromkeys(signals))

    def _infer_risks(self, text: str, brief: ProductBrief, metadata: dict[str, object]) -> list[str]:
        risks = [risk for risk, keywords in RISK_RULES.items() if contains_any(text, keywords)]
        if metadata.get("is_sponsored") and "promoted content bias" not in risks:
            risks.append("promoted content bias")
        if brief.category == "accessory" and contains_any(text, ("太贵", "手机壳太贵")):
            if "phone accessories above 59 face steep resistance" not in risks:
                risks.append("phone accessories above 59 face steep resistance")
        return list(dict.fromkeys(risks))

    def _infer_competitors(self, text: str, brief: ProductBrief) -> list[str]:
        text_tokens = tokenize(text)
        competitors = []
        for competitor in brief.competitor_refs:
            competitor_tokens = tokenize(competitor)
            if competitor_tokens and competitor_tokens.intersection(text_tokens):
                competitors.append(competitor)
        return competitors

    def _infer_sentiment(
        self,
        text: str,
        signals: list[str],
        risks: list[str],
        brief: ProductBrief,
        metadata: dict[str, object],
    ) -> float:
        positive_hits = len(signals)
        negative_hits = len(risks)

        positive_hits += sum(1 for phrase in POSITIVE_PHRASES if phrase in text)
        negative_hits += sum(1 for phrase in NEGATIVE_PHRASES if phrase in text)

        if metadata.get("is_sponsored"):
            negative_hits += 1

        raw = (positive_hits - negative_hits) * 0.18
        if positive_hits and not negative_hits:
            raw += 0.16
        if negative_hits and not positive_hits:
            raw -= 0.16

        if metadata.get("likes") and positive_hits > negative_hits:
            raw += 0.05
        if brief.category == "accessory" and any(
            risk in risks
            for risk in (
                "novelty fades fast",
                "phone accessories above 59 face steep resistance",
            )
        ):
            raw -= 0.08

        if raw == 0.0 and signals:
            raw = 0.16
        if raw == 0.0 and risks:
            raw = -0.16
        return round(clamp(raw, -0.92, 0.92), 2)

    def _fallback_signal(self, tags: set[str]) -> str | None:
        if "voice-capture" in tags or "notes" in tags:
            return "frictionless voice capture"
        if "open-ear" in tags or "commute" in tags:
            return "situational awareness"
        if "design" in tags:
            return "design differentiation"
        return None

    def _fallback_risk(self, tags: set[str]) -> str | None:
        if "privacy" in tags:
            return "microphone privacy concern"
        if "novelty" in tags or "gimmick" in tags:
            return "novelty fades fast"
        if "scent" in tags or "refill" in tags:
            return "scent refill friction"
        if "price-sensitive" in tags:
            return "price ceiling around 149"
        return None
