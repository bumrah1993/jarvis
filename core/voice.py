"""
core/voice.py — Voice I/O for J.A.R.V.I.S
Speech Recognition (microphone → text) and TTS (text → speech).
"""

import threading
import platform


# ── Speech Recognition ───────────────────────────────────────────────────────

class SpeechRecognizer:
    def __init__(self):
        self.available = False
        self._sr = None
        self._mic = None
        self._init()

    def _init(self):
        try:
            import speech_recognition as sr
            self._sr = sr
            self._recognizer = sr.Recognizer()
            self._recognizer.energy_threshold = 300
            self._recognizer.dynamic_energy_threshold = True
            self._recognizer.pause_threshold = 0.8
            self.available = True
        except ImportError:
            self.available = False

    def listen(self) -> str | None:
        """Listen from microphone, return transcribed text or None."""
        if not self.available:
            return None
        sr = self._sr
        try:
            with sr.Microphone() as source:
                self._recognizer.adjust_for_ambient_noise(source, duration=0.5)
                audio = self._recognizer.listen(source, timeout=8, phrase_time_limit=15)
            text = self._recognizer.recognize_google(audio)
            return text
        except sr.WaitTimeoutError:
            return None
        except sr.UnknownValueError:
            return None
        except sr.RequestError:
            return None
        except Exception:
            return None


# ── Text-to-Speech ───────────────────────────────────────────────────────────

class TTSEngine:
    def __init__(self):
        self.available = False
        self.enabled = True
        self._engine = None
        self._lock = threading.Lock()
        self._init()

    def _init(self):
        # Try pyttsx3 first (offline, cross-platform)
        try:
            import pyttsx3
            engine = pyttsx3.init()
            # Configure voice — prefer a deeper/male voice
            voices = engine.getProperty('voices')
            for v in voices:
                if any(k in v.name.lower() for k in ['daniel', 'david', 'alex', 'male', 'en_gb']):
                    engine.setProperty('voice', v.id)
                    break
            engine.setProperty('rate', 165)    # slightly slower for gravitas
            engine.setProperty('volume', 0.95)
            self._engine = engine
            self._backend = 'pyttsx3'
            self.available = True
            return
        except Exception:
            pass

        # Try gTTS + playsound (online)
        try:
            from gtts import gTTS
            self._backend = 'gtts'
            self.available = True
            return
        except ImportError:
            pass

        # macOS say command
        if platform.system() == 'Darwin':
            self._backend = 'say'
            self.available = True
            return

        # espeak (Linux)
        try:
            import subprocess
            result = subprocess.run(['espeak', '--version'], capture_output=True)
            if result.returncode == 0:
                self._backend = 'espeak'
                self.available = True
                return
        except Exception:
            pass

        self.available = False

    def speak(self, text: str):
        """Speak text asynchronously."""
        if not self.available or not self.enabled:
            return
        # Strip to reasonable length
        clean = text[:500]
        t = threading.Thread(target=self._speak_sync, args=(clean,), daemon=True)
        t.start()

    def _speak_sync(self, text: str):
        with self._lock:
            try:
                if self._backend == 'pyttsx3' and self._engine:
                    self._engine.say(text)
                    self._engine.runAndWait()

                elif self._backend == 'gtts':
                    import tempfile, os
                    from gtts import gTTS
                    tts = gTTS(text=text, lang='en', tld='co.uk', slow=False)
                    with tempfile.NamedTemporaryFile(suffix='.mp3', delete=False) as f:
                        tts.save(f.name)
                        fname = f.name
                    # Play with available player
                    if platform.system() == 'Darwin':
                        os.system(f'afplay "{fname}"')
                    elif platform.system() == 'Windows':
                        os.system(f'start /wait "" "{fname}"')
                    else:
                        os.system(f'mpg123 -q "{fname}" 2>/dev/null || ffplay -nodisp -autoexit "{fname}" 2>/dev/null')
                    os.unlink(fname)

                elif self._backend == 'say':
                    import subprocess
                    subprocess.run(['say', '-r', '170', '-v', 'Daniel', text], check=False)

                elif self._backend == 'espeak':
                    import subprocess
                    subprocess.run(['espeak', '-s', '150', '-v', 'en-gb', text], check=False)

            except Exception:
                pass

    def toggle(self) -> bool:
        self.enabled = not self.enabled
        return self.enabled

    def stop(self):
        """Stop any currently playing speech."""
        try:
            if self._backend == 'pyttsx3' and self._engine:
                self._engine.stop()
        except Exception:
            pass
