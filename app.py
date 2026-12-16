import os
import secrets
import requests
from flask import Flask, request, render_template
from itsdangerous import URLSafeTimedSerializer, BadSignature
from agent import GOAL, run_newsletter_agent, deliver

app = Flask(__name__)
app.config["MAX_CONTENT_LENGTH"] = 100_000
signer = URLSafeTimedSerializer(os.getenv("APP_SECRET") or secrets.token_hex(32))


@app.get("/")
def home():
    return render_template("index.html", goal=GOAL, ai=bool(os.getenv("GEMINI_API_KEY")))


@app.post("/run")
def run():
    data = request.get_json()
    try:
        state = run_newsletter_agent(data.get("goal"), data.get("human") is True)
    except requests.RequestException:
        return {"error":"The model request failed. Check API access, quota and connectivity."}, 502
    except ValueError as exc:
        return {"error":str(exc)[:160]}, 422
    except (IndexError, TypeError, KeyError, AttributeError):
        return {"error":"The model returned an incomplete issue. Please retry."}, 502
    result = {k:state[k] for k in ("html","log","status","subject")}
    result["stories"] = [
        {key: row.get(key) for key in ("title","url","publisher","date","summary","headline_only")}
        for row in state["stories"]
    ]
    if state["human"]:
        result["ticket"] = signer.dumps(result)
    return result


@app.post("/approve")
def approve():
    try:
        draft = signer.loads(request.get_json().get("ticket",""), max_age=1800)
    except (BadSignature, TypeError):
        return {"error":"Invalid or expired draft. Generate a fresh issue."}, 400
    saved = deliver(draft)
    return dict(draft, status=saved["status"], log=saved["log"])


if __name__ == "__main__":
    app.run(port=5050)
