"""أدوات التحكم بالحاسوب: تشغيل أوامر، فتح برامج ومواقع، إدارة الملفات، معلومات النظام."""
import os
import platform
import re
import shutil
import subprocess
import webbrowser
from pathlib import Path

from config import AUTO_APPROVE_SAFE_COMMANDS

IS_WINDOWS = platform.system() == "Windows"

# أنماط أوامر خطيرة: تحتاج دائماً موافقة صريحة منك
DANGEROUS = re.compile(
    r"\b(rm|del|rmdir|rd|format|mkfs|shutdown|reboot|restart-computer|stop-computer|"
    r"diskpart|reg\s+delete|remove-item|dd|chmod|chown|takeown|icacls|net\s+user|"
    r"bcdedit|cipher|kill|taskkill|stop-process|move|mv|Set-ExecutionPolicy)\b",
    re.IGNORECASE,
)


def _confirm(action: str, always: bool = False) -> bool:
    if not always and AUTO_APPROVE_SAFE_COMMANDS:
        return True
    answer = input(f"\n⚠️  جارفس يريد تنفيذ: {action}\n   هل توافق؟ (y/n): ").strip().lower()
    return answer in ("y", "yes", "نعم", "ن")


def run_command(command: str, timeout: int = 60) -> str:
    dangerous = bool(DANGEROUS.search(command))
    if not _confirm(f"الأمر: {command}", always=dangerous):
        return "رفض المستخدم تنفيذ هذا الأمر."
    shell_cmd = ["powershell", "-NoProfile", "-Command", command] if IS_WINDOWS else ["bash", "-lc", command]
    try:
        proc = subprocess.run(shell_cmd, capture_output=True, text=True, timeout=timeout,
                              encoding="utf-8", errors="replace")
    except subprocess.TimeoutExpired:
        return f"انتهت المهلة ({timeout} ثانية)."
    out = (proc.stdout or "") + (("\n[stderr]\n" + proc.stderr) if proc.stderr else "")
    return f"exit={proc.returncode}\n{out[-8000:]}"


def open_app(name: str) -> str:
    try:
        if IS_WINDOWS:
            os.startfile(name) if Path(name).exists() else subprocess.Popen(["cmd", "/c", "start", "", name])
        elif platform.system() == "Darwin":
            subprocess.Popen(["open", "-a", name])
        else:
            subprocess.Popen([name] if shutil.which(name) else ["xdg-open", name])
        return f"تم فتح: {name}"
    except Exception as e:  # noqa: BLE001
        return f"تعذر فتح {name}: {e}"


def open_url(url: str) -> str:
    webbrowser.open(url)
    return f"تم فتح الرابط: {url}"


def list_dir(path: str = ".") -> str:
    p = Path(path).expanduser()
    if not p.exists():
        return f"المسار غير موجود: {p}"
    entries = sorted(p.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower()))[:300]
    return "\n".join(("📁 " if e.is_dir() else "📄 ") + e.name for e in entries) or "(فارغ)"


def read_file(path: str, max_chars: int = 20000) -> str:
    p = Path(path).expanduser()
    try:
        return p.read_text(encoding="utf-8", errors="replace")[:max_chars]
    except OSError as e:
        return f"تعذرت القراءة: {e}"


def write_file(path: str, content: str) -> str:
    p = Path(path).expanduser()
    if p.exists() and not _confirm(f"الكتابة فوق الملف الموجود {p}", always=True):
        return "رفض المستخدم الكتابة فوق الملف."
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    return f"تم حفظ الملف: {p} ({len(content)} حرف)"


def system_info() -> str:
    info = [
        f"النظام: {platform.system()} {platform.release()} ({platform.machine()})",
        f"المعالج: {platform.processor() or 'غير معروف'}",
        f"عدد الأنوية: {os.cpu_count()}",
        f"المجلد الرئيسي: {Path.home()}",
        f"المجلد الحالي: {Path.cwd()}",
    ]
    total, used, free = shutil.disk_usage(Path.home())
    info.append(f"القرص: {free // 2**30} GB متاح من {total // 2**30} GB")
    try:
        import psutil  # اختياري
        mem = psutil.virtual_memory()
        info.append(f"الذاكرة: {mem.available // 2**20} MB متاح من {mem.total // 2**20} MB")
        info.append(f"استخدام المعالج: {psutil.cpu_percent(interval=0.5)}%")
        if psutil.sensors_battery():
            info.append(f"البطارية: {psutil.sensors_battery().percent}%")
    except ImportError:
        pass
    return "\n".join(info)


TOOLS = [
    {"name": "run_command",
     "description": ("نفّذ أمراً في الطرفية على حاسوب المستخدم (PowerShell في ويندوز، bash في لينكس/ماك). "
                     "الأوامر الخطيرة تطلب موافقة المستخدم تلقائياً."),
     "input_schema": {"type": "object",
                      "properties": {"command": {"type": "string"},
                                     "timeout": {"type": "integer", "description": "بالثواني"}},
                      "required": ["command"]}},
    {"name": "open_app", "description": "افتح برنامجاً أو ملفاً بالاسم أو المسار (مثل notepad، chrome، calc).",
     "input_schema": {"type": "object", "properties": {"name": {"type": "string"}}, "required": ["name"]}},
    {"name": "open_url", "description": "افتح رابطاً في المتصفح الافتراضي.",
     "input_schema": {"type": "object", "properties": {"url": {"type": "string"}}, "required": ["url"]}},
    {"name": "list_dir", "description": "اعرض محتويات مجلد.",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": []}},
    {"name": "read_file", "description": "اقرأ محتوى ملف نصي.",
     "input_schema": {"type": "object", "properties": {"path": {"type": "string"}}, "required": ["path"]}},
    {"name": "write_file", "description": "أنشئ ملفاً أو اكتب فيه (الكتابة فوق ملف موجود تحتاج موافقة).",
     "input_schema": {"type": "object",
                      "properties": {"path": {"type": "string"}, "content": {"type": "string"}},
                      "required": ["path", "content"]}},
    {"name": "system_info", "description": "معلومات عن الحاسوب: النظام، القرص، الذاكرة، المعالج، البطارية.",
     "input_schema": {"type": "object", "properties": {}, "required": []}},
]

HANDLERS = {
    "run_command": run_command, "open_app": open_app, "open_url": open_url,
    "list_dir": list_dir, "read_file": read_file, "write_file": write_file,
    "system_info": system_info,
}
