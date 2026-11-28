"""
المنسّق — قلب الخوارزمية متعددة الأدمغة:

  1. الموجّه (Router)  : يقرر هل الطلب بسيط (دماغ واحد) أم مركّب (عدة أدمغة).
  2. المخطط (Planner)  : للطلبات المركبة، يقسمها إلى مهام فرعية ويحدد لكل مهمة دماغاً وتبعياتها.
  3. التنفيذ           : المهام المستقلة تعمل بالتوازي، والمعتمدة على غيرها تنتظر نتائج ما قبلها.
  4. الدامج (Synthesizer): يدمج نتائج الأدمغة في إجابة واحدة متماسكة بصوت جارفس.
"""
from concurrent.futures import ThreadPoolExecutor

from brains.base import ask_json, call_model, text_of
from brains.specialists import BRAIN_DESCRIPTIONS, BRAINS
from config import BRAIN_EFFORT, USER_TITLE
from tools import memory

BRAIN_NAMES = list(BRAINS)
BRAIN_LIST = "\n".join(f"- {k}: {v}" for k, v in BRAIN_DESCRIPTIONS.items())

ROUTER_SCHEMA = {
    "type": "object",
    "properties": {
        "mode": {"type": "string", "enum": ["single", "multi"]},
        "brain": {"type": "string", "enum": BRAIN_NAMES},
        "reason": {"type": "string"},
    },
    "required": ["mode", "brain", "reason"],
    "additionalProperties": False,
}

PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "steps": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "integer"},
                    "brain": {"type": "string", "enum": BRAIN_NAMES},
                    "task": {"type": "string"},
                    "depends_on": {"type": "array", "items": {"type": "integer"}},
                },
                "required": ["id", "brain", "task", "depends_on"],
                "additionalProperties": False,
            },
        }
    },
    "required": ["steps"],
    "additionalProperties": False,
}


class Jarvis:
    def __init__(self, on_event=None):
        self.history: list = []          # سجل المحادثة القصير (نص فقط)
        self.on_event = on_event or (lambda kind, msg: None)

    # ---------- 1. التوجيه ----------
    def route(self, request: str) -> dict:
        system = ("أنت موجّه جارفس. اختر الدماغ الأنسب للطلب. استخدم mode=multi فقط إذا احتاج الطلب "
                  "فعلاً أكثر من دماغ (مثال: ابحث عن شيء ثم احفظه في ملف). الأدمغة المتاحة:\n" + BRAIN_LIST)
        context = self._recent_history_text()
        try:
            return ask_json(system, f"{context}\n\nالطلب الجديد: {request}", ROUTER_SCHEMA,
                            BRAIN_EFFORT["router"])
        except Exception:  # noqa: BLE001
            return {"mode": "single", "brain": "chat", "reason": "fallback"}

    # ---------- 2. التخطيط ----------
    def plan(self, request: str) -> list[dict]:
        system = ("أنت مخطط جارفس. قسّم الطلب إلى 2-6 مهام فرعية واضحة، لكل منها دماغ واحد. "
                  "اجعل المهام مستقلة قدر الإمكان لتعمل بالتوازي، واذكر في depends_on أرقام المهام "
                  "التي تحتاج نتائجها. الأدمغة:\n" + BRAIN_LIST)
        steps = ask_json(system, request, PLAN_SCHEMA, BRAIN_EFFORT["planner"])["steps"]
        ids = {s["id"] for s in steps}
        for s in steps:  # تجاهل التبعيات غير الصحيحة لتجنب الانتظار الأبدي
            s["depends_on"] = [d for d in s["depends_on"] if d in ids and d != s["id"]]
        return steps

    # ---------- 3. التنفيذ ----------
    def _brain(self, name: str):
        return BRAINS.get(name, BRAINS["chat"])(shared_context=memory.summary_for_prompt())

    def _on_tool(self, brain_title, tool, args):
        preview = ", ".join(f"{k}={str(v)[:60]}" for k, v in args.items())
        self.on_event("tool", f"{brain_title} ← {tool}({preview})")

    def execute_plan(self, request: str, steps: list[dict]) -> dict[int, str]:
        results: dict[int, str] = {}
        pending = {s["id"]: s for s in steps}
        with ThreadPoolExecutor(max_workers=4) as pool:
            while pending:
                ready = [s for s in pending.values() if all(d in results for d in s["depends_on"])]
                if not ready:  # تبعية دائرية: نفّذ الباقي دون انتظار
                    ready = list(pending.values())
                futures = {}
                for s in ready:
                    deps = "\n\n".join(f"نتيجة المهمة {d}:\n{results[d]}" for d in s["depends_on"] if d in results)
                    task = (f"الطلب الأصلي للمستخدم: {request}\n\nمهمتك تحديداً: {s['task']}"
                            + (f"\n\nنتائج سابقة تحتاجها:\n{deps}" if deps else ""))
                    self.on_event("brain", f"[{s['id']}] {self._brain(s['brain']).title}: {s['task']}")
                    futures[s["id"]] = pool.submit(self._brain(s["brain"]).think, task, None, self._on_tool)
                for sid, fut in futures.items():
                    try:
                        results[sid] = fut.result()
                    except Exception as e:  # noqa: BLE001
                        results[sid] = f"فشلت المهمة: {e}"
                    pending.pop(sid)
        return results

    # ---------- 4. الدمج ----------
    def synthesize(self, request: str, steps: list[dict], results: dict[int, str]) -> str:
        parts = "\n\n".join(f"### المهمة {s['id']} ({s['brain']}): {s['task']}\n{results.get(s['id'], '')}"
                            for s in steps)
        system = (f"أنت جارفس. دمج نتائج أدمغتك المتخصصة في رد واحد موجز ومتماسك للمستخدم، "
                  f"وناده بـ «{USER_TITLE}». لا تذكر تفاصيل الأدمغة الداخلية إلا إن كانت مفيدة.")
        resp = call_model(system=system, effort=BRAIN_EFFORT["synthesizer"],
                          messages=[{"role": "user", "content": f"طلب المستخدم: {request}\n\n{parts}"}])
        return text_of(resp) or parts

    # ---------- الواجهة الرئيسية ----------
    def ask(self, request: str) -> str:
        decision = self.route(request)
        self.on_event("route", f"{decision['mode']} → {decision['brain']} ({decision['reason']})")

        if decision["mode"] == "multi":
            try:
                steps = self.plan(request)
            except Exception:  # noqa: BLE001
                steps = []
            if len(steps) > 1:
                results = self.execute_plan(request, steps)
                answer = self.synthesize(request, steps, results)
                self._remember_turn(request, answer)
                return answer
            decision["brain"] = steps[0]["brain"] if steps else decision["brain"]

        brain = self._brain(decision["brain"])
        system_note = f"(ناد المستخدم بـ «{USER_TITLE}»)"
        answer = brain.think(f"{request}\n\n{system_note}", history=self.history, on_step=self._on_tool)
        self._remember_turn(request, answer)
        return answer

    def _remember_turn(self, request: str, answer: str, keep_turns: int = 8):
        self.history += [{"role": "user", "content": request},
                         {"role": "assistant", "content": answer or "..."}]
        self.history = self.history[-keep_turns * 2:]

    def _recent_history_text(self) -> str:
        if not self.history:
            return "(بداية المحادثة)"
        return "آخر المحادثة:\n" + "\n".join(
            f"{'المستخدم' if m['role'] == 'user' else 'جارفس'}: {str(m['content'])[:300]}"
            for m in self.history[-6:])
