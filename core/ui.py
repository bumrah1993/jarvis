"""
core/ui.py — Terminal UI for J.A.R.V.I.S
Rich-based HUD-style interface with Iron Man aesthetics.
"""

import os
import time
import threading
from datetime import datetime

try:
    from rich.console import Console
    from rich.panel import Panel
    from rich.text import Text
    from rich.columns import Columns
    from rich.table import Table
    from rich.progress import Progress, SpinnerColumn, TextColumn
    from rich.live import Live
    from rich.align import Align
    from rich.rule import Rule
    from rich import box
    HAS_RICH = True
except ImportError:
    HAS_RICH = False


class JarvisUI:
    def __init__(self):
        if HAS_RICH:
            self.console = Console(highlight=False)
        else:
            self.console = None
        self._spinner_thread = None
        self._spinner_running = False

    # ── Printing ─────────────────────────────────────────────

    def _print(self, *args, **kwargs):
        if HAS_RICH:
            self.console.print(*args, **kwargs)
        else:
            # Fallback: strip markup
            text = " ".join(str(a) for a in args)
            import re
            text = re.sub(r'\[.*?\]', '', text)
            print(text)

    def print_banner(self):
        os.system('cls' if os.name == 'nt' else 'clear')
        banner = """
  ╔══════════════════════════════════════════════════════════════════╗
  ║                                                                  ║
  ║        ██╗ █████╗ ██████╗ ██╗   ██╗██╗███████╗                 ║
  ║        ██║██╔══██╗██╔══██╗██║   ██║██║██╔════╝                 ║
  ║        ██║███████║██████╔╝██║   ██║██║███████╗                 ║
  ║   ██   ██║██╔══██║██╔══██╗╚██╗ ██╔╝██║╚════██║                 ║
  ║   ╚█████╔╝██║  ██║██║  ██║ ╚████╔╝ ██║███████║                 ║
  ║    ╚════╝ ╚═╝  ╚═╝╚═╝  ╚═╝  ╚═══╝  ╚═╝╚══════╝                ║
  ║                                                                  ║
  ║         Just A Rather Very Intelligent System  v2.0             ║
  ║               Powered by Claude AI + Voice                      ║
  ╚══════════════════════════════════════════════════════════════════╝"""

        if HAS_RICH:
            self.console.print(banner, style="bold cyan")
            self.console.print(
                Align.center(f"[dim cyan]System Boot: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}[/]")
            )
            self.console.print()
        else:
            print(banner)
            print(f"  System Boot: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    def print_auth_menu(self):
        if HAS_RICH:
            table = Table(box=box.SIMPLE, border_style="cyan", show_header=False, padding=(0,2))
            table.add_column(justify="center")
            table.add_row("[bold cyan][1][/]  LOGIN          — Access your JARVIS session")
            table.add_row("[bold cyan][2][/]  REGISTER       — Create a new account")
            table.add_row("[bold cyan][3][/]  EXIT           — Shutdown system")
            self.console.print(Panel(table, title="[bold cyan]── AUTHENTICATION ──[/]", border_style="cyan"))
        else:
            print("\n  [1] LOGIN\n  [2] REGISTER\n  [3] EXIT")

    def print_main_menu(self, user):
        if HAS_RICH:
            now = datetime.now().strftime("%H:%M:%S")
            self.console.print(Rule(f"[cyan]J.A.R.V.I.S ONLINE  ·  {user['name'].upper()}  ·  {now}[/]", style="cyan"))
            self.console.print()

            cols = [
                "[cyan][T][/] Type a message",
                "[cyan][V][/] Voice input",
                "[cyan][H][/] Help / commands",
                "[cyan][Q][/] Quit",
            ]
            if HAS_RICH:
                self.console.print(Columns(
                    [Text(c, style="dim") for c in cols],
                    equal=True, expand=True
                ))
            self.console.print()
        else:
            print(f"\n  JARVIS ONLINE — {user['name']} — {datetime.now().strftime('%H:%M:%S')}")
            print("  [T] Type  [V] Voice  [H] Help  [Q] Quit\n")

    def print_help(self):
        if HAS_RICH:
            table = Table(title="J.A.R.V.I.S Command Reference", box=box.SIMPLE_HEAVY,
                          border_style="cyan", show_header=True, header_style="bold cyan")
            table.add_column("Command", style="cyan", width=20)
            table.add_column("Description", style="white")
            table.add_column("Example", style="dim")

            cmds = [
                ("voice / v",       "Activate voice input",              "v"),
                ("clear / cls",     "Clear conversation history",        "clear"),
                ("history",         "Show conversation history",         "history"),
                ("save",            "Save conversation to file",         "save"),
                ("status",          "Show system status",                "status"),
                ("reminder <msg>",  "Set a reminder (shown at prompt)",  "reminder Meeting at 3pm"),
                ("reminders",       "List all reminders",                "reminders"),
                ("tts on/off",      "Toggle text-to-speech output",      "tts off"),
                ("help / h",        "Show this help screen",             "help"),
                ("quit / q",        "Exit J.A.R.V.I.S",                 "quit"),
            ]
            for c, d, e in cmds:
                table.add_row(c, d, e)
            self.console.print(table)
            self.console.print()
        else:
            print("\n  Commands: voice, clear, history, save, status, reminder, tts, help, quit\n")

    def print_goodbye(self):
        if HAS_RICH:
            self.console.print("\n[bold cyan]  Shutting down J.A.R.V.I.S... Goodbye.[/]\n")
        else:
            print("\n  Shutting down J.A.R.V.I.S... Goodbye.\n")

    def jarvis_says(self, text: str):
        """Print JARVIS response with styling."""
        if HAS_RICH:
            self.console.print()
            self.console.print(
                Panel(
                    text,
                    title="[bold cyan]◈ J.A.R.V.I.S[/]",
                    border_style="cyan",
                    padding=(1, 2),
                )
            )
            self.console.print()
        else:
            print(f"\n  [JARVIS] {text}\n")

    def user_says(self, text: str):
        """Echo user input with styling."""
        if HAS_RICH:
            ts = datetime.now().strftime("%H:%M:%S")
            self.console.print(f"[bold yellow]  ▶ YOU [{ts}]:[/] [white]{text}[/]")
        else:
            print(f"  YOU: {text}")

    def error(self, msg: str):
        if HAS_RICH:
            self.console.print(f"\n  [bold red]✗ ERROR:[/] [red]{msg}[/]\n")
        else:
            print(f"\n  ERROR: {msg}\n")

    def success(self, msg: str):
        if HAS_RICH:
            self.console.print(f"\n  [bold green]✓[/] [green]{msg}[/]\n")
        else:
            print(f"\n  OK: {msg}\n")

    def info(self, msg: str):
        if HAS_RICH:
            self.console.print(f"  [dim cyan]ℹ {msg}[/]")
        else:
            print(f"  INFO: {msg}")

    def warn(self, msg: str):
        if HAS_RICH:
            self.console.print(f"\n  [bold yellow]⚠[/] [yellow]{msg}[/]\n")
        else:
            print(f"\n  WARNING: {msg}\n")

    def thinking_start(self):
        """Show animated thinking indicator."""
        if HAS_RICH:
            self._spinner_running = True
            self._spinner_thread = threading.Thread(target=self._spin, daemon=True)
            self._spinner_thread.start()
        else:
            print("  [JARVIS thinking...]", end="", flush=True)

    def thinking_stop(self):
        """Stop animated thinking indicator."""
        if HAS_RICH:
            self._spinner_running = False
            if self._spinner_thread:
                self._spinner_thread.join(timeout=1)
            # Clear the line
            print("\r" + " " * 60 + "\r", end="", flush=True)
        else:
            print("\r" + " " * 30 + "\r", end="", flush=True)

    def _spin(self):
        frames = ["◐", "◓", "◑", "◒"]
        i = 0
        while self._spinner_running:
            print(f"\r  [cyan]{frames[i % 4]}[/] Processing request...", end="", flush=True)
            if HAS_RICH:
                # Use plain print for spinner since Rich doesn't do \r well
                import sys
                sys.stdout.write(f"\r  {frames[i % 4]}  Processing request...   ")
                sys.stdout.flush()
            time.sleep(0.15)
            i += 1

    def print_status(self, user, session_info: dict):
        if HAS_RICH:
            table = Table(box=box.SIMPLE, border_style="cyan", show_header=False, padding=(0,2))
            table.add_column("Key",   style="dim cyan", width=20)
            table.add_column("Value", style="white")

            table.add_row("User",         user['name'])
            table.add_row("Username",     user['username'])
            table.add_row("Session Start",session_info.get('start', 'N/A'))
            table.add_row("Messages",     str(session_info.get('messages', 0)))
            table.add_row("Voice Input",  "✓ Available" if session_info.get('voice_ok') else "✗ Unavailable")
            table.add_row("TTS Output",   "ON" if session_info.get('tts_on') else "OFF")
            table.add_row("Reminders",    str(session_info.get('reminders', 0)))
            table.add_row("Model",        "claude-sonnet-4-20250514")
            table.add_row("API Key",      "sk-ant-..." + session_info.get('api_tail', '???'))

            self.console.print(Panel(table, title="[bold cyan]── SYSTEM STATUS ──[/]", border_style="cyan"))
        else:
            print("\n  STATUS:")
            for k, v in session_info.items():
                print(f"    {k}: {v}")
            print()

    def print_history(self, history: list):
        if not history:
            self.warn("No conversation history yet.")
            return
        if HAS_RICH:
            self.console.print(Rule("[cyan]Conversation History[/]", style="cyan"))
            for i, msg in enumerate(history):
                role = msg['role'].upper()
                style = "yellow" if role == "USER" else "cyan"
                content = msg['content']
                if len(content) > 200:
                    content = content[:200] + "..."
                self.console.print(f"  [{style}][{i+1}] {role}:[/{style}] {content}")
            self.console.print(Rule(style="cyan"))
        else:
            for msg in history:
                print(f"  [{msg['role'].upper()}] {msg['content'][:150]}")

    def prompt(self, label: str = "YOU") -> str:
        """Get input from user."""
        if HAS_RICH:
            self.console.print(f"[bold yellow]  ▶ {label} ›[/] ", end="")
        else:
            print(f"  {label} > ", end="")
        return input("").strip()

    def get_secret(self, label: str) -> str:
        """Get password input (hidden)."""
        import getpass
        if HAS_RICH:
            self.console.print(f"  [dim cyan]{label}:[/] ", end="")
        else:
            print(f"  {label}: ", end="")
        return getpass.getpass("")

    def divider(self):
        if HAS_RICH:
            self.console.print(Rule(style="dim cyan"))
        else:
            print("  " + "─" * 60)

    def listening_indicator(self):
        if HAS_RICH:
            self.console.print("\n  [bold green]🎤  LISTENING... (speak now)[/]\n")
        else:
            print("\n  LISTENING... speak now\n")

    def voice_result(self, text: str):
        if HAS_RICH:
            self.console.print(f"  [dim]Heard:[/] [italic white]{text}[/]")
        else:
            print(f"  Heard: {text}")
