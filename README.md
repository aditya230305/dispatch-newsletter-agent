# Dispatch

[Launch the newsletter studio](https://dispatch-newsletter-agent.vercel.app)

Dispatch turns an English goal into a weekly HTML newsletter with five to seven cited stories. Each run produces one issue. Delivery is simulated, so no subscriber list or mail service is needed.

## Try it locally

Use Python 3.13 and a [Gemini API key](https://aistudio.google.com/apikey).

```sh
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Set `GEMINI_API_KEY` in a local `.env.local` file before starting the server. Visit http://localhost:5050. Without a key, the interface identifies extractive mode, which uses keyword matching and sentence selection. Both modes need internet access for RSS. Run `python -m unittest -v` for offline tests with mocked feeds and Gemini responses.

## Python entry point

```python
from agent import GOAL, run_newsletter_agent

issue = run_newsletter_agent(GOAL)
print(issue["subject"], issue["path"])
```

## How it works

1. LangGraph routes the goal to Gemini for topic and keyword selection.
2. The research tool selects public RSS feeds by topic and reads them concurrently, filters to seven days, ranks matches and removes duplicate URLs and headlines. Fewer than five matches stops the run.
3. Gemini selects five to seven items and drafts a subject and summaries from feed excerpts. Coverage is limited to what publishers include in their feeds.
4. A separate Gemini call checks the draft against the excerpts and returns a critique and revision. Python checks source IDs, replaces missing entries and limits summary length. The renderer escapes text and attaches original links.
5. Fully autonomous mode saves HTML in `outbox/`. Human-in-the-loop mode returns a signed preview for up to 30 minutes. Approve to save it or discard and revise the goal.

## Deployment

Deploy this directory as a Flask app on Vercel. Set a random `APP_SECRET` for signing previews across instances and store `GEMINI_API_KEY` as a server-side secret. Redeploy after changes. Hosted files are temporary. Download HTML to keep an issue.

The default model is `gemini-3.5-flash-lite`, configurable with `GEMINI_MODEL`. Each successful AI run makes three calls. Public visitors share the project quota. Use a free-tier project without billing to avoid paid usage. Goals, public excerpts and drafts are processed by Google in AI mode. Avoid sensitive information.

If Gemini times out, reaches quota or returns an error, the run log identifies the affected step and fallback. A failed review retains the draft and applies local checks. Transient server errors are retried once with Gemini 3.1 Flash-Lite.

Try “Create a weekly newsletter on latest crypto trends and bitcoin” to use Bitcoin Magazine, Decrypt and Cointelegraph. Every topic is searched via Google News RSS, supplemented by curated publisher feeds. Search queries contain the extracted topic and keywords. Headline-only sources are labeled as headline briefs. The search uses English-language results and requires five recent matches.

The studio keeps the latest preview in session storage for the current tab. Editing a goal or retrying preserves it until a new issue succeeds. The preview displays structured story data, and Download HTML saves the standalone email.
