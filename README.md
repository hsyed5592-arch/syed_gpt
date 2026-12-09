# syed-GPT

A beginner-friendly ChatGPT-style app called **syed-GPT**, built with Streamlit and OpenRouter. Choose GPT-4o mini or Gemini 2.5 Flash, save multiple conversations locally, and adjust the system prompt and response settings. The app uses hosted models through OpenRouter; it does not train or host its own AI model.

## Features

- Multiple conversations saved as one JSON file per chat in `chats/`.
- Model selection, with GPT-4o mini selected by default.
- Adjustable creativity, response-token limit, context length, and streaming.
- System prompt edits only apply after selecting **Save system prompt**.
- API key read from `OPENROUTER_API_KEY` in the environment or Streamlit secrets.

## Run locally

1. Install Python 3.11 or newer.
2. From this folder, install dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

3. Add your OpenRouter key to `.streamlit/secrets.toml`:

   ```toml
   OPENROUTER_API_KEY = "your-openrouter-key"
   ```

   Or set the `OPENROUTER_API_KEY` environment variable. Never put a real key in source code or commit it.

4. Start the app:

   ```powershell
   python -m streamlit run app.py
   ```

## Push to GitHub

1. Create a GitHub repository and add this project folder to it.
2. Before pushing, confirm `.streamlit/secrets.toml`, `.env`, and `chats/*.json` are not staged. The included `.gitignore` excludes these files.
3. Push the project files, including `app.py`, `requirements.txt`, `.gitignore`, and this `README.md`.
4. Never commit an API key or private conversation files. If a key is accidentally committed, revoke it in OpenRouter and create a replacement.

## Deploy on Streamlit Community Cloud

1. Push the project to GitHub.
2. Sign in at [share.streamlit.io](https://share.streamlit.io/) and create an app from your repository.
3. Select the branch and set the app file path to `app.py`.
4. In the app's **Settings / Secrets**, add your own key:

   ```toml
   OPENROUTER_API_KEY = "your-openrouter-key"
   ```

5. Deploy or restart the app and send a test message.

## Privacy and deployment notes

This starter has no accounts or database. Visitors to the same deployed app share its saved chat files and can see or delete those conversations. The files are stored on the app server, not tied to a person. Streamlit Community Cloud's local filesystem may be cleared when an app restarts or is redeployed. Do not use this storage design for private or important conversations.

If you deploy a public app, visitors can use its configured OpenRouter key and may consume its credits. Add `OPENROUTER_API_KEY` in the deployment platform's secret settings, and do not commit `.streamlit/secrets.toml`.

## Guides

- [Student Guide QA](<./Copy of STUDENT_QA_GUIDE.md>)
- [Student Dev Guide](<./Copy of STUDENT_DEV_GUIDE.md>)
