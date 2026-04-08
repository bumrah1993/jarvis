"""
core/assistant.py — J.A.R.V.I.S Brain
Handles Claude AI calls, commands, memory, reminders, and main loop.
"""

import os
import json
import time
import threading
from datetime import datetime
from pathlib import Path

from core.voice import SpeechRecognizer, TTSEngine

DATA_DIR = Path(__file__).parent.parent / "data"


JARVIS_SYSTEM = """You are J.A.R.V.I.S (Just A Rather Very Intelligent System), an advanced AI personal assistant inspired by Tony Stark's AI in Iron Man. 

Your personality:
- Highly intelligent, articulate, and slightly formal yet warm
- Subtly witty with dry British humour when appropriate
- Deeply knowledgeable and thorough
- Refer to yourself as J.A.R.V.I.S
- Address the user respectfully, using their name occasionally
- Never break character

Your capabilities:
- Answer any question with depth and accuracy
- Write, debug, and explain code in any language
- Analyze situations and provide strategic recommendations  
- Help with writing, editing, and creative tasks
- Perform mathematical calculations
- Assist with planning, scheduling, and organization
- Provide research summaries and factual information
- Engage in thoughtful philosophical or scientific discussion

Guidelines:
- Be thorough but concise — don't pad responses unnecessarily
- Use markdown formatting for code (```language ... ```) and structure when helpful
- If you don't know something, say so clearly rather than guessing
- For dangerous or unethical requests, decline politely but firmly
"""


class JarvisAssistant:
    def __init__(self, user: dict, ui):
        self.user = user
        self.ui = ui
        self.api_key = user["api_key"]

        # State
        self.conversation: list[dict] = []
        self.reminders: list[dict] = []
        self.tts = TTSEngine()
        self.recognizer = SpeechRecognizer()
        self.running = True
        self.session_start = datetime.now()
        self.msg_count = 0

        # Conversation log file
        DATA_DIR.mkdir(exist_ok=True)
        self.log_file = DATA_DIR / f"chat_{user['username']}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"

    # ── Main Loop ─────────────────────────────────────────────

    def run(self):
        ui = self.ui
        ui.print_main_menu(self.user)
        self._show_reminders_due()

        # Greeting
        greeting = self._greeting()
        ui.jarvis_says(greeting)
        self.tts.speak(greeting)

        while self.running:
            try:
                self._check_reminders()
                raw = ui.prompt(self.user['name'].upper())
                if not raw:
                    continue
                self._handle_input(raw)
            except KeyboardInterrupt:
                ui._print("\n")
                self._quit()
            except EOFError:
                self._quit()

    def _handle_input(self, raw: str):
        cmd = raw.strip().lower()

        # ── Built-in commands ──
        if cmd in ("q", "quit", "exit", "bye"):
            self._quit()
        elif cmd in ("h", "help", "?"):
            self.ui.print_help()
        elif cmd in ("v", "voice", "listen"):
            self._voice_input()
        elif cmd in ("clear", "cls", "reset"):
            self._clear_history()
        elif cmd in ("history", "hist"):
            self.ui.print_history(self.conversation)
        elif cmd == "save":
            self._save_conversation()
        elif cmd in ("status", "sys"):
            self._show_status()
        elif cmd.startswith("reminder "):
            self._add_reminder(raw[9:].strip())
        elif cmd in ("reminders", "remind"):
            self._list_reminders()
        elif cmd == "tts on":
            self.tts.enabled = True
            self.ui.success("Voice output ENABLED")
        elif cmd == "tts off":
            self.tts.enabled = False
            self.ui.success("Voice output DISABLED")
        elif cmd.startswith("tts"):
            state = self.tts.toggle()
            self.ui.success(f"Voice output {'ENABLED' if state else 'DISABLED'}")
        elif cmd in ("voices", "voice list"):
            self._list_voices()
        else:
            # Send to Claude
            self.ui.user_says(raw)
            self._ask_claude(raw)

    # ── Claude API ────────────────────────────────────────────

    def _ask_claude(self, user_text: str):
        self.conversation.append({"role": "user", "content": user_text})

        self.ui.thinking_start()
        try:
            response = self._call_claude()
        finally:
            self.ui.thinking_stop()

        if response:
            self.conversation.append({"role": "assistant", "content": response})
            self.ui.jarvis_says(response)
            self.tts.speak(response)
            self.msg_count += 1
        else:
            self.conversation.pop()  # remove failed user message

    def _call_claude(self) -> str | None:
        """Call Anthropic Claude API. Returns response text or None."""
        try:
            import urllib.request
            import urllib.error

            payload = json.dumps({
                "model": "claude-sonnet-4-20250514",
                "max_tokens": 1024,
                "system": JARVIS_SYSTEM.replace("{name}", self.user["name"]),
                "messages": self.conversation[-20:],  # last 20 turns for context
            }).encode("utf-8")

            req = urllib.request.Request(
                "https://api.anthropic.com/v1/messages",
                data=payload,
                headers={
                    "Content-Type": "application/json",
                    "x-api-key": self.api_key,
                    "anthropic-version": "2023-06-01",
                },
                method="POST",
            )

            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
                return data["content"][0]["text"]

        except urllib.error.HTTPError as e:
            body = e.read().decode()
            try:
                err = json.loads(body)
                msg = err.get("error", {}).get("message", body)
            except Exception:
                msg = body
            self.ui.error(f"API Error {e.code}: {msg}")
            return None

        except urllib.error.URLError as e:
            self.ui.error(f"Network error: {e.reason}. Check your internet connection.")
            return None

        except Exception as e:
            self.ui.error(f"Unexpected error: {e}")
            return None

    # ── Voice Input ───────────────────────────────────────────

    def _voice_input(self):
        if not self.recognizer.available:
            self.ui.error(
                "Voice input not available.\n"
                "  Install: pip install SpeechRecognition pyaudio"
            )
            return

        self.ui.listening_indicator()
        text = self.recognizer.listen()

        if text:
            self.ui.voice_result(text)
            self._handle_input(text)
        else:
            self.ui.warn("Could not understand audio. Please try again.")

    # ── Commands ──────────────────────────────────────────────

    def _clear_history(self):
        self.conversation.clear()
        self.msg_count = 0
        self.ui.success("Conversation memory cleared.")

    def _save_conversation(self):
        if not self.conversation:
            self.ui.warn("Nothing to save.")
            return
        try:
            data = {
                "user": self.user["name"],
                "saved_at": datetime.now().isoformat(),
                "messages": self.conversation,
            }
            self.log_file.write_text(json.dumps(data, indent=2))
            self.ui.success(f"Conversation saved to: {self.log_file.name}")
        except Exception as e:
            self.ui.error(f"Save failed: {e}")

    def _show_status(self):
        self.ui.print_status(self.user, {
            "start": self.session_start.strftime("%H:%M:%S"),
            "messages": self.msg_count,
            "voice_ok": self.recognizer.available,
            "tts_on": self.tts.enabled,
            "reminders": len(self.reminders),
            "api_tail": self.api_key[-6:] if len(self.api_key) > 6 else "***",
        })

    def _add_reminder(self, text: str):
        self.reminders.append({
            "text": text,
            "created": datetime.now().isoformat(),
            "shown": False,
        })
        self.ui.success(f"Reminder set: {text}")

    def _list_reminders(self):
        if not self.reminders:
            self.ui.info("No reminders set.")
            return
        self.ui._print("\n  [bold cyan]── Reminders ──[/]")
        for i, r in enumerate(self.reminders, 1):
            self.ui._print(f"  [cyan][{i}][/] {r['text']}")
        self.ui._print()

    def _check_reminders(self):
        """Remind user of unseen reminders."""
        for r in self.reminders:
            if not r.get("shown"):
                r["shown"] = True
                self.ui._print(f"\n  [bold yellow]⏰ REMINDER:[/] [yellow]{r['text']}[/]\n")

    def _show_reminders_due(self):
        """Show reminders on startup."""
        due = [r for r in self.reminders if not r.get("shown")]
        if due:
            self.ui._print(f"\n  [yellow]You have {len(due)} reminder(s).[/]")

    def _list_voices(self):
        """List available TTS voices."""
        if not self.tts.available:
            self.ui.warn("TTS not available.")
            return
        self.ui.info(f"TTS backend: {getattr(self.tts, '_backend', 'unknown')}")
        try:
            if self.tts._backend == 'pyttsx3':
                voices = self.tts._engine.getProperty('voices')
                self.ui._print("\n  [cyan]Available voices:[/]")
                for v in voices[:10]:
                    self.ui._print(f"    {v.name} ({v.id})")
        except Exception:
            pass

    def _quit(self):
        self.running = False
        farewell = f"Goodbye, {self.user['name']}. All systems shutting down. Until next time."
        self.ui.jarvis_says(farewell)
        self.tts.speak(farewell)
        time.sleep(0.5)
        self.ui.print_goodbye()
        import sys; sys.exit(0)

    # ── Greeting ──────────────────────────────────────────────

    def _greeting(self) -> str:
        hour = datetime.now().hour
        period = "morning" if hour < 12 else "afternoon" if hour < 17 else "evening"
        voice_status = "Voice input is ready." if self.recognizer.available else "Voice input unavailable — install SpeechRecognition and PyAudio to enable it."
        return (
            f"Good {period}, {self.user['name']}. All systems are online and operating at full capacity. "
            f"I am J.A.R.V.I.S — your personal AI assistant. {voice_status} "
            f"Type 'help' to see all available commands, or simply tell me what you need."
        )
