import os
import requests
import streamlit as st

st.set_page_config(page_title="Avatar Creator AI", page_icon="✦", layout="wide")

try:
    HF_TOKEN = str(st.secrets.get("HF_TOKEN", "")).strip()
    HF_MODEL = str(st.secrets.get("HF_MODEL", "stabilityai/stable-diffusion-xl-base-1.0")).strip()
except Exception:
    HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
    HF_MODEL = os.getenv("HF_MODEL", "stabilityai/stable-diffusion-xl-base-1.0").strip()

PRESETS = {
    "Friendly": {"prompt": "A friendly cartoon avatar with warm colors and a welcoming smile", "style": "3D cartoon", "mood": "Friendly"},
    "Creative": {"prompt": "A creative colorful avatar with bold colors and an artistic background", "style": "Minimal vector", "mood": "Playful"},
    "Professional": {"prompt": "A polished professional profile avatar wearing smart casual clothes, soft studio lighting, clean background", "style": "Professional portrait", "mood": "Confident"},
    "Dreamy": {"prompt": "A dreamy pastel avatar with soft colors, gentle expression, subtle sparkles, peaceful background", "style": "Watercolor illustration", "mood": "Dreamy"},
}
STYLE_HINTS = {
    "3D cartoon": "3D cartoon render, smooth shading",
    "Anime": "anime illustration",
    "Minimal vector": "minimal vector illustration, clean shapes",
    "Pixel art": "pixel art portrait",
    "Watercolor illustration": "watercolor illustration, soft paper texture",
    "Professional portrait": "professional friendly profile portrait",
}
MOODS = ["Friendly", "Confident", "Playful", "Dreamy", "Futuristic"]

def svg_avatar(prompt, style, mood):
    palettes = [
        ("#6c63ff", "#f1c6a8", "#2b1b14", "#6c63ff"),
        ("#ff7a59", "#c6865a", "#5b2c83", "#2a9d8f"),
        ("#2a9d8f", "#8d5524", "#242424", "#e76f51"),
        ("#b565a7", "#e0ac69", "#5a3825", "#457b9d"),
        ("#457b9d", "#f0c5a1", "#3a2634", "#ff7a59"),
    ]
    bg, skin, hair, shirt = palettes[sum(ord(c) for c in prompt + style + mood) % len(palettes)]
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="640" height="640" viewBox="0 0 512 512" role="img" aria-label="Avatar preview">
    <defs><linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="{bg}"/><stop offset="100%" stop-color="#f8f7ff"/></linearGradient><linearGradient id="shirt" x1="0" y1="0" x2="1" y2="1"><stop offset="0%" stop-color="{shirt}"/><stop offset="100%" stop-color="#29234f"/></linearGradient></defs>
    <rect width="512" height="512" rx="48" fill="url(#bg)"/><circle cx="256" cy="220" r="174" fill="#fff" opacity=".22"/>
    <circle cx="80" cy="110" r="12" fill="#fff" opacity=".8"/><circle cx="423" cy="145" r="8" fill="#fff" opacity=".8"/>
    <path d="M74 512 Q92 350 256 350 Q420 350 438 512Z" fill="url(#shirt)"/>
    <path d="M218 334 L218 391 Q256 419 294 391 L294 334Z" fill="{skin}"/>
    <ellipse cx="256" cy="222" rx="112" ry="133" fill="{skin}"/>
    <path d="M145 220 Q117 76 253 70 Q391 68 369 224 L348 176 Q290 166 249 132 Q216 174 157 181Z" fill="{hair}"/>
    <path d="M156 223 Q137 194 157 174" fill="none" stroke="{hair}" stroke-width="19" stroke-linecap="round"/><path d="M356 223 Q376 192 354 171" fill="none" stroke="{hair}" stroke-width="18" stroke-linecap="round"/>
    <ellipse cx="215" cy="230" rx="10" ry="13" fill="#292331"/><ellipse cx="297" cy="230" rx="10" ry="13" fill="#292331"/>
    <path d="M226 282 Q256 307 286 282" fill="none" stroke="#8e4b48" stroke-width="8" stroke-linecap="round"/>
    <path d="M181 207 Q210 193 232 207 M280 207 Q304 193 331 207" fill="none" stroke="{hair}" stroke-width="9" stroke-linecap="round"/>
    <rect x="150" y="420" width="212" height="42" rx="21" fill="#fff" opacity=".18"/><text x="256" y="447" font-family="Arial,sans-serif" font-size="15" text-anchor="middle" fill="#fff" font-weight="700">{style.upper()}</text></svg>"""

def request_ai_image(prompt, style, mood):
    if not HF_TOKEN:
        return None, "No Hugging Face token configured. The built-in SVG avatar was used."
    url = f"https://api-inference.huggingface.co/models/{HF_MODEL}"
    try:
        response = requests.post(
            url,
            headers={"Authorization": f"Bearer {HF_TOKEN}", "Accept": "image/png"},
            json={"inputs": f"Avatar portrait, {STYLE_HINTS.get(style, style)} style, {mood} mood, centered head and shoulders, clean background, high quality. Description: {prompt}"},
            timeout=90,
        )
        content_type = response.headers.get("content-type", "")
        if response.ok and content_type.startswith("image/"):
            return (response.content, content_type), "Image returned by the configured Hugging Face model."
        message = "The AI provider did not return an image. Check the token, model access, and provider availability."
        try:
            data = response.json()
            if isinstance(data, dict) and data.get("error"):
                message = str(data["error"])[:300]
        except ValueError:
            pass
        return None, message
    except requests.RequestException as exc:
        return None, f"Could not reach the AI provider: {exc}"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Space+Grotesk:wght@400;500;600;700&display=swap');
.stApp {background:radial-gradient(circle at 8% 0%,#eeecff 0,transparent 28%),#f7f7fc;color:#211f35}
.block-container {max-width:1180px;padding-top:1.3rem;padding-bottom:2.5rem}
html,body,[class*="css"]{font-family:'DM Sans',sans-serif}
.brand{font-family:'Space Grotesk',sans-serif;font-size:1.35rem;font-weight:700;color:#211f35;padding:.6rem 0 1.4rem}
.brand span{color:#6c63ff}
.kicker{color:#6c63ff;letter-spacing:.13em;font-size:.75rem;font-weight:700;margin-top:1rem}
.hero{font-family:'Space Grotesk',sans-serif;font-size:clamp(2.5rem,5vw,4rem);line-height:1.06;letter-spacing:-.045em;font-weight:700;margin:.45rem 0 1rem;color:#211f35}
.hero span{color:#6c63ff}
.copy{color:#6e6a80;font-size:1.05rem;max-width:650px;margin-bottom:1.6rem}
div[data-testid="stVerticalBlockBorderWrapper"]{background:rgba(255,255,255,.9);border:1px solid #e9e7f3;border-radius:22px;padding:1.15rem;box-shadow:0 12px 35px rgba(40,32,80,.045)}
.stButton>button,.stDownloadButton>button{border-radius:12px;min-height:2.7rem;font-weight:700}
.stButton>button[kind="primary"]{background:#6c63ff;border-color:#6c63ff;color:white}
</style>
""", unsafe_allow_html=True)

st.markdown('<div class="brand">✦ Avatar<span>AI</span></div>', unsafe_allow_html=True)
st.markdown('<div class="kicker">✦ YOUR DIGITAL IDENTITY, REIMAGINED</div>', unsafe_allow_html=True)
st.markdown('<div class="hero">Create an avatar that<br><span>feels like you.</span></div>', unsafe_allow_html=True)
st.markdown('<div class="copy">Describe your imagination. Customize your style. Bring your digital identity to life.</div>', unsafe_allow_html=True)

if "prompt" not in st.session_state:
    st.session_state.prompt = PRESETS["Friendly"]["prompt"]
if "style" not in st.session_state:
    st.session_state.style = PRESETS["Friendly"]["style"]
if "mood" not in st.session_state:
    st.session_state.mood = PRESETS["Friendly"]["mood"]
if "avatar_bytes" not in st.session_state:
    st.session_state.avatar_bytes = None
if "avatar_kind" not in st.session_state:
    st.session_state.avatar_kind = "svg"
if "avatar_message" not in st.session_state:
    st.session_state.avatar_message = ""

left, right = st.columns([1.05, .95], gap="large")
with left:
    with st.container(border=True):
        st.subheader("① Describe your avatar")
        prompt = st.text_area("What should your avatar look like?", key="prompt", max_chars=500, height=125,
                              placeholder="A friendly space explorer with curly hair, round glasses, and a purple hoodie...")
        st.caption(f"{len(prompt)} / 500 characters")
        c1, c2 = st.columns(2)
        with c1:
            st.selectbox("Art style", list(STYLE_HINTS), key="style")
        with c2:
            st.selectbox("Mood", MOODS, key="mood")
        st.markdown("#### Start with a vibe")
        preset_cols = st.columns(2)
        for i, name in enumerate(PRESETS):
            with preset_cols[i % 2]:
                if st.button(f"✦ {name}", key=f"preset_{name}", use_container_width=True):
                    st.session_state.prompt = PRESETS[name]["prompt"]
                    st.session_state.style = PRESETS[name]["style"]
                    st.session_state.mood = PRESETS[name]["mood"]
                    st.rerun()
                st.caption(PRESETS[name]["description"] if "description" in PRESETS[name] else PRESETS[name]["mood"])
        clicked = st.button("✦ Generate my avatar ↗", type="primary", use_container_width=True)
        st.caption("Works without an API key using the built-in SVG generator.")
        if clicked:
            if not prompt.strip():
                st.error("Please enter a description for your avatar.")
            else:
                with st.spinner("Creating your avatar..."):
                    ai, message = request_ai_image(prompt.strip(), st.session_state.style, st.session_state.mood)
                    if ai:
                        st.session_state.avatar_bytes, content_type = ai
                        st.session_state.avatar_kind = "png" if "png" in content_type else "image"
                        st.session_state.avatar_mime = content_type
                        st.session_state.avatar_message = message
                    else:
                        st.session_state.avatar_bytes = svg_avatar(prompt.strip(), st.session_state.style, st.session_state.mood).encode("utf-8")
                        st.session_state.avatar_kind = "svg"
                        st.session_state.avatar_mime = "image/svg+xml"
                        st.session_state.avatar_message = message
                st.rerun()

with right:
    with st.container(border=True):
        st.subheader("③ Your creation")
        st.caption("LIVE PREVIEW")
        if st.session_state.avatar_bytes:
            if st.session_state.avatar_kind == "svg":
                st.markdown(f'<div style="max-width:440px;margin:auto;border-radius:20px;overflow:hidden">{st.session_state.avatar_bytes.decode("utf-8")}</div>', unsafe_allow_html=True)
                ext = "svg"
            else:
                st.image(st.session_state.avatar_bytes, use_container_width=True)
                ext = "png"
            st.success("Avatar created successfully")
            st.caption(st.session_state.avatar_message)
            st.download_button("↓ Download avatar", data=st.session_state.avatar_bytes,
                               file_name=f"avatar-creator.{ext}", mime=st.session_state.avatar_mime,
                               use_container_width=True)
        else:
            st.markdown("""<div style="height:360px;border-radius:18px;background:linear-gradient(145deg,#eeecff,#fdf2f8);display:flex;align-items:center;justify-content:center;text-align:center;padding:2rem">
            <div><div style="font-size:4rem;color:#8a80ff">✧</div><div style="font-size:1.4rem;font-weight:700;color:#292540">Your avatar awaits</div><p style="color:#77738a">Enter a description and generate your first avatar.</p></div></div>""", unsafe_allow_html=True)
            st.info("Ready to create")
        st.markdown("---")
        st.write("✦ Personalized  ·  ◉ Instant preview  ·  ⇩ Ready to use")
        if st.session_state.avatar_kind == "svg" and st.session_state.avatar_bytes:
            st.caption("Built-in SVG demo mode. This is not a trained AI model.")

with st.container(border=True):
    st.subheader("Help us improve")
    rating = st.radio("Rate your experience", [1, 2, 3, 4, 5], horizontal=True, format_func=lambda n: "★" * n)
    feedback = st.text_input("Optional feedback", max_chars=500, placeholder="What could be improved?")
    if st.button("Send feedback ↗"):
        st.success("Thank you! This demo does not store feedback in a database.")

st.markdown("<div style='text-align:center;color:#88839b;font-size:.75rem;letter-spacing:.1em;padding-top:2rem'>AVATAR AI · CAPSTONE PROJECT</div>", unsafe_allow_html=True)
