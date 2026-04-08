#!/usr/bin/env python3
"""
╔══════════════════════════════════════════════════════════════╗
║          JARVIS — Python Voice Assistant               ║
║     Just A Rather Very Intelligent System                    ║
║       
╚══════════════════════════════════════════════════════════════╝
"""

import sys
import os

# Check Python version
if sys.version_info < (3, 8):
    print("❌ Python 3.8+ required.")
    sys.exit(1)

from core.auth import AuthManager
from core.ui import JarvisUI
from core.assistant import JarvisAssistant


def main():
    ui = JarvisUI()
    auth = AuthManager()

    ui.print_banner()

    # ── Authentication Loop ──────────────────────────────────
    user = None
    while not user:
        ui.print_auth_menu()
        choice = input("\n  ┤ SELECT OPTION [1/2/3] ├─ ").strip()

        if choice == "1":
            user = auth.login(ui)
        elif choice == "2":
            auth.register(ui)
        elif choice == "3":
            ui.print_goodbye()
            sys.exit(0)
        else:
            ui.error("Invalid option. Please select 1, 2, or 3.")

    # ── Start Assistant ──────────────────────────────────────
    assistant = JarvisAssistant(user, ui)
    assistant.run()


if __name__ == "__main__":
    main()
