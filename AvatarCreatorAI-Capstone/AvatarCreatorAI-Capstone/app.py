import os
import base64
import io
import requests
from flask import Flask, render_template, request, jsonify, send_file
from dotenv import load_dotenv

load_dotenv()
app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 8 * 1024 * 1024

HF_TOKEN = os.getenv('HF_TOKEN', '').strip()
HF_MODEL = os.getenv('HF_MODEL', 'stabilityai/stable-diffusion-xl-base-1.0').strip()

PRESETS = [
    {'id': 'friendly', 'name': 'Friendly', 'description': 'Warm colors and a welcoming look', 'skin': '#c6865a', 'hair': '#30211b', 'shirt': '#6c63ff', 'background': '#e9e7ff', 'style': 'friendly cartoon portrait'},
    {'id': 'creative', 'name': 'Creative', 'description': 'Bright colors for a playful profile', 'skin': '#f0c5a1', 'hair': '#5b2c83', 'shirt': '#ff7a59', 'background': '#fff0df', 'style': 'creative colorful cartoon portrait'},
    {'id': 'professional', 'name': 'Professional', 'description': 'A clean, polished profile avatar', 'skin': '#8d5524', 'hair': '#21150f', 'shirt': '#1d6a73', 'background': '#dff4f2', 'style': 'professional friendly vector portrait'},
    {'id': 'dreamy', 'name': 'Dreamy', 'description': 'Soft pastel colors and a gentle mood', 'skin': '#f2c6b4', 'hair': '#8b5e83', 'shirt': '#e7a8c7', 'background': '#fce8f1', 'style': 'dreamy pastel cartoon portrait'},
]

@app.get('/')
def home():
    return render_template('index.html', presets=PRESETS)

@app.get('/api/health')
def health():
    return jsonify({'status': 'ok', 'app': 'Avatar Creator AI', 'ai_image_generation_configured': bool(HF_TOKEN)})

@app.get('/api/presets')
def presets():
    return jsonify({'presets': PRESETS})

@app.post('/api/generate')
def generate():
    data = request.get_json(silent=True) or {}
    prompt = str(data.get('prompt', '')).strip()
    style = str(data.get('style', '3D cartoon')).strip()[:80]
    if not prompt:
        return jsonify({'error': 'Please enter a description for your avatar.'}), 400
    if len(prompt) > 500:
        return jsonify({'error': 'Description must be 500 characters or fewer.'}), 400

    # Real AI image generation is enabled when the user supplies a Hugging Face token.
    if HF_TOKEN:
        try:
            url = f'https://api-inference.huggingface.co/models/{HF_MODEL}'
            response = requests.post(
                url,
                headers={'Authorization': f'Bearer {HF_TOKEN}', 'Accept': 'image/png'},
                json={'inputs': f'Avatar portrait, {style} style, centered head and shoulders, clean background, high quality. Description: {prompt}'},
                timeout=90,
            )
            if response.ok and response.headers.get('content-type', '').startswith('image/'):
                encoded = base64.b64encode(response.content).decode('ascii')
                return jsonify({'mode': 'ai', 'image': f"data:{response.headers.get('content-type', 'image/png')};base64,{encoded}", 'message': 'AI-generated avatar created.'})
            detail = 'The AI provider did not return an image. Check your model access or try again shortly.'
            try:
                payload = response.json()
                if isinstance(payload, dict) and payload.get('error'):
                    detail = str(payload['error'])[:300]
            except ValueError:
                pass
            return jsonify({'error': detail, 'hint': 'You can still use the built-in SVG avatar generator.'}), 502
        except requests.RequestException:
            return jsonify({'error': 'Could not reach the AI image provider. Check your internet connection and try again.'}), 502

    # Safe offline fallback: produce an attractive editable SVG avatar locally.
    colors = ['#6c63ff', '#ff7a59', '#2a9d8f', '#e76f51', '#b565a7', '#457b9d']
    seed = sum(ord(c) for c in prompt)
    bg = colors[seed % len(colors)]
    skin = ['#f1c6a8', '#c6865a', '#8d5524', '#e0ac69'][seed % 4]
    hair = ['#2b1b14', '#5b2c83', '#242424', '#a35d2a'][seed % 4]
    shirt = colors[(seed // 3) % len(colors)]
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" role="img" aria-label="Generated avatar">
      <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop stop-color="{bg}"/><stop offset="1" stop-color="#f8f7ff"/></linearGradient></defs>
      <rect width="512" height="512" rx="48" fill="url(#bg)"/><circle cx="256" cy="230" r="156" fill="#ffffff" opacity=".18"/>
      <path d="M95 512 Q112 350 256 350 Q400 350 417 512" fill="{shirt}"/>
      <rect x="224" y="315" width="64" height="75" rx="26" fill="{skin}"/>
      <ellipse cx="256" cy="226" rx="112" ry="133" fill="{skin}"/>
      <path d="M145 221 Q119 75 253 75 Q388 72 369 224 L348 177 Q289 166 249 133 Q216 174 157 180Z" fill="{hair}"/>
      <path d="M157 230 Q142 196 158 176" fill="none" stroke="{hair}" stroke-width="19" stroke-linecap="round"/>
      <path d="M355 225 Q373 193 352 170" fill="none" stroke="{hair}" stroke-width="18" stroke-linecap="round"/>
      <ellipse cx="215" cy="230" rx="10" ry="13" fill="#292331"/><ellipse cx="297" cy="230" rx="10" ry="13" fill="#292331"/>
      <path d="M226 283 Q256 305 286 283" fill="none" stroke="#8e4b48" stroke-width="8" stroke-linecap="round"/>
      <path d="M181 207 Q211 192 232 207 M280 207 Q304 192 331 207" fill="none" stroke="{hair}" stroke-width="9" stroke-linecap="round"/>
      <text x="256" y="466" font-family="Arial,sans-serif" font-size="18" text-anchor="middle" fill="#fff" font-weight="700">AVATAR</text>
    </svg>'''
    encoded = base64.b64encode(svg.encode('utf-8')).decode('ascii')
    return jsonify({'mode': 'svg', 'image': f'data:image/svg+xml;base64,{encoded}', 'message': 'Avatar created with the built-in SVG generator. Add HF_TOKEN to enable AI image generation.'})

@app.post('/api/feedback')
def feedback():
    data = request.get_json(silent=True) or {}
    rating = data.get('rating')
    message = str(data.get('message', '')).strip()[:500]
    if rating not in [1, 2, 3, 4, 5]:
        return jsonify({'error': 'Rating must be a number from 1 to 5.'}), 400
    return jsonify({'status': 'received', 'rating': rating, 'message': 'Thank you for your feedback!'})

@app.get('/api/config')
def config():
    return jsonify({'ai_enabled': bool(HF_TOKEN), 'model': HF_MODEL if HF_TOKEN else None})

if __name__ == '__main__':
    port = int(os.getenv('PORT', '5000'))
    app.run(host='0.0.0.0', port=port, debug=os.getenv('FLASK_DEBUG', 'false').lower() == 'true')
