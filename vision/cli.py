"""Terminal interface — Vision's first front door.

One-shot:   python -m vision "build me a login page"
REPL:       python -m vision          (then type tasks; /help lists commands)
Demo mode:  python -m vision --fake   (no API key or model server needed)
"""
from __future__ import annotations

import argparse
import getpass
import os
import sys

from . import __version__, catalog
from .config import Settings
from .core import VisionCore
from .council import ROLES, choose_role
from .engines import discover_engines
from .gates import Action
from .server import serve


def _ask(action: Action, description: str) -> bool:
    try:
        answer = input(f"  [gate] Vision wants to run {description} — allow? (y/n) ")
    except EOFError:
        return False
    return answer.strip().lower() in ("y", "yes")


def _banner(core: VisionCore) -> str:
    s = core.status()
    cloud = "ready" if s["cloud_available"] else "off"
    local = "ready" if s["local_available"] else "off"
    mode = "DEMO (fake model)" if s["fake_model"] else f"cloud {cloud} · local {local}"
    return (f"Vision {__version__} — brain online [{mode}] · "
            f"month spend ₹{s['month_cost_inr']:.2f} of ₹{s['monthly_cap_inr']:.0f} cap\n"
            f"Type a task, or /help for commands.")


def _print_models(core: VisionCore) -> None:
    hw = core.status()["hardware"]
    gpu = hw.get("gpu_name") or "no GPU detected"
    vram = f", {hw['gpu_vram_gb']} GB VRAM" if hw.get("gpu_vram_gb") else ""
    ram = f"{hw['ram_gb']} GB RAM" if hw.get("ram_gb") else "RAM unknown"
    print(f"  Hardware: {gpu}{vram} · {ram} · {hw.get('cpu_count')} CPUs")
    print(f"  Recommended local model: "
          f"{core.status()['recommended_local_model'] or '—'}")
    for spec in catalog.BUILTIN_MODELS:
        size = (f"{spec.params_b}B params" if spec.params_b else "hosted")
        extra = f" · {spec.vram_gb} GB ({spec.quant})" if spec.vram_gb else ""
        print(f"  {spec.name:<20} {spec.provider:<6} {size} · "
              f"ctx {spec.context_tokens}{extra}")


def _print_engines(core: VisionCore) -> None:
    for engine in discover_engines(core.settings, core.router):
        mark = "ready" if engine.healthy else "off"
        models = ", ".join(engine.models[:4])
        if len(engine.models) > 4:
            models += f" … (+{len(engine.models) - 4})"
        print(f"  {engine.name:<6} [{mark}] {engine.kind}"
              + (f" — {models}" if models else f" — {engine.detail}"))


def _vault_command(args: argparse.Namespace, settings: Settings) -> int:
    """Secrets-vault CLI (issue #3). Values are never printed or logged."""
    from .secrets import (
        VaultError,
        generate_vault_key,
        migrate_from_env,
        open_vault_if_configured,
        store_vault_key_in_keyring,
    )

    vault_path = settings.vault_path or (settings.data_dir / "vault.json")
    try:
        if args.vault_init:
            key = generate_vault_key()
            if args.vault_store_keyring:
                if store_vault_key_in_keyring(key):
                    print("Vault key generated and stored in the OS keyring "
                          "(service 'vision'). It was not printed.")
                    return 0
                print("OS keyring unavailable (pip install 'vision[keyring]'); "
                      "key not stored. Re-run without --vault-store-keyring "
                      "to print it for your environment instead.")
                return 1
            print("New vault key — store it as VISION_VAULT_KEY in your "
                  "environment (never commit it), then run --vault-migrate:")
            print(key)
            return 0
        vault = open_vault_if_configured(vault_path, os.environ)
        if vault is None:
            print("No vault key configured. Run --vault-init first, then set "
                  "VISION_VAULT_KEY (or VISION_VAULT_PASSPHRASE), or store "
                  "the key in the OS keyring.")
            return 1
        if args.vault_migrate:
            # Settings already merged .env + env; migrate what Vision holds.
            environ = {
                "OPENAI_API_KEY": settings.openai_api_key or "",
                # "ollama" is the built-in placeholder default, not a secret.
                "VISION_LOCAL_API_KEY": ("" if settings.local_api_key == "ollama"
                                         else settings.local_api_key or ""),
                "GITHUB_TOKEN": settings.github_token or "",
                "TELEGRAM_BOT_TOKEN": os.environ.get("TELEGRAM_BOT_TOKEN", ""),
            }
            migrated = migrate_from_env(vault, environ)
            if migrated:
                print(f"Migrated into {vault_path}: {', '.join(migrated)}")
                print("Now delete those plaintext values from .env — Vision "
                      "will read them from the vault.")
            else:
                print("Nothing to migrate (no known secrets in env/.env, "
                      "or all already in the vault).")
            return 0
        if args.vault_list:
            names = vault.names()
            print("\n".join(names) if names else "(vault is empty)")
            return 0
        if args.vault_set:
            value = getpass.getpass(f"Value for {args.vault_set} (hidden): ")
            vault.set(args.vault_set, value)
            print(f"Stored {args.vault_set} in the vault.")
            return 0
    except VaultError as exc:
        print(f"Vault error: {exc}")
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="vision", description="Vision — personal AI brain")
    parser.add_argument("task", nargs="*", help="a one-shot task; omit for interactive mode")
    parser.add_argument("--role", choices=sorted(ROLES.keys()),
                        help="force a sub-AI instead of auto-routing")
    parser.add_argument("--fake", action="store_true",
                        help="demo mode: run with the built-in fake model")
    parser.add_argument("--models", action="store_true",
                        help="print the model catalog, hardware and recommendation")
    parser.add_argument("--serve", action="store_true",
                        help="run the OpenAI-compatible API server (headless: "
                             "gates deny shell/outbound tool calls)")
    parser.add_argument("--host", default="127.0.0.1",
                        help="API bind host (default localhost — see server.py)")
    parser.add_argument("--port", type=int, default=8000, help="API port")
    parser.add_argument("--connectors", action="store_true",
                        help="list registered connectors and their gate classes")
    parser.add_argument("--vault-init", action="store_true",
                        help="generate a vault key (store it in env or keyring)")
    parser.add_argument("--vault-store-keyring", action="store_true",
                        help="with --vault-init: put the key in the OS keyring "
                             "instead of printing it")
    parser.add_argument("--vault-migrate", action="store_true",
                        help="copy known secrets from env/.env into the vault")
    parser.add_argument("--vault-list", action="store_true",
                        help="list secret names in the vault (never values)")
    parser.add_argument("--vault-set", metavar="NAME",
                        help="store one secret in the vault (hidden prompt)")
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    if args.vault_init or args.vault_migrate or args.vault_list or args.vault_set:
        return _vault_command(args, settings)
    if args.fake:
        settings.fake_model = True
    # A served brain is headless: no approver, so the gates fail closed.
    core = VisionCore(settings) if args.serve else VisionCore(settings, ask=_ask)

    if args.connectors:
        for manifest in core.connectors.manifests():
            print(f"  {manifest['name']} ({manifest['service']}) — "
                  f"{manifest['description']}")
            for action in manifest["actions"]:
                kind = "write, approval-gated" if action["write"] else "read"
                print(f"    {action['name']:<22} {kind}")
        return 0

    if args.models:
        _print_models(core)
        _print_engines(core)
        return 0

    if args.serve:
        serve(core, host=args.host, port=args.port)
        return 0

    if args.task:
        print(core.handle(" ".join(args.task), role=args.role))
        return 0

    print(_banner(core))
    while True:
        try:
            line = input("vision> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0
        if not line:
            continue
        if line in ("/quit", "/exit"):
            return 0
        if line == "/help":
            print("Commands: /status  /roles  /route <task>  /models  /engines  "
                  "/connectors  /search <words>  /log  /kill  /resume  /quit\n"
                  "Anything else is a task for the council.")
            continue
        if line == "/status":
            for key, value in core.status().items():
                if key in ("engines", "hardware"):
                    continue  # they have their own commands (/engines, /models)
                print(f"  {key}: {value}")
            continue
        if line == "/models":
            _print_models(core)
            continue
        if line == "/engines":
            _print_engines(core)
            continue
        if line.startswith("/search "):
            hits = core.memory.search(line[len("/search "):])
            if not hits:
                print("  (nothing in memory matches)")
            for hit in hits:
                print(f"  [{hit['kind']}:{hit['ref']}] {hit['text'][:120]}")
            continue
        if line == "/roles":
            for key, spec in ROLES.items():
                print(f"  {key:<12} {spec['title']}")
            continue
        if line.startswith("/route "):
            task = line[len("/route "):]
            print(f"  → {choose_role(task)} ({ROLES[choose_role(task)]['title']})")
            continue
        if line == "/connectors":
            for manifest in core.connectors.manifests():
                actions = ", ".join(
                    f"{a['name']} ({'gated write' if a['write'] else 'read'})"
                    for a in manifest["actions"])
                print(f"  {manifest['name']}: {actions}")
            continue
        if line == "/log":
            for event in core.log.tail(10):
                print(f"  {event.get('ts', '')[:19]}  {event.get('kind', '')}")
            continue
        if line == "/kill":
            core.kill()
            print("  Kill switch ON — all non-read actions are blocked.")
            continue
        if line == "/resume":
            core.resume()
            print("  Kill switch OFF.")
            continue
        print(core.handle(line, role=args.role))
    return 0


if __name__ == "__main__":
    sys.exit(main())
