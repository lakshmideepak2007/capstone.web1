
import os
import io
import streamlit as st
from PIL import Image, ImageOps
from huggingface_hub import InferenceClient

# ==================================================
# PAGE CONFIG
# ==================================================

st.set_page_config(
    page_title="Avatar Creator AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# ==================================================
# HUGGING FACE CONFIGURATION
# ==================================================

DEFAULT_MODEL = "stabilityai/stable-diffusion-xl-base-1.0"

try:
    HF_TOKEN = str(st.secrets.get("HF_TOKEN", "")).strip()
    HF_MODEL = str(
        st.secrets.get("HF_MODEL", DEFAULT_MODEL)
    ).strip()
except Exception:
    HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
    HF_MODEL = os.getenv("HF_MODEL", DEFAULT_MODEL).strip()

# ==================================================
# THEME
# ==================================================

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

.stApp {
    background: linear-gradient(135deg, #f8f9ff, #eef2ff);
    color: #20243a;
    font-family: 'Inter', sans-serif;
}

.block-container {
    max-width: 1250px;
    padding-top: 1.5rem;
    padding-bottom: 3rem;
}

.hero {
    padding: 30px;
    border-radius: 24px;
    background: linear-gradient(120deg, #6d5dfc, #b15cff, #f19acb);
    color: white;
    margin-bottom: 24px;
    box-shadow: 0 12px 35px rgba(95,75,220,.18);
}

.hero h1 {
    font-size: clamp(30px, 5vw, 46px);
    font-weight: 800;
}

.hero p {
    font-size: 16px;
}

div[data-testid="stSidebar"] {
    background: white;
}

.stButton > button,
.stDownloadButton > button {
    border-radius: 12px;
    min-height: 44px;
    font-weight: 600;
}

div[data-testid="stFileUploader"] {
    background: white;
    border-radius: 16px;
    padding: 12px;
}

</style>
""", unsafe_allow_html=True)

# ==================================================
# OPTIONS
# ==================================================

SKIN_TONES = {
    "Porcelain": "#ffe0cc",
    "Fair": "#f4c7a5",
    "Light": "#e8b28b",
    "Medium": "#c9875b",
    "Tan": "#a96842",
    "Brown": "#805033",
    "Deep brown": "#563522",
    "Ebony": "#38251f",
}

HAIR_COLORS = {
    "Black": "#211b26",
    "Dark brown": "#4a2d25",
    "Brown": "#70452f",
    "Blonde": "#e7c56c",
    "Red": "#b84436",
    "Pink": "#ed75b5",
    "Purple": "#8855d7",
    "Blue": "#437bd5",
    "White": "#eeeeee",
}

EYE_COLORS = [
    "Brown", "Dark brown", "Blue", "Green",
    "Hazel", "Grey", "Purple"
]

HAIR_STYLES = [
    "Short", "Long", "Curly", "Wavy",
    "Ponytail", "Bob cut", "Bun", "Bald"
]

FACE_SHAPES = ["Oval", "Round", "Square", "Heart", "Long"]

EXPRESSIONS = [
    "Friendly smile", "Big smile", "Neutral",
    "Happy laughing", "Surprised"
]

ACCESSORIES = [
    "None", "Glasses", "Sunglasses",
    "Earrings", "Headphones"
]

BACKGROUNDS = [
    "Lavender", "Sky blue", "Peach", "Mint",
    "Pink", "Cream", "Dark night", "White"
]

STYLES = [
    "3D cartoon character",
    "Pixar-like stylized 3D character",
    "Anime portrait",
    "Professional digital portrait",
    "Cute chibi avatar",
    "Fantasy character",
    "Semi-realistic digital avatar",
    "Watercolor illustration"
]

# ==================================================
# SVG AVATAR FALLBACK
# ==================================================

def create_svg_avatar(
    skin_name,
    hair_name,
    eye_color,
    hair_style,
    face_shape,
    expression,
    accessory,
    background
):
    skin = SKIN_TONES[skin_name]
    hair = HAIR_COLORS[hair_name]

    bg_colors = {
        "Lavender": "#e9e3ff",
        "Sky blue": "#dff1ff",
        "Peach": "#ffe5d8",
        "Mint": "#dff8ec",
        "Pink": "#ffe2f0",
        "Cream": "#fff4d9",
        "Dark night": "#24243e",
        "White": "#ffffff",
    }

    bg = bg_colors[background]

    face_paths = {
        "Oval": "M100 48 C65 48 43 78 45 119 C47 163 69 190 100 190 C131 190 153 163 155 119 C157 78 135 48 100 48 Z",
        "Round": "M100 49 C62 49 42 78 43 117 C44 159 66 188 100 190 C134 188 156 159 157 117 C158 78 138 49 100 49 Z",
        "Square": "M57 57 Q100 38 143 57 L151 132 Q145 181 100 190 Q55 181 49 132 Z",
        "Heart": "M100 189 C83 174 46 145 45 105 C44 66 74 43 100 67 C126 43 156 66 155 105 C154 145 117 174 100 189 Z",
        "Long": "M100 39 C67 39 48 72 50 121 C52 166 70 193 100 198 C130 193 148 166 150 121 C152 72 133 39 100 39 Z"
    }

    hair_shapes = {
        "Short": f'<path d="M45 91 Q42 38 100 35 Q157 38 155 91 L143 77 Q128 60 107 62 Q75 57 55 84 Z" fill="{hair}"/>',
        "Long": f'<path d="M43 92 Q35 35 100 34 Q165 35 157 92 L163 175 L143 175 L143 88 Q100 53 57 88 L57 175 L37 175 Z" fill="{hair}"/>',
        "Curly": f'<g fill="{hair}"><circle cx="55" cy="65" r="21"/><circle cx="76" cy="45" r="22"/><circle cx="101" cy="39" r="23"/><circle cx="126" cy="45" r="22"/><circle cx="146" cy="66" r="21"/><path d="M43 76 Q100 39 157 76 L151 96 Q100 65 49 96 Z"/></g>',
        "Wavy": f'<path d="M43 92 Q29 55 58 42 Q78 27 94 43 Q117 24 135 44 Q165 54 155 94 Q140 73 128 73 Q110 85 96 72 Q75 85 58 77 Z" fill="{hair}"/>',
        "Ponytail": f'<path d="M47 91 Q38 35 100 35 Q160 35 153 91 L143 78 Q120 56 101 63 Q72 58 55 83 Z" fill="{hair}"/><path d="M145 66 Q178 80 164 126 Q157 141 148 129 L151 83 Z" fill="{hair}"/>',
        "Bob cut": f'<path d="M43 95 Q34 31 100 33 Q166 31 157 95 L157 148 L140 162 L142 91 Q126 66 101 64 Q74 64 57 91 L60 162 L43 148 Z" fill="{hair}"/>',
        "Bun": f'<circle cx="101" cy="29" r="23" fill="{hair}"/><path d="M44 91 Q41 37 100 37 Q159 37 156 91 L143 78 Q124 60 101 64 Q75 59 56 84 Z" fill="{hair}"/>',
        "Bald": ""
    }

    if expression == "Neutral":
        mouth = '<path d="M84 156 L116 156" stroke="#9a4f51" stroke-width="4" stroke-linecap="round"/>'
    elif expression == "Surprised":
        mouth = '<ellipse cx="100" cy="157" rx="7" ry="9" fill="#9a4f51"/>'
    elif expression == "Happy laughing":
        mouth = '<path d="M78 148 Q100 178 122 148 Q100 193 78 148 Z" fill="#873c48"/>'
    elif expression == "Big smile":
        mouth = '<path d="M77 149 Q100 177 123 149 Q100 185 77 149 Z" fill="#9a4f51"/>'
    else:
        mouth = '<path d="M81 151 Q100 169 119 151" stroke="#9a4f51" stroke-width="4" fill="none" stroke-linecap="round"/>'

    accessory_svg = ""

    if accessory == "Glasses":
        accessory_svg = """
        <g fill="none" stroke="#343247" stroke-width="4">
            <rect x="58" y="101" width="35" height="27" rx="9"/>
            <rect x="107" y="101" width="35" height="27" rx="9"/>
            <path d="M93 112 L107 112"/>
        </g>
        """
    elif accessory == "Sunglasses":
        accessory_svg = """
        <g fill="#28263b" stroke="#28263b" stroke-width="3">
            <rect x="58" y="101" width="35" height="26" rx="8"/>
            <rect x="107" y="101" width="35" height="26" rx="8"/>
            <path d="M93 112 L107 112"/>
        </g>
        """
    elif accessory == "Earrings":
        accessory_svg = """
        <g fill="#e6b84e">
            <circle cx="46" cy="135" r="4"/>
            <circle cx="154" cy="135" r="4"/>
        </g>
        """
    elif accessory == "Headphones":
        accessory_svg = """
        <path d="M42 104 A58 58 0 0 1 158 104"
              fill="none" stroke="#48445d" stroke-width="9"/>
        <rect x="36" y="99" width="15" height="31" rx="6" fill="#48445d"/>
        <rect x="149" y="99" width="15" height="31" rx="6" fill="#48445d"/>
        """

    eyes = "#68412c"
    if eye_color == "Blue":
        eyes = "#4c91d8"
    elif eye_color == "Green":
        eyes = "#4d9a68"
    elif eye_color == "Grey":
        eyes = "#8b98a8"
    elif eye_color == "Hazel":
        eyes = "#a47a3f"
    elif eye_color == "Purple":
        eyes = "#8d63c7"
    elif eye_color == "Dark brown":
        eyes = "#35251f"

    return f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="400" height="440" viewBox="0 0 200 220">
        <rect width="200" height="220" rx="20" fill="{bg}"/>
        <path d="M58 185 Q100 167 142 185 L170 225 L30 225 Z" fill="#6c50d9"/>
        <path d="M43 111 C30 42 60 20 100 25 C144 20 170 56 157 112 L151 150 L49 150 Z" fill="{hair}"/>
        <ellipse cx="47" cy="122" rx="10" ry="15" fill="{skin}"/>
        <ellipse cx="153" cy="122" rx="10" ry="15" fill="{skin}"/>
        <path d="{face_paths[face_shape]}" fill="{skin}"/>
        <path d="M62 98 Q76 90 90 98" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>
        <path d="M110 98 Q124 90 138 98" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>
        <ellipse cx="76" cy="112" rx="10" ry="11" fill="white"/>
        <circle cx="76" cy="112" r="6" fill="{eyes}"/>
        <ellipse cx="124" cy="112" rx="10" ry="11" fill="white"/>
        <circle cx="124" cy="112" r="6" fill="{eyes}"/>
        <path d="M100 116 L95 137 Q100 141 105 137" stroke="#9c624a" stroke-width="2.5" fill="none"/>
        {mouth}
        {hair_shapes[hair_style]}
        {accessory_svg}
    </svg>
    """


# ==================================================
# HEADER
# ==================================================

st.markdown("""
<div class="hero">
    <h1>✦ Avatar Creator AI</h1>
    <p>Upload your photo, customize your avatar, generate an AI portrait,
    and download your result.</p>
</div>
""", unsafe_allow_html=True)

# ==================================================
# SIDEBAR CUSTOMIZATION
# ==================================================

st.sidebar.title("🎨 Avatar Studio")
st.sidebar.caption("Customize your digital character.")

avatar_style = st.sidebar.selectbox(
    "Avatar style",
    STYLES,
    index=0
)

face_shape = st.sidebar.selectbox("Face shape", FACE_SHAPES)
skin_name = st.sidebar.selectbox("Skin tone", list(SKIN_TONES.keys()))
hair_style = st.sidebar.selectbox("Hairstyle", HAIR_STYLES)
hair_name = st.sidebar.selectbox("Hair color", list(HAIR_COLORS.keys()))
eye_color = st.sidebar.selectbox("Eye color", EYE_COLORS)
expression = st.sidebar.selectbox("Expression", EXPRESSIONS)
accessory = st.sidebar.selectbox("Accessories", ACCESSORIES)
background = st.sidebar.selectbox("Background", BACKGROUNDS)

# ==================================================
# PHOTO UPLOAD
# ==================================================

st.subheader("📸 Upload your photo")

uploaded_file = st.file_uploader(
    "Choose a clear face photo",
    type=["png", "jpg", "jpeg", "webp"]
)

# ==================================================
# MAIN CONTENT
# ==================================================

left, right = st.columns(2, gap="large")

original_image = None

if uploaded_file is not None:
    try:
        original_image = ImageOps.exif_transpose(
            Image.open(uploaded_file)
        ).convert("RGB")

        original_image.thumbnail((1024, 1024))

    except Exception:
        st.error("This image could not be opened. Please upload another image.")
        st.stop()

with left:
    st.subheader("Original photo")

    if original_image is not None:
        st.image(original_image, use_container_width=True)
    else:
        st.info("Upload your photo to see it here.")

with right:
    st.subheader("Avatar preview")

    svg_avatar = create_svg_avatar(
        skin_name,
        hair_name,
        eye_color,
        hair_style,
        face_shape,
        expression,
        accessory,
        background
    )

    st.components.v1.html(
        svg_avatar,
        height=440,
        scrolling=False
    )

    st.download_button(
        "⬇️ Download customizable SVG avatar",
        data=svg_avatar.encode("utf-8"),
        file_name="avatar.svg",
        mime="image/svg+xml",
        use_container_width=True
    )

# ==================================================
# AI IMAGE-TO-IMAGE GENERATION
# ==================================================

st.divider()
st.subheader("✨ Generate an AI avatar from your photo")

prompt_extra = st.text_area(
    "Optional instructions",
    placeholder="Example: soft studio lighting, colorful background, detailed 3D character",
    height=90
)

preserve_face = st.checkbox(
    "Try to preserve my original facial appearance",
    value=True
)

if st.button(
    "✨ Generate AI avatar",
    type="primary",
    use_container_width=True
):
    if original_image is None:
        st.error("Please upload a photo first.")

    elif not HF_TOKEN:
        st.error(
            "Hugging Face token is missing. Add HF_TOKEN in "
            "Streamlit Cloud → Settings → Secrets."
        )

    else:
        style_prompt = (
            f"Transform the provided input photo into a {avatar_style}. "
            f"Face shape: {face_shape}. "
            f"Skin tone: {skin_name}. "
            f"Hair style: {hair_style}. "
            f"Hair color: {hair_name}. "
            f"Eye color: {eye_color}. "
            f"Expression: {expression}. "
            f"Accessories: {accessory}. "
            f"Background: {background}. "
            "Centered portrait, polished lighting, high-quality image."
        )

        if preserve_face:
            style_prompt += (
                " Preserve the person's recognizable facial identity, "
                "facial proportions, and overall appearance from the input photo."
            )

        if prompt_extra.strip():
            style_prompt += " " + prompt_extra.strip()

        try:
            with st.spinner(
                "Connecting to Hugging Face and generating your avatar..."
            ):
                client = InferenceClient(
                    provider="auto",
                    api_key=HF_TOKEN,
                    timeout=180
                )

                # This requires a model that supports image-to-image.
                generated = client.image_to_image(
                    image=original_image,
                    prompt=style_prompt,
                    model=HF_MODEL
                )

                generated = generated.convert("RGB")

                output = io.BytesIO()
                generated.save(output, format="PNG")
                png_bytes = output.getvalue()

                st.session_state["ai_avatar_png"] = png_bytes
                st.session_state["ai_avatar_prompt"] = style_prompt

            st.success("AI avatar generated successfully!")

        except Exception as exc:
            st.error("AI avatar generation failed.")
            st.warning(
                "Check your token, model access, provider availability, "
                "and whether the selected model supports image-to-image."
            )
            st.code(str(exc)[:1800])

# ==================================================
# DISPLAY AI RESULT
# ==================================================

if st.session_state.get("ai_avatar_png"):
    st.divider()
    st.subheader("🪄 Your generated AI avatar")

    st.image(
        st.session_state["ai_avatar_png"],
        caption="AI-generated avatar",
        use_container_width=True
    )

    st.download_button(
        "⬇️ Download AI avatar as PNG",
        data=st.session_state["ai_avatar_png"],
        file_name="my_ai_avatar.png",
        mime="image/png",
        type="primary",
        use_container_width=True
    )

# ==================================================
# FOOTER
# ==================================================

st.divider()

st.markdown("""
<div style="text-align:center; color:#77778d; padding:12px;">
    <b>Avatar Creator AI</b><br>
    Upload • Customize • Create • Download
</div>
""", unsafe_allow_html=True)
