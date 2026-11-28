"""
جارفس — مساعد شخصي متعدد الأدمغة لحاسوبك.

التشغيل:
    python main.py          # وضع الكتابة
    python main.py --voice  # وضع الصوت (يحتاج حزم الصوت الاختيارية)
"""
import os
import sys

if sys.platform == "win32":  # دعم العربية في طرفية ويندوز
    os.system("chcp 65001 > nul")
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stdin.reconfigure(encoding="utf-8")

from orchestrator import Jarvis  # noqa: E402

COLORS = {"route": "\033[90m", "brain": "\033[96m", "tool": "\033[93m"}
RESET = "\033[0m"
EXIT_WORDS = {"exit", "quit", "خروج", "اخرج", "وداعا", "وداعاً"}


def show_event(kind: str, msg: str):
    icons = {"route": "🧭", "brain": "🧠", "tool": "🔧"}
    print(f"{COLORS.get(kind, '')}  {icons.get(kind, '•')} {msg}{RESET}")


class Voice:
    """إدخال وإخراج صوتي اختياري."""

    def __init__(self):
        import pyttsx3
        import speech_recognition as sr
        self.sr = sr
        self.recognizer = sr.Recognizer()
        self.tts = pyttsx3.init()

    def listen(self) -> str:
        with self.sr.Microphone() as source:
            print("🎙️  أستمع...")
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = self.recognizer.listen(source, phrase_time_limit=15)
        try:
            return self.recognizer.recognize_google(audio, language="ar-SA")
        except (self.sr.UnknownValueError, self.sr.RequestError):
            return ""

    def say(self, text: str):
        self.tts.say(text[:600])
        self.tts.runAndWait()


def main():
    voice = None
    if "--voice" in sys.argv:
        try:
            voice = Voice()
        except Exception as e:  # noqa: BLE001
            print(f"تعذر تشغيل الصوت ({e}). سأعمل بالكتابة.")

    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("⚠️  لم يتم ضبط ANTHROPIC_API_KEY. راجع README.md.")

    jarvis = Jarvis(on_event=show_event)
    print("🤖 جارفس جاهز. اكتب طلبك (أو «خروج» للإنهاء).\n")

    while True:
        try:
            request = voice.listen() if voice else input("أنت ▸ ").strip()
        except (KeyboardInterrupt, EOFError):
            print("\nإلى اللقاء.")
            break
        if not request:
            continue
        if voice:
            print(f"أنت ▸ {request}")
        if request.lower() in EXIT_WORDS:
            print("جارفس ▸ في الخدمة دائماً. إلى اللقاء.")
            break
        try:
            answer = jarvis.ask(request)
        except Exception as e:  # noqa: BLE001
            answer = f"حدث خطأ: {e}"
        print(f"\nجارفس ▸ {answer}\n")
        if voice:
            voice.say(answer)


if __name__ == "__main__":
    main()
