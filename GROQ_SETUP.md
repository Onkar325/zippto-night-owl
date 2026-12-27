# Add the Groq chat (never put the key in code)
1. Copy this folder's files into your repo (`robocopy <path>\day5b_Groq . /E`). It replaces `app.py`, `requirements.txt`, `.gitignore`.
2. **Local test:** create `.streamlit\secrets.toml` (this file is git-ignored) containing:

       GROQ_API_KEY = "your key here"

   then `python -m pip install -r requirements.txt` and `python -m streamlit run app.py`. Open the "Ask AI" tab.
3. **Check before pushing:** `git status` must NOT list `secrets.toml`. Only `secrets.toml.example` may appear.
4. **Deploy:** on share.streamlit.io open your app, **Settings -> Secrets**, paste the same `GROQ_API_KEY = "..."` line, save. The app restarts.
5. Push: `git add .` / `git commit -m "Add Groq ask-the-data chat"` / `git push`.

If a key was ever pasted in chat or committed, revoke it in the Groq console and make a new one.
