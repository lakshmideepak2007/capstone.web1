import os
import requests
import streamlit as st

st.set_page_config(
    page_title="Avatar Creator AI",
    page_icon="✦",
    layout="wide"
)

# Hugging Face configuration
try:
    HF_TOKEN = str(st.secrets.get("HF_TOKEN", "")).strip()
    HF_MODEL = str(
        st.secrets.get(
            "HF_MODEL",
            "stabilityai/stable-diffusion-xl-base-1.0"
        )
    ).strip()
except Exception:
    HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
    HF_MODEL = os.getenv(
        "HF_MODEL",
        "stabilityai/stable-diffusion-xl-base-1.0"
    ).strip()


# Avatar presets
PRESETS = {
    "Friendly": {
        "prompt": "A friendly cartoon avatar with warm colors and a welcoming smile",
        "style": "3D cartoon",
        "mood": "Friendly"
    },
    "Creative": {
        "prompt": "A creative colorful avatar with bold colors and an artistic background",
        "style": "Minimal vector",
        "mood": "Playful"
    },
    "Professional": {
        "prompt": "A polished professional profile avatar wearing smart casual clothes, soft studio lighting, clean background",
        "style": "Professional portrait",
        "mood": "Confident"
    },
    "Dreamy": {
        "prompt": "A dreamy pastel avatar with soft colors, gentle expression, subtle sparkles, peaceful background",
        "style": "Watercolor illustration",
        "mood": "Dreamy"
    }
}

STYLE_HINTS = {
    "3D cartoon": "3D cartoon render, smooth shading",
    "Anime": "anime illustration",
    "Minimal vector": "minimal vector illustration, clean shapes",
    "Pixel art": "pixel art portrait",
    "Watercolor illustration": "watercolor illustration, soft paper texture",
    "Professional portrait": "professional friendly profile portrait"
}

MOODS = [
    "Friendly",
    "Confident",
    "Playful",
    "Dreamy",
    "Futuristic"
]


# Built-in SVG avatar generator
def svg_avatar(prompt, style, mood):
    palettes = [
        ("#4F46E5", "#F1C6A8", "#2B1B14", "#4F46E5"),
        ("#FF7A59", "#C6865A", "#5B2C83", "#2A9D8F"),
        ("#2A9D8F", "#8D5524", "#242424", "#E76F51"),
        ("#B565A7", "#E0AC69", "#5A3825", "#457B9D"),
        ("#457B9D", "#F0C5A1", "#3A2634", "#FF7A59")
    ]

    bg, skin, hair, shirt = palettes[
        sum(ord(c) for c in prompt + style + mood) % len(palettes)
    ]

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
    width="640" height="640" viewBox="0 0 512 512"
    role="img" aria-label="Avatar preview">

    <defs>
        <linearGradient id="bg" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="{bg}"/>
            <stop offset="100%" stop-color="#F8F7FF"/>
        </linearGradient>

        <linearGradient id="shirt" x1="0" y1="0" x2="1" y2="1">
            <stop offset="0%" stop-color="{shirt}"/>
            <stop offset="100%" stop-color="#29234F"/>
        </linearGradient>
    </defs>

    <rect width="512" height="512" rx="48" fill="url(#bg)"/>

    <circle cx="256" cy="220" r="174" fill="#FFFFFF" opacity=".22"/>

    <circle cx="80" cy="110" r="12" fill="#FFFFFF" opacity=".8"/>
    <circle cx="423" cy="145" r="8" fill="#FFFFFF" opacity=".8"/>

    <path d="M74 512 Q92 350 256 350 Q420 350 438 512Z"
        fill="url(#shirt)"/>

    <path d="M218 334 L218 391 Q256 419 294 391 L294 334Z"
        fill="{skin}"/>

    <ellipse cx="256" cy="222" rx="112" ry="133" fill="{skin}"/>

    <path d="M145 220 Q117 76 253 70 Q391 68 369 224
        L348 176 Q290 166 249 132 Q216 174 157 181Z"
        fill="{hair}"/>

    <path d="M156 223 Q137 194 157 174"
        fill="none" stroke="{hair}" stroke-width="19"
        stroke-linecap="round"/>

    <path d="M356 223 Q376 192 354 171"
        fill="none" stroke="{hair}" stroke-width="18"
        stroke-linecap="round"/>

    <ellipse cx="215" cy="230" rx="10" ry="13" fill="#292331"/>
    <ellipse cx="297" cy="230" rx="10" ry="13" fill="#292331"/>

    <path d="M226 282 Q256 307 286 282"
        fill="none" stroke="#8E4B48" stroke-width="8"
        stroke-linecap="round"/>

    <path d="M181 207 Q210 193 232 207 M280 207 Q304 193 331 207"
        fill="none" stroke="{hair}" stroke-width="9"
        stroke-linecap="round"/>

    <rect x="150" y="420" width="212" height="42" rx="21"
        fill="#FFFFFF" opacity=".18"/>

    <text x="256" y="447" font-family="Arial,sans-serif"
        font-size="15" text-anchor="middle" fill="#FFFFFF"
        font-weight="700">{style.upper()}</text>

    </svg>"""


# AI image generation using Hugging Face
def request_ai_image(prompt, style, mood):
    if not HF_TOKEN:
        return None, (
            "No Hugging Face token configured. "
            "The built-in SVG avatar was used."
        )

    url = f"https://api-inference.huggingface.co/models/{HF_MODEL}"

    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {HF_TOKEN}",
                "Accept": "image/png"
            },
            json={
                "inputs": (
                    f"Avatar portrait, "
                    f"{STYLE_HINTS.get(style, style)} style, "
                    f"{mood} mood, centered head and shoulders, "
                    f"clean background, high quality. "
                    f"Description: {prompt}"
                )
            },
            timeout=90
        )

        content_type = response.headers.get("content-type", "")

        if response.ok and content_type.startswith("image/"):
            return (
                response.content,
                content_type
            ), "Image returned by the configured Hugging Face model."

        message = (
            "The AI provider did not return an image. "
            "Check the token, model access, and provider availability."
        )

        try:
            data = response.json()

            if isinstance(data, dict) and data.get("error"):
                message = str(data["error"])[:300]

        except ValueError:
            pass

        return None, message

    except requests.RequestException as exc:
        return None, f"Could not reach the AI provider: {exc}"


# Clear and readable light theme
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&display=swap');

:root {
    --background: #F5F7FC;
    --surface: #FFFFFF;
    --text: #172033;
    --muted: #475569;
    --border: #D9E0EC;
    --primary: #4F46E5;
    --primary-hover: #3730A3;
}

.stApp {
    background: var(--background);
    color: var(--text);
    font-family: 'DM Sans', sans-serif;
}

.block-container {
    max-width: 1350px;
    padding: 2rem 2rem 3rem;
}

html, body, [class*="css"] {
    font-family: 'DM Sans', sans-serif;
}

h1, h2, h3, h4, h5, h6 {
    color: var(--text) !important;
    font-weight: 700 !important;
}

p, label, .stCaption {
    color: var(--muted);
}

.brand {
    font-size: 1.8rem;
    font-weight: 700;
    color: var(--text);
    padding-bottom: 1.2rem;
}

.brand span,
.hero span {
    color: var(--primary);
}

.kicker {
    color: #4338CA;
    font-size: 0.85rem;
    font-weight: 700;
    letter-spacing: 0.12em;
    margin-top: 1rem;
}

.hero {
    font-size: clamp(2.5rem, 5vw, 4rem);
    line-height: 1.15;
    font-weight: 700;
    color: var(--text);
    margin: 0.7rem 0 1rem;
    overflow-wrap: anywhere;
}

.copy {
    color: var(--muted);
    font-size: 1.1rem;
    line-height: 1.7;
    max-width: 700px;
    margin-bottom: 1.8rem;
}

/* Clear white cards */
div[data-testid="stVerticalBlockBorderWrapper"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 18px;
    padding: 1.4rem;
    box-shadow: 0 5px 20px rgba(15, 23, 42, 0.06);
}

/* Input labels */
[data-testid="stTextArea"] label,
[data-testid="stTextInput"] label,
[data-testid="stSelectbox"] label,
[data-testid="stRadio"] label {
    color: var(--text) !important;
    font-weight: 700 !important;
    font-size: 1rem !important;
}

/* Text areas and text inputs */
[data-testid="stTextArea"] textarea,
[data-testid="stTextInput"] input {
    background: #FFFFFF !important;
    color: var(--text) !important;
    border: 1px solid #B8C4D6 !important;
    border-radius: 10px !important;
}

/* Select boxes */
[data-testid="stSelectbox"] > div > div {
    background: #FFFFFF !important;
    color: var(--text) !important;
    border-color: #B8C4D6 !important;
}

/* Dropdown text */
[data-testid="stSelectbox"] * {
    color: var(--text);
}

/* Buttons */
.stButton > button,
.stDownloadButton > button {
    min-height: 3rem;
    border-radius: 10px;
    font-weight: 700;
    border: 1px solid #C7D2E3;
    transition: all 0.2s ease;
}

/* Primary button */
.stButton > button[kind="primary"] {
    background: var(--primary);
    color: #FFFFFF;
    border: 1px solid var(--primary);
}

.stButton > button[kind="primary"]:hover {
    background: var(--primary-hover);
    color: #FFFFFF;
    border-color: var(--primary-hover);
}

/* Secondary and download buttons */
.stButton > button:not([kind="primary"]),
.stDownloadButton > button {
    background: #FFFFFF;
    color: var(--text);
}

.stButton > button:not([kind="primary"]):hover,
.stDownloadButton > button:hover {
    background: #EEF2FF;
    color: #312E81;
    border-color: var(--primary);
}

/* Improve captions and helper text */
[data-testid="stCaptionContainer"] {
    color: #475569 !important;
}

/* Improve success, info and error messages */
[data-testid="stAlert"] {
    border-radius: 12px;
}

/* Dividers */
hr {
    border-color: var(--border);
}

/* Download preview images */
[data-testid="stImage"] img {
    border-radius: 14px;
}

/* Feedback radio options */
[data-testid="stRadio"] {
    color: var(--text);
}

/* Keyboard focus visibility */
.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible {
    outline: 3px solid #818CF8;
    outline-offset: 3px;
}

/* Mobile layout */
@media (max-width: 700px) {
    .block-container {
        padding: 1rem;
    }

    .hero {
        font-size: 2.5rem;
    }

    .brand {
        font-size: 1.5rem;
    }

    div[data-testid="stVerticalBlockBorderWrapper"] {
        padding: 1rem;
        border-radius: 14px;
    }
}
</style>
""", unsafe_allow_html=True)


# Page heading
st.markdown(
    '<div class="brand">✦ Avatar<span>AI</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="kicker">✦ YOUR DIGITAL IDENTITY, REIMAGINED</div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="hero">Create an avatar that<br><span>feels like you.</span></div>',
    unsafe_allow_html=True
)

st.markdown(
    '<div class="copy">Describe your imagination. Customize your style. '
    'Bring your digital identity to life.</div>',
    unsafe_allow_html=True
)


# Initialize session state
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

if "avatar_mime" not in st.session_state:
    st.session_state.avatar_mime = "image/svg+xml"


# Main layout
left, right = st.columns([1.05, 0.95], gap="large")


# Left panel: avatar customization
with left:
    with st.container(border=True):
        st.subheader("① Describe your avatar")

        prompt = st.text_area(
            "What should your avatar look like?",
            key="prompt",
            max_chars=500,
            height=125,
            placeholder=(
                "A friendly space explorer with curly hair, "
                "round glasses, and a purple hoodie..."
            )
        )

        st.caption(f"{len(prompt)} / 500 characters")

        c1, c2 = st.columns(2)

        with c1:
            st.selectbox(
                "Art style",
                list(STYLE_HINTS),
                key="style"
            )

        with c2:
            st.selectbox(
                "Mood",
                MOODS,
                key="mood"
            )

        st.markdown("#### Start with a vibe")

        preset_cols = st.columns(2)

        # FIX: update widget values through a callback
        # before Streamlit renders the widgets again.
        def apply_preset(name):
            st.session_state.prompt = PRESETS[name]["prompt"]
            st.session_state.style = PRESETS[name]["style"]
            st.session_state.mood = PRESETS[name]["mood"]

        for i, name in enumerate(PRESETS):
            with preset_cols[i % 2]:
                st.button(
                    f"✦ {name}",
                    key=f"preset_{name}",
                    use_container_width=True,
                    on_click=apply_preset,
                    args=(name,)
                )

                st.caption(
                    PRESETS[name].get(
                        "description",
                        PRESETS[name]["mood"]
                    )
                )

        clicked = st.button(
            "✦ Generate my avatar ↗",
            type="primary",
            use_container_width=True
        )

        st.caption(
            "Works without an API key using the built-in SVG generator."
        )

        if clicked:
            if not prompt.strip():
                st.error("Please enter a description for your avatar.")

            else:
                with st.spinner("Creating your avatar..."):
                    ai, message = request_ai_image(
                        prompt.strip(),
                        st.session_state.style,
                        st.session_state.mood
                    )

                    if ai:
                        st.session_state.avatar_bytes, content_type = ai

                        st.session_state.avatar_kind = (
                            "png"
                            if "png" in content_type
                            else "image"
                        )

                        st.session_state.avatar_mime = content_type
                        st.session_state.avatar_message = message

                    else:
                        st.session_state.avatar_bytes = svg_avatar(
                            prompt.strip(),
                            st.session_state.style,
                            st.session_state.mood
                        ).encode("utf-8")

                        st.session_state.avatar_kind = "svg"
                        st.session_state.avatar_mime = "image/svg+xml"
                        st.session_state.avatar_message = message

                st.rerun()


# Right panel: avatar preview and download
with right:
    with st.container(border=True):
        st.subheader("③ Your creation")
        st.caption("LIVE PREVIEW")

        if st.session_state.avatar_bytes:
            if st.session_state.avatar_kind == "svg":
                st.markdown(
                    f'<div style="max-width:440px;margin:auto;'
                    f'border-radius:20px;overflow:hidden">'
                    f'{st.session_state.avatar_bytes.decode("utf-8")}'
                    f'</div>',
                    unsafe_allow_html=True
                )

                ext = "svg"

            else:
                st.image(
                    st.session_state.avatar_bytes,
                    use_container_width=True
                )

                ext = (
                    "png"
                    if "png" in st.session_state.avatar_mime
                    else "img"
                )

            st.success("Avatar created successfully")
            st.caption(st.session_state.avatar_message)

            st.download_button(
                "↓ Download avatar",
                data=st.session_state.avatar_bytes,
                file_name=f"avatar-creator.{ext}",
                mime=st.session_state.avatar_mime,
                use_container_width=True
            )

        else:
            st.markdown("""
            <div style="
                min-height:360px;
                border-radius:18px;
                background:linear-gradient(145deg,#E0E7FF,#FFFFFF);
                border:1px solid #D9E0EC;
                display:flex;
                align-items:center;
                justify-content:center;
                text-align:center;
                padding:2rem;
            ">
                <div>
                    <div style="font-size:4rem;color:#4F46E5">✧</div>
                    <div style="
                        font-size:1.4rem;
                        font-weight:700;
                        color:#172033;
                    ">Your avatar awaits</div>
                    <p style="color:#475569">
                        Enter a description and generate your first avatar.
                    </p>
                </div>
            </div>
            """, unsafe_allow_html=True)

            st.info("Ready to create")

        st.markdown("---")

        st.write(
            "✦ Personalized  ·  ◉ Instant preview  ·  ⇩ Ready to use"
        )

        if (
            st.session_state.avatar_kind == "svg"
            and st.session_state.avatar_bytes
        ):
            st.caption(
                "Built-in SVG demo mode. This is not a trained AI model."
            )


# Feedback section
with st.container(border=True):
    st.subheader("Help us improve")

    rating = st.radio(
        "Rate your experience",
        [1, 2, 3, 4, 5],
        horizontal=True,
        format_func=lambda n: "★" * n
    )

    feedback = st.text_input(
        "Optional feedback",
        max_chars=500,
        placeholder="What could be improved?"
    )

    if st.button("Send feedback ↗"):
        st.success(
            "Thank you! This demo does not store feedback in a database."
        )


# Footer
st.markdown("""
<div style="
    text-align:center;
    color:#64748B;
    font-size:.8rem;
    font-weight:600;
    letter-spacing:.1em;
    padding-top:2rem;
">
    AVATAR AI · CAPSTONE PROJECT
</div>
""", unsafe_allow_html=True)
