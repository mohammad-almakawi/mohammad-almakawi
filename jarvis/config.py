"""إعدادات جارفس — عدّلها كما تريد."""
import os
from pathlib import Path

# النموذج المستخدم لكل الأدمغة (يمكنك تغييره لكل دماغ في BRAIN_EFFORT أو هنا)
MODEL = os.environ.get("JARVIS_MODEL", "claude-opus-5-5")

# مستوى "التفكير" لكل دماغ: low / medium / high / xhigh / max
BRAIN_EFFORT = {
    "router": "low",        # الموجّه: سريع وخفيف
    "planner": "medium",    # المخطط: يقسم المهام المعقدة
    "system": "medium",     # دماغ التحكم بالحاسوب
    "coder": "high",        # دماغ البرمجة
    "researcher": "medium", # دماغ البحث على الإنترنت
    "memory": "low",        # دماغ الذاكرة
    "chat": "low",          # دماغ المحادثة العامة
    "synthesizer": "medium" # الدماغ الذي يدمج إجابات الأدمغة
}

# أقصى عدد خطوات أدوات لكل دماغ في المهمة الواحدة
MAX_TOOL_STEPS = 15

# مجلد بيانات جارفس (الذاكرة والسجل)
DATA_DIR = Path(os.environ.get("JARVIS_HOME", Path.home() / ".jarvis"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
MEMORY_FILE = DATA_DIR / "memory.json"

# الأوامر الخطيرة تحتاج موافقتك دائماً. اجعلها False لطلب الموافقة على كل أمر.
AUTO_APPROVE_SAFE_COMMANDS = True

# الاسم الذي يناديك به جارفس
USER_TITLE = os.environ.get("JARVIS_USER_TITLE", "سيدي")
