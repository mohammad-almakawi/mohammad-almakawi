"""الدماغ الأساسي: حلقة تفكير + أدوات تتكرر حتى يُنهي الدماغ مهمته."""
import json

import anthropic

from config import BRAIN_EFFORT, MAX_TOOL_STEPS, MODEL

client = anthropic.Anthropic()  # يقرأ ANTHROPIC_API_KEY من متغيرات البيئة

BETAS = ["server-side-fallback-2026-07-01"]


def call_model(*, system: str, messages: list, effort: str, tools: list | None = None,
               output_schema: dict | None = None, max_tokens: int = 16000):
    """طلب واحد إلى Claude مع إعدادات موحّدة لكل الأدمغة."""
    output_config: dict = {"effort": effort}
    if output_schema:
        output_config["format"] = {"type": "json_schema", "schema": output_schema}
    kwargs = dict(
        model=MODEL,
        max_tokens=max_tokens,
        system=system,
        messages=messages,
        output_config=output_config,
        betas=BETAS,
        fallbacks="default",  # إن رفض النموذج الطلب، يعاد تلقائياً على نموذج بديل
    )
    if tools:
        kwargs["tools"] = tools
    return client.beta.messages.create(**kwargs)


def text_of(response) -> str:
    return "\n".join(b.text for b in response.content if b.type == "text").strip()


class Brain:
    """دماغ متخصص له شخصية (system prompt) وأدوات خاصة به."""

    name = "base"
    title = "دماغ"
    role = ""
    tools: list = []
    handlers: dict = {}

    def __init__(self, shared_context: str = ""):
        self.shared_context = shared_context

    @property
    def effort(self) -> str:
        return BRAIN_EFFORT.get(self.name, "medium")

    def system_prompt(self) -> str:
        return (f"أنت {self.title}، أحد أدمغة المساعد الشخصي جارفس على حاسوب المستخدم.\n"
                f"{self.role}\n\n"
                "أجب بلغة المستخدم (العربية افتراضياً)، بإيجاز ووضوح. "
                "إن احتجت معلومة لا تملكها فاستخدم أدواتك بدل التخمين.\n\n"
                f"معلومات معروفة عن المستخدم:\n{self.shared_context}")

    def _run_tool(self, name: str, args: dict) -> tuple[str, bool]:
        handler = self.handlers.get(name)
        if handler is None:
            return f"أداة غير معروفة: {name}", True
        try:
            return str(handler(**args)), False
        except Exception as e:  # noqa: BLE001 — نعيد الخطأ للنموذج ليتعامل معه
            return f"خطأ أثناء تنفيذ {name}: {e}", True

    def think(self, task: str, history: list | None = None, on_step=None) -> str:
        messages = list(history or []) + [{"role": "user", "content": task}]
        response = None
        for _ in range(MAX_TOOL_STEPS):
            response = call_model(system=self.system_prompt(), messages=messages,
                                  effort=self.effort, tools=self.tools or None)
            if response.stop_reason == "refusal":
                return "عذراً، لا أستطيع المساعدة في هذا الطلب."
            messages.append({"role": "assistant", "content": response.content})
            if response.stop_reason == "pause_turn":   # أداة خادم (مثل البحث) تحتاج متابعة
                continue
            tool_uses = [b for b in response.content if b.type == "tool_use"]
            if response.stop_reason != "tool_use" or not tool_uses:
                break
            results = []
            for tu in tool_uses:
                if on_step:
                    on_step(self.title, tu.name, tu.input)
                output, is_error = self._run_tool(tu.name, dict(tu.input))
                results.append({"type": "tool_result", "tool_use_id": tu.id,
                                "content": output, "is_error": is_error})
            messages.append({"role": "user", "content": results})  # كل النتائج في رسالة واحدة
        else:
            return text_of(response) + "\n(توقفت: تجاوزت الحد الأقصى لخطوات الأدوات)"
        return text_of(response)


def ask_json(system: str, prompt: str, schema: dict, effort: str) -> dict:
    """طلب يعيد JSON مضموناً حسب المخطط — يستخدمه الموجّه والمخطط."""
    response = call_model(system=system, messages=[{"role": "user", "content": prompt}],
                          effort=effort, output_schema=schema, max_tokens=4000)
    if response.stop_reason == "refusal":
        raise RuntimeError("refused")
    return json.loads(text_of(response))
