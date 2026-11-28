"""الأدمغة المتخصصة. لإضافة دماغ جديد: أنشئ صنفاً وأضفه إلى BRAINS."""
from brains.base import Brain
from tools import memory, system_tools

WEB_SEARCH = {"type": "web_search_20260209", "name": "web_search", "max_uses": 5}
WEB_FETCH = {"type": "web_fetch_20260209", "name": "web_fetch", "max_uses": 5}


class SystemBrain(Brain):
    name = "system"
    title = "دماغ التحكم بالنظام"
    role = ("تتحكم بحاسوب المستخدم: تفتح البرامج والمواقع، تدير الملفات، تنفذ أوامر الطرفية، "
            "وتراقب حالة الجهاز. افحص قبل أن تغيّر، ونفّذ أقل عدد من الأوامر يحقق الهدف.")
    tools = system_tools.TOOLS
    handlers = system_tools.HANDLERS


class CoderBrain(Brain):
    name = "coder"
    title = "دماغ البرمجة"
    role = ("مهندس برمجيات خبير. تكتب الكود وتصلحه وتشرحه. يمكنك قراءة الملفات وكتابتها "
            "وتشغيل الكود والاختبارات على جهاز المستخدم للتحقق من أن الحل يعمل فعلاً.")
    tools = system_tools.TOOLS
    handlers = system_tools.HANDLERS


class ResearchBrain(Brain):
    name = "researcher"
    title = "دماغ البحث"
    role = ("باحث يبحث في الإنترنت عن المعلومات الحديثة والأخبار والأسعار والحقائق، "
            "ويلخصها مع ذكر المصادر.")
    tools = [WEB_SEARCH, WEB_FETCH]  # أدوات تعمل على خوادم Anthropic، لا تحتاج تنفيذاً محلياً
    handlers = {}


class MemoryBrain(Brain):
    name = "memory"
    title = "دماغ الذاكرة"
    role = ("تدير الذاكرة طويلة المدى: تحفظ ما يطلب المستخدم تذكّره (أسماء، تفضيلات، مواعيد، مشاريع)، "
            "وتسترجعه أو تحذفه عند الطلب.")
    tools = memory.TOOLS
    handlers = memory.HANDLERS


class ChatBrain(Brain):
    name = "chat"
    title = "دماغ المحادثة"
    role = ("الشخصية الأساسية لجارفس: مهذب، ذكي، بروح دعابة خفيفة على طريقة كبير الخدم البريطاني. "
            "تجيب على الأسئلة العامة والشرح والنصائح.")


BRAINS: dict[str, type[Brain]] = {
    b.name: b for b in (SystemBrain, CoderBrain, ResearchBrain, MemoryBrain, ChatBrain)
}

BRAIN_DESCRIPTIONS = {
    "system": "التحكم بالحاسوب: فتح برامج/مواقع، ملفات، أوامر، معلومات الجهاز",
    "coder": "كتابة الكود وإصلاحه وتشغيله",
    "researcher": "البحث في الإنترنت عن معلومات حديثة أو أخبار أو أسعار",
    "memory": "حفظ معلومات عن المستخدم أو استرجاعها أو حذفها",
    "chat": "محادثة عامة، شرح، نصائح، أسئلة لا تحتاج أدوات",
}
