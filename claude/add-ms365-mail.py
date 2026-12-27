#!/usr/bin/env python3
"""Traegt den lokalen MCP-Server "ms365-mail" in die Konfiguration der Claude-Desktop-App ein.

Vorher die Claude-Desktop-App mit Cmd+Q beenden. Das Skript legt eine Sicherung an,
aendert nur den Eintrag mcpServers.ms365-mail und laesst alles andere unveraendert.
Es kann mehrfach ausgefuehrt werden (z. B. nach Aenderungen am Eintrag).

Client-ID und Tenant-ID stehen nicht im Repo (oeffentlich), sondern in ~/.config/ms365-mcp/env:
    MS365_MCP_CLIENT_ID=...
    MS365_MCP_TENANT_ID=...
Anlegen und Anmeldung einmal je Mac, siehe OneDrive Claude/Anleitung - Outlook ueber MCP.
"""
import json
import os
import shutil
import subprocess
import sys
import time

CFG = os.path.expanduser("~/Library/Application Support/Claude/claude_desktop_config.json")
HOME = os.path.expanduser("~")

ENV_FILE = os.path.join(HOME, ".config", "ms365-mcp", "env")
REQUIRED = ("MS365_MCP_CLIENT_ID", "MS365_MCP_TENANT_ID")
VERSION = "0.208.1"
SCOPES = "User.Read Mail.Read Mail.ReadWrite MailboxSettings.Read"
TOOLS = (
    "^(list-mail-messages|list-mail-folders|list-mail-child-folders|list-mail-folder-messages"
    "|list-mail-folder-messages-delta|get-mail-message|get-mail-message-mime|read-mail-text"
    "|get-mail-tips|list-mail-attachments|get-mail-attachment-content|create-draft-email"
    "|create-reply-draft|create-reply-all-draft|create-forward-draft|update-mail-message"
    "|add-mail-attachment|create-mail-attachment-upload-session|upload-attachment-from-file"
    "|delete-mail-attachment|move-mail-message|copy-mail-message|create-mail-folder"
    "|create-mail-child-folder|update-mail-folder|list-outlook-categories|list-mail-rules"
    "|get-mailbox-settings|login|verify-login|list-accounts|select-account)$"
)
UPLOAD_DIRS = [
    f"{HOME}/Library/CloudStorage/OneDrive-AdebarGmbH/Adebar GmbH",
    f"{HOME}/My Drive",
]


def read_env(path: str) -> dict:
    """Liest KEY=VALUE-Zeilen (optional mit "export", Werte optional in Anfuehrungszeichen)."""
    values = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            if line.startswith("export "):
                line = line[len("export "):]
            key, value = line.split("=", 1)
            values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def build_entry(ids: dict) -> dict:
    return {
        "command": "/opt/homebrew/bin/npx",
        "args": [
            "-y", f"@softeria/ms-365-mcp-server@{VERSION}", "--org-mode",
            "--allowed-scopes", SCOPES,
            "--enabled-tools", TOOLS,
        ],
        "env": {
            "PATH": "/opt/homebrew/bin:/usr/bin:/bin",
            "MS365_MCP_CLIENT_ID": ids["MS365_MCP_CLIENT_ID"],
            "MS365_MCP_TENANT_ID": ids["MS365_MCP_TENANT_ID"],
            "MS365_MCP_TOKEN_CACHE_PATH": f"{HOME}/.config/ms365-mcp/token-cache.json",
            "MS365_MCP_SELECTED_ACCOUNT_PATH": f"{HOME}/.config/ms365-mcp/selected-account.json",
            "MS365_MCP_BODY_FORMAT": "html",
            "MS365_MCP_UPLOAD_DIRS": ":".join(UPLOAD_DIRS),
        },
    }


def app_running() -> bool:
    r = subprocess.run(["pgrep", "-x", "Claude"], capture_output=True)
    return r.returncode == 0


def main() -> int:
    if app_running():
        print("Die Claude-Desktop-App laeuft noch. Bitte mit Cmd+Q beenden und das Skript erneut starten.")
        return 1
    if not os.path.exists("/opt/homebrew/bin/npx"):
        print("/opt/homebrew/bin/npx fehlt. Bitte zuerst: brew install node")
        return 1

    if not os.path.exists(ENV_FILE):
        print(f"{ENV_FILE} fehlt. Bitte laut Anleitung anlegen.")
        return 1
    ids = read_env(ENV_FILE)
    missing = [k for k in REQUIRED if not ids.get(k)]
    if missing:
        print(f"In {ENV_FILE} fehlt: {', '.join(missing)}")
        return 1

    cfg = {}
    if os.path.exists(CFG):
        with open(CFG, encoding="utf-8") as f:
            cfg = json.load(f)
        backup = f"{CFG}.bak-{time.strftime('%Y%m%d-%H%M%S')}"
        shutil.copy2(CFG, backup)
        print(f"Sicherung: {backup}")

    servers = cfg.setdefault("mcpServers", {})
    action = "aktualisiert" if "ms365-mail" in servers else "eingetragen"
    servers["ms365-mail"] = build_entry(ids)

    os.makedirs(os.path.dirname(CFG), exist_ok=True)
    tmp = CFG + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, CFG)
    print(f"ms365-mail {action}. Jetzt die Claude-Desktop-App wieder oeffnen.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
