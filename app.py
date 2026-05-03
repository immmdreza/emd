import os
import re
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# -------------------------
# Config
# -------------------------
BALE_TOKEN = os.environ["BALE_TOKEN"]
GITHUB_TOKEN = os.environ["GITHUB_TOKEN"]

GITHUB_OWNER = os.environ["GITHUB_OWNER"]
GITHUB_REPO = os.environ["GITHUB_REPO"]
WORKFLOW_FILE = os.environ.get("WORKFLOW_FILE", "download.yml")

BALE_API = f"https://tapi.bale.ai/bot{BALE_TOKEN}"


# -------------------------
# Helpers
# -------------------------
def send_message(chat_id, text):
    requests.post(f"{BALE_API}/sendMessage", data={"chat_id": chat_id, "text": text})


def extract_url(text):
    match = re.search(r"https?://\S+", text)
    return match.group(0) if match else None


def trigger_github_action(file_url, chat_id):
    url = (
        f"https://api.github.com/repos/"
        f"{GITHUB_OWNER}/{GITHUB_REPO}/actions/workflows/"
        f"{WORKFLOW_FILE}/dispatches"
    )

    headers = {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github+json",
    }

    payload = {"ref": "main", "inputs": {"file_url": file_url, "chat_id": str(chat_id)}}

    return requests.post(url, headers=headers, json=payload)


# -------------------------
# Routes
# -------------------------
@app.route("/", methods=["GET"])
def health():
    return "Bot is alive"


@app.route("/webhook", methods=["POST"])
def webhook():
    data = request.json

    try:
        message = data.get("message", {})
        text = message.get("text", "")
        chat_id = message["chat"]["id"]

        if not text.startswith("/download"):
            return jsonify({"ok": True})

        file_url = extract_url(text)

        if not file_url:
            send_message(chat_id, "Usage:\n/download https://example.com/file.zip")
            return jsonify({"ok": True})

        send_message(chat_id, "Request received. Starting download worker...")

        result = trigger_github_action(file_url, chat_id)

        if result.status_code in [200, 201, 204]:
            send_message(chat_id, "Worker started successfully.")
        else:
            send_message(chat_id, f"Failed.\nGitHub status: {result.status_code}")

    except Exception as e:
        print(e)

    return jsonify({"ok": True})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
