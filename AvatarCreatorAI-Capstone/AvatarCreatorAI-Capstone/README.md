# Avatar Creator AI — Capstone Project

A responsive web application for creating personalized digital avatar previews. The project includes a polished HTML/CSS/JavaScript interface, a Python Flask REST API, preset prompts, feedback validation, and downloadable avatar output.

## Features

- Responsive, modern avatar creator UI
- Four one-click starter prompts and multiple art-style options
- Built-in SVG avatar generator that works without an AI token
- Optional AI image generation through the Hugging Face Inference API
- Flask REST endpoints for health, presets, generation, configuration, and feedback
- Download generated avatar output
- Environment-based secrets; no API key is hard-coded

## Technology stack

- Frontend: HTML5, CSS3, JavaScript
- Backend: Python 3.10+ and Flask
- API: REST / JSON
- Built-in avatar mode: SVG vector illustration
- Optional AI provider: Hugging Face Inference API (requires a valid token and model access)
- Deployment: Render, Gunicorn, or Docker

## Run locally on Windows

1. Install Python 3.10 or newer.
2. Extract the project ZIP and open the `AvatarCreatorAI-Capstone` folder in VS Code.
3. Open VS Code Terminal and run:

   ```powershell
   python -m venv .venv
   .venv\Scripts\Activate.ps1
   python -m pip install -r requirements.txt
   ```

4. Optional AI setup: copy `.env.example` to `.env` and put your Hugging Face token in `HF_TOKEN`. Do not share or commit your token. Without a token, the app runs in SVG demo mode.
5. Start the server:

   ```powershell
   python app.py
   ```

6. Open `http://127.0.0.1:5000` in your browser.

If PowerShell blocks virtual environment activation, run `python -m pip install -r requirements.txt` without activating the environment, or use Command Prompt and run `.venv\Scripts\activate.bat`.

## API endpoints

| Method | Endpoint | Description |
|---|---|---|
| GET | `/api/health` | Check API status and whether AI generation is configured |
| GET | `/api/presets` | Return starter avatar presets |
| GET | `/api/config` | Return safe public configuration status (never returns the token) |
| POST | `/api/generate` | Generate an avatar from a JSON prompt |
| POST | `/api/feedback` | Validate a 1–5 rating and return an acknowledgement |

### Example request: generate avatar

`POST http://127.0.0.1:5000/api/generate`

Header: `Content-Type: application/json`

```json
{
  "prompt": "A cheerful astronaut with curly hair and a purple hoodie",
  "style": "3D cartoon"
}
```

A successful response contains `mode` (`ai` or `svg`), an image data URL, and a message. The fallback SVG generator is a local illustrative demo and is not an AI model. For AI mode, provide a valid Hugging Face token and ensure the selected model is available to your account. Provider availability and usage limits may vary.

### Example request: feedback

`POST http://127.0.0.1:5000/api/feedback`

```json
{"rating": 5, "message": "Easy to use"}
```

Invalid input returns a JSON error and a suitable HTTP status code.

## Test with Postman

1. Start the Flask server.
2. Create a GET request to `http://127.0.0.1:5000/api/health`; click **Send** and expect HTTP 200.
3. Create a GET request to `http://127.0.0.1:5000/api/presets`; expect HTTP 200 and a JSON list.
4. Create a POST request to `http://127.0.0.1:5000/api/generate`. Choose **Body → raw → JSON**, enter the example JSON above, and click **Send**. Expect HTTP 200 if generation succeeds. The response contains a long image data URL.
5. Try an empty prompt to see the HTTP 400 validation response.
6. Create a POST request to `/api/feedback` with `{"rating": 5}`; expect HTTP 200. Try `{"rating": 8}` to test validation (HTTP 400).
7. Take screenshots of successful requests and responses for your assignment submission.

## Deploy on Render

1. Push this folder to a GitHub repository.
2. In Render, create a **Web Service** and connect the repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. If you want AI generation, add `HF_TOKEN` and optionally `HF_MODEL` under the service's Environment settings. Never put secrets in source code.
6. Deploy and open the generated service URL.

## Project limitations and honest AI description

Without `HF_TOKEN`, the app uses a deterministic SVG illustration generator. This is useful for testing the interface and API, but it is not AI image generation. With a valid token and an accessible inference model, the backend requests an AI-generated image. A third-party AI provider may require account setup, model permissions, or usage availability.

## Suggested future enhancements

- User accounts and saved avatar gallery
- Persistent feedback database
- More avatar controls and background removal
- Add moderation, rate limiting, and request logging before public production use
- Store generated images in object storage rather than returning data URLs

## Repository structure

```text
AvatarCreatorAI-Capstone/
├── app.py
├── requirements.txt
├── .env.example
├── .gitignore
├── Procfile
├── Dockerfile
├── README.md
├── templates/
│   └── index.html
└── static/
    ├── style.css
    └── script.js
```
