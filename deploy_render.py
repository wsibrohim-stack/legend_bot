# -*- coding: utf-8 -*-
"""Test botini Render'ga API orqali joylashtirish.

Kerak bo'ladi:
  1) Render API key — https://dashboard.render.com/u/user/settings#api-keys
  2) GitHub reposi (bot kodi yuklangan) URL manzili.
     Repo public bo'lishi yoki Render akkauntiga GitHub orqali ulangan bo'lishi kerak.

Ishlatish:
  python deploy_render.py --key rnd_XXXXXXXX --repo https://github.com/USER/REPO

Yoki muhit o'zgaruvchilari orqali:
  set RENDER_API_KEY=rnd_XXXXXXXX
  set GIT_REPO_URL=https://github.com/USER/REPO
  python deploy_render.py

Qo'shimcha parametrlar:
  --branch main          # repo tarmog'i
  --name legend-917-bot  # Render'dagi xizmat nomi
  --region frankfurt     # oregon, ohio, virginia, frankfurt, singapore
  --plan free            # free yoki pullik plan
  --password <parol>     # bot kirish paroli (bo'sh bo'lsa .env / config dan olinadi)
  --token ...            # bot tokeni (bo'sh bo'lsa .env / config dan olinadi)
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

API = "https://api.render.com/v1"
BASE_DIR = Path(__file__).resolve().parent


def api(method: str, path: str, key: str, body: dict | None = None):
    url = API + path
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {key}")
    req.add_header("Content-Type", "application/json")
    req.add_header("Accept", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            err = json.loads(raw)
            msg = err.get("message") or err.get("error") or raw
        except Exception:
            msg = raw
        raise SystemExit(f"Render API xatosi ({e.code}): {msg}") from e
    except urllib.error.URLError as e:
        raise SystemExit(f"Render API bilan bog'lanib bo'lmadi: {e.reason}") from e


def get_owner_id(key: str) -> str:
    owners = api("GET", "/owners?limit=20", key)
    if not owners:
        raise SystemExit("Render akkauntida workspace (owner) topilmadi.")
    first = owners[0]
    owner = first.get("owner", first) if isinstance(first, dict) else {}
    owner_id = owner.get("id")
    if not owner_id:
        raise SystemExit(f"ownerId aniqlanmadi. Javob: {owners!r}")
    return owner_id


def main() -> None:
    ap = argparse.ArgumentParser(description="Test botini Render'ga joylash")
    ap.add_argument("--key", default=os.getenv("RENDER_API_KEY", ""), help="Render API key")
    ap.add_argument("--repo", default=os.getenv("GIT_REPO_URL", ""), help="GitHub repo URL")
    ap.add_argument("--branch", default="main")
    ap.add_argument("--name", default="legend-917-bot")
    ap.add_argument("--region", default="frankfurt")
    ap.add_argument("--plan", default="free")
    ap.add_argument("--password", default=os.getenv("PASSWORD", ""), help="Bot kirish paroli")
    ap.add_argument("--token", default=os.getenv("BOT_TOKEN", ""))
    args = ap.parse_args()

    key = args.key.strip()
    repo = args.repo.strip().rstrip("/").removesuffix(".git")
    if not key:
        raise SystemExit(
            "Render API key kerak: --key rnd_XXXX yoki RENDER_API_KEY muhit o'zgaruvchisi.\n"
            "Kalitni shu yerdan oling: https://dashboard.render.com/u/user/settings#api-keys"
        )
    if not repo:
        raise SystemExit(
            "Repo URL kerak: --repo https://github.com/USER/REPO\n"
            "Avval bot kodini GitHub reposiga yuklang (private bo'lsa ham bo'ladi)."
        )

    token = args.token.strip()
    password = args.password.strip()
    if not token or not password:
        try:
            sys.path.insert(0, str(BASE_DIR))
            import config  # type: ignore

            token = token or config.BOT_TOKEN
            password = password or config.PASSWORD
        except Exception:
            pass
    if not token:
        raise SystemExit("BOT_TOKEN topilmadi: --token bering yoki .env faylida BOT_TOKEN bo'lsin.")
    if not password:
        raise SystemExit("PASSWORD topilmadi: --password bering yoki .env faylida PASSWORD bo'lsin.")

    print("1) Workspace (owner) aniqlanmoqda...")
    owner_id = get_owner_id(key)
    print(f"   ownerId = {owner_id}")

    body = {
        "type": "web_service",
        "name": args.name,
        "ownerId": owner_id,
        "repo": repo,
        "branch": args.branch,
        "autoDeploy": "yes",
        "envVars": [
            {"key": "BOT_TOKEN", "value": token},
            {"key": "PASSWORD", "value": password},
            {"key": "SHUFFLE_QUESTIONS", "value": "0"},
        ],
        "serviceDetails": {
            "runtime": "python",
            "plan": args.plan,
            "region": args.region,
            "healthCheckPath": "/",
            "envSpecificDetails": {
                "buildCommand": "pip install -r requirements.txt",
                "startCommand": "python main.py",
            },
        },
    }

    print("2) Render'da Web Service yaratilmoqda...")
    result = api("POST", "/services", key, body)
    service = (result or {}).get("service") or {}
    details = service.get("serviceDetails") or {}
    print("\nTAYYOR!")
    print("  Service ID   :", service.get("id"))
    print("  Dashboard    :", service.get("dashboardUrl"))
    print("  Sayt manzili :", details.get("url"))
    print("  Deploy ID    :", (result or {}).get("deployId"))
    print(
        "\nEslatma: Free plan 15 daqiqa harakatsizlikdan keyin uxlaydi. "
        "Sayt manzilini UptimeRobot yoki cron-job.org orqali har 5-10 daqiqada "
        "tekshirib tursangiz, bot doim uyg'oq turadi."
    )


if __name__ == "__main__":
    main()
