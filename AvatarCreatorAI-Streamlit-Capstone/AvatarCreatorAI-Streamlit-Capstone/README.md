# Avatar Creator AI — Streamlit Capstone

A Streamlit avatar-creation web app with four presets, prompt/style controls, a downloadable SVG fallback avatar, and optional Hugging Face image-generation integration.

## Run locally (Windows / VS Code)

```powershell
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python -m streamlit run streamlit_app.py
```

Open the local URL printed by Streamlit, usually http://localhost:8501.

## Deploy to Streamlit Community Cloud

1. Upload the contents of this folder to the root of your GitHub repository.
2. Confirm `streamlit_app.py` and `requirements.txt` are at the repository root.
3. Open https://share.streamlit.io/ and sign in with GitHub.
4. Create an app, choose the repository and branch, and set **Main file path** to `streamlit_app.py`.
5. Deploy. For an existing app, change its main file path to `streamlit_app.py`, save, and reboot/redeploy.
6. For errors, open Manage app → Logs and read the first traceback.

## Optional AI image generation

The app works without a token using a built-in SVG demo generator. This fallback is programmatic illustration, not a trained AI model.

To enable Hugging Face image generation:
1. Create a Hugging Face token with inference permission.
2. In Streamlit Cloud, open app Settings → Secrets.
3. Add TOML (replace the token; never commit a real token to GitHub):

```toml
HF_TOKEN = "hf_your_real_token_here"
HF_MODEL = "stabilityai/stable-diffusion-xl-base-1.0"
```

4. Save and reboot the app.

Model availability, provider APIs, permissions, and quotas can change. Test the configured model; if the provider request fails, the app falls back to SVG.

## Original Flask backend

Keep your existing `app.py`, `templates/`, and `static/` if you still want the Flask version. Streamlit Cloud must use `streamlit_app.py` as the main file for this version.

## Limitations

- Feedback is a demo and is not saved to a database.
- SVG fallback is not AI-generated imagery.
- Real AI image generation requires a valid token and accessible image-generation model.
