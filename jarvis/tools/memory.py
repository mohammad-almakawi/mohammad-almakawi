"""ذاكرة طويلة المدى بسيطة محفوظة في ملف JSON على جهازك."""
import json
import threading
from datetime import datetime

from config import MEMORY_FILE

_lock = threading.Lock()


def _load() -> list[dict]:
    if not MEMORY_FILE.exists():
        return []
    try:
        return json.loads(MEMORY_FILE.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []


def _save(items: list[dict]) -> None:
    MEMORY_FILE.write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")


def remember(fact: str, category: str = "عام") -> str:
    with _lock:
        items = _load()
        items.append({"fact": fact, "category": category,
                      "time": datetime.now().isoformat(timespec="seconds")})
        _save(items)
    return f"تم الحفظ في الذاكرة: {fact}"


def recall(query: str = "") -> str:
    items = _load()
    if query:
        words = [w for w in query.lower().split() if len(w) > 1]
        items = [i for i in items
                 if any(w in (i["fact"] + " " + i["category"]).lower() for w in words)] or items
    if not items:
        return "الذاكرة فارغة."
    return "\n".join(f"- [{i['category']}] {i['fact']} ({i['time']})" for i in items[-50:])


def forget(text: str) -> str:
    with _lock:
        items = _load()
        kept = [i for i in items if text not in i["fact"]]
        _save(kept)
    return f"تم حذف {len(items) - len(kept)} عنصر من الذاكرة."


def summary_for_prompt(limit: int = 20) -> str:
    """آخر الحقائق المحفوظة، تُعطى لكل الأدمغة كخلفية."""
    items = _load()[-limit:]
    if not items:
        return "(لا توجد معلومات محفوظة عن المستخدم بعد)"
    return "\n".join(f"- {i['fact']}" for i in items)


TOOLS = [
    {
        "name": "remember",
        "description": "احفظ معلومة دائمة عن المستخدم أو تفضيلاته أو مشاريعه لاستخدامها لاحقاً.",
        "input_schema": {
            "type": "object",
            "properties": {
                "fact": {"type": "string", "description": "المعلومة المراد حفظها"},
                "category": {"type": "string", "description": "تصنيف مثل: شخصي، عمل، تفضيلات"},
            },
            "required": ["fact"],
        },
    },
    {
        "name": "recall",
        "description": "ابحث في الذاكرة طويلة المدى. اترك query فارغاً لعرض كل شيء.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string"}},
            "required": [],
        },
    },
    {
        "name": "forget",
        "description": "احذف من الذاكرة كل معلومة تحتوي هذا النص.",
        "input_schema": {
            "type": "object",
            "properties": {"text": {"type": "string"}},
            "required": ["text"],
        },
    },
]

HANDLERS = {"remember": remember, "recall": recall, "forget": forget}
