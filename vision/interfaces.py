"""Run Vision's brain interfaces: python -m vision.interfaces <name>

  telegram   Bot API long polling (TELEGRAM_BOT_TOKEN +
             VISION_TELEGRAM_CHAT_IDS, comma-separated allowlist)
  dashboard  dashboard API (VISION_DASHBOARD_TOKEN optional,
             VISION_DASHBOARD_PORT default 8100)
  digest     print today's digest and exit
  backup     back up brain state to VISION_BACKUP_DIR (default ./backups)
  audit      scan this repo for leaked secrets and exit

Every interface wraps the same headless Core: gates fail closed,
kill switch and memory are shared. Secrets come from env/vault only.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

from .config import Settings
from .core import VisionCore
from .dashboard import serve_dashboard
from .hardening import backup_brain, daily_digest, self_audit
from .telegram_bot import TelegramBot, parse_chat_ids


def main(argv: list[str] | None = None) -> int:
    args = argv if argv is not None else sys.argv[1:]
    if not args:
        print(__doc__)
        return 2
    settings = Settings.from_env()
    core = VisionCore(settings)  # headless: no approver, gates deny
    command = args[0]
    if command == "telegram":
        bot = TelegramBot(
            core,
            token=os.environ.get("TELEGRAM_BOT_TOKEN", ""),
            allowed_chat_ids=parse_chat_ids(
                os.environ.get("VISION_TELEGRAM_CHAT_IDS", "")))
        bot.run()
    elif command == "dashboard":
        serve_dashboard(
            core, port=int(os.environ.get("VISION_DASHBOARD_PORT", "8100")),
            token=os.environ.get("VISION_DASHBOARD_TOKEN", ""))
    elif command == "digest":
        print(daily_digest(core.log.read_all()))
    elif command == "backup":
        dest = Path(os.environ.get("VISION_BACKUP_DIR", "backups"))
        print(backup_brain(settings.data_dir, dest))
    elif command == "audit":
        findings = self_audit(Path.cwd())
        for finding in findings:
            print(f"[{finding['severity']}] {finding['file']}: "
                  f"{finding['finding']} — {finding['fix']}")
        print(f"{len(findings)} finding(s)")
        return 1 if findings else 0
    else:
        print(__doc__)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
