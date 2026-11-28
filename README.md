# ScienceTutor AI

A Flask + SQLite tutor for Physics, Mathematics and Chemistry. AI replies require an API key.

## Windows quick start
1. Install Python.
2. Open this folder in Command Prompt.
3. Run: `py -m venv venv`
4. Run: `venv\Scripts\activate`
5. Run: `pip install -r requirements.txt`
6. Set your key for this terminal session: `set OPENAI_API_KEY=your_api_key_here`
7. (Optional) `set OPENAI_MODEL=gpt-4.1-mini`
8. Run: `py app.py`
9. Open http://127.0.0.1:5000

Do not publish or share your API key. This starter app is for local learning; add authentication, rate limits, CSRF protections and production deployment hardening before hosting publicly.
