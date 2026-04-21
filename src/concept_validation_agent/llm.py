from __future__ import annotations

import json
import os
from dataclasses import dataclass
from typing import Any, Protocol
from urllib import error, request

from .models import AnalysisResult, Critique, DecisionMemo, EvidenceBundle, InterviewTranscript, Persona, ProductBrief, ResearchPlan


def _json_dump(payload: Any) -> str:
    return json.dumps(payload, ensure_ascii=False, separators=(",", ":"))


def _extract_json(text: str) -> dict[str, Any]:
    stripped = text.strip()
    if not stripped:
        raise ValueError("The LLM returned an empty response.")
    try:
        parsed = json.loads(stripped)
        if isinstance(parsed, dict):
            return parsed
        raise ValueError("The LLM returned JSON, but it was not a JSON object.")
    except json.JSONDecodeError:
        start = stripped.find("{")
        end = stripped.rfind("}")
        if start >= 0 and end > start:
            parsed = json.loads(stripped[start : end + 1])
            if isinstance(parsed, dict):
                return parsed
        raise


class PipelineLlmHelper(Protocol):
    def generate_analysis(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        interviews: list[InterviewTranscript],
        baseline: AnalysisResult,
    ) -> dict[str, Any] | None:
        ...

    def generate_critiques(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        baseline: list[Critique],
    ) -> dict[str, Any] | None:
        ...

    def generate_report(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        critiques: list[Critique],
        baseline: DecisionMemo,
    ) -> dict[str, Any] | None:
        ...


@dataclass(slots=True)
class KimiStructuredClient:
    api_key: str
    model: str = "kimi-k2-turbo-preview"
    timeout_seconds: float = 60.0
    endpoint: str = "https://api.moonshot.cn/v1/chat/completions"

    def generate_json(self, *, system_prompt: str, payload: dict[str, Any]) -> dict[str, Any]:
        messages = [
            {
                "role": "system",
                "content": (
                    f"{system_prompt}\n"
                    "Return valid JSON only. Do not wrap it in markdown fences."
                ),
            },
            {"role": "user", "content": _json_dump(payload)},
        ]
        body = {
            "model": self.model,
            "messages": messages,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
        }
        try:
            return self._post_json(body)
        except RuntimeError:
            fallback_body = dict(body)
            fallback_body.pop("response_format", None)
            return self._post_json(fallback_body)

    def _post_json(self, body: dict[str, Any]) -> dict[str, Any]:
        raw = _json_dump(body).encode("utf-8")
        req = request.Request(
            self.endpoint,
            data=raw,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {self.api_key}",
            },
        )
        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except error.HTTPError as exc:
            error_body = exc.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"Kimi API request failed with HTTP {exc.code}: {error_body}") from exc
        except error.URLError as exc:
            raise RuntimeError(f"Kimi API request failed: {exc.reason}") from exc

        message = payload["choices"][0]["message"]["content"]
        if isinstance(message, list):
            message = "".join(part.get("text", "") for part in message if isinstance(part, dict))
        if not isinstance(message, str):
            raise RuntimeError("Kimi API response did not contain text content.")
        return _extract_json(message)

    @classmethod
    def from_env(
        cls,
        *,
        model: str = "kimi-k2-turbo-preview",
        timeout_seconds: float = 60.0,
        api_key_env: str = "MOONSHOT_API_KEY",
    ) -> "KimiStructuredClient":
        api_key = os.getenv(api_key_env)
        if not api_key:
            raise RuntimeError(
                f"Missing Kimi API key. Set the `{api_key_env}` environment variable before enabling `--llm-provider kimi`."
            )
        return cls(api_key=api_key, model=model, timeout_seconds=timeout_seconds)


@dataclass(slots=True)
class KimiPipelineLlmHelper:
    client: KimiStructuredClient
    output_locale: str = "zh-CN"

    def _language_instruction(self) -> str:
        if self.output_locale.lower().startswith("zh"):
            return "Write every natural-language field in Simplified Chinese."
        return "Write every natural-language field in English."

    def generate_analysis(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        interviews: list[InterviewTranscript],
        baseline: AnalysisResult,
    ) -> dict[str, Any] | None:
        payload = {
            "brief": brief.to_dict(),
            "plan": plan.to_dict(),
            "baseline": baseline.to_dict(),
            "personas": [persona.to_dict() for persona in personas[:4]],
            "interviews": [interview.to_dict() for interview in interviews[:4]],
            "evidence_items": [item.to_dict() for item in evidence_bundle.items[:10]],
        }
        system_prompt = (
            "You are refining an evidence-constrained concept analysis for a consumer electronics investment gate. "
            "Use only the evidence items that are provided. "
            "Do not invent evidence ids, sources, or target segments. "
            f"{self._language_instruction()} "
            "Return a JSON object with keys `top_insights`, `top_objections`, and `target_segments`. "
            "`top_insights` and `top_objections` must be arrays of objects with `title`, `summary`, and `evidence_ids`."
        )
        return self.client.generate_json(system_prompt=system_prompt, payload=payload)

    def generate_critiques(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        baseline: list[Critique],
    ) -> dict[str, Any] | None:
        payload = {
            "brief": brief.to_dict(),
            "plan": plan.to_dict(),
            "analysis": analysis.to_dict(),
            "baseline_critiques": [critique.to_dict() for critique in baseline],
            "personas": [persona.to_dict() for persona in personas[:4]],
            "evidence_items": [item.to_dict() for item in evidence_bundle.items[:10]],
        }
        system_prompt = (
            "You are a red-team reviewer for a concept validation pipeline. "
            "Add only evidence-backed critiques that are not already obvious from the baseline critique list. "
            "Do not introduce precise currency amounts, BOM deltas, durability timelines, or frequency thresholds unless they appear verbatim in the provided brief or evidence. "
            "When in doubt, prefer qualitative language such as material spend, early durability risk, or frequent weekly use. "
            "Avoid slangy marketing language and internal metrics acronyms such as tech flex or NPS unless they appear verbatim in the provided evidence. "
            f"{self._language_instruction()} "
            "Return a JSON object with a single key `critiques`. "
            "`critiques` must be an array of objects with `title`, `summary`, `severity`, and `evidence_ids`."
        )
        return self.client.generate_json(system_prompt=system_prompt, payload=payload)

    def generate_report(
        self,
        *,
        brief: ProductBrief,
        plan: ResearchPlan,
        evidence_bundle: EvidenceBundle,
        personas: list[Persona],
        analysis: AnalysisResult,
        critiques: list[Critique],
        baseline: DecisionMemo,
    ) -> dict[str, Any] | None:
        payload = {
            "brief": brief.to_dict(),
            "plan": plan.to_dict(),
            "analysis": analysis.to_dict(),
            "critiques": [critique.to_dict() for critique in critiques],
            "personas": [persona.to_dict() for persona in personas[:4]],
            "baseline_memo": baseline.to_dict(),
            "evidence_trace": baseline.evidence_trace,
            "evidence_items": [item.to_dict() for item in evidence_bundle.items[:10]],
        }
        system_prompt = (
            "You are writing the narrative layer of an evidence-constrained investment memo. "
            "Keep the existing decision, gate score, opportunity score, and confidence framing intact. "
            "Separate evidence-backed conclusions from scenario inference. "
            "Do not introduce precise currency amounts, percentages, durability timelines, or usage-frequency thresholds unless they appear verbatim in the provided brief or evidence. "
            "Prefer qualitative or range-style wording such as material spend, early lifecycle risk, or frequent weekly use. "
            "Avoid slangy marketing language and internal metrics acronyms such as tech flex or NPS unless they appear verbatim in the provided evidence. "
            f"{self._language_instruction()} "
            "Return a JSON object with keys `evidence_findings`, `inference_notes`, `rationale`, `roi_summary`, `next_validation_steps`, and `upstream_risk_flags`. "
            "`evidence_findings`, `inference_notes`, `next_validation_steps`, and `upstream_risk_flags` must be arrays of short strings. "
            "Only put directly supported takeaways in `evidence_findings`. "
            "If `inference_notes` introduce new numbers, cost ranges, material risks, or engineering assumptions, prefix them with `Scenario estimate:` or `Advisory hypothesis:`."
        )
        return self.client.generate_json(system_prompt=system_prompt, payload=payload)
