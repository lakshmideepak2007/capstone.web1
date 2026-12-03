import io
import os
import re
import uuid
import base64
from datetime import datetime, timezone
from xml.sax.saxutils import escape

import streamlit as st
from PIL import Image

try:
    from supabase import create_client
except ImportError:
    create_client = None

try:
    from huggingface_hub import InferenceClient
except ImportError:
    InferenceClient = None


# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Avatar Creator AI",
    page_icon="✦",
    layout="wide",
)

st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #f7f8ff, #eef2ff);
    }
    .block-container {
        max-width: 1150px;
        padding-top: 2rem;
        padding-bottom: 3rem;
    }
    .hero {
        padding: 28px;
        border-radius: 22px;
        background: white;
        border: 1px solid #e3e7f5;
        margin-bottom: 22px;
    }
    .hero h1 {
        color: #3730a3;
        margin-bottom: 8px;
    }
    .hero p {
        color: #596579;
        font-size: 1.05rem;
    }
    .preview {
        background: white;
        border: 1px solid #e1e6f0;
        border-radius: 20px;
        padding: 20px;
        text-align: center;
    }
    div.stButton > button {
        border-radius: 10px;
        min-height: 44px;
    }
</style>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SECRETS AND CONNECTIONS
# --------------------------------------------------

def secret_value(name, default=""):
    try:
        return str(st.secrets.get(name, default)).strip()
    except Exception:
        return os.getenv(name, default).strip()


@st.cache_resource
def get_supabase_client(url, key):
    if not url or not key or create_client is None:
        return None
    return create_client(url, key)


supabase = None
supabase_error = None

try:
    supabase_url = secret_value("SUPABASE_URL")
    supabase_key = secret_value("SUPABASE_KEY")

    if not supabase_url or not supabase_key:
        supabase_error = "Add SUPABASE_URL and SUPABASE_KEY in Streamlit Secrets."
    else:
        supabase = get_supabase_client(supabase_url, supabase_key)

except Exception as exc:
    supabase_error = str(exc)


# --------------------------------------------------
# AI IMAGE GENERATION
# --------------------------------------------------

def generate_ai_avatar(image, prompt):
    token = secret_value("HF_TOKEN")
    model = secret_value("HF_MODEL")

    if not token:
        raise ValueError(
            "Hugging Face token is missing. Add HF_TOKEN in Streamlit Secrets."
        )

    if not model:
        raise ValueError(
            "Add HF_MODEL in Streamlit Secrets using an image-to-image model."
        )

    if InferenceClient is None:
        raise ValueError(
            "huggingface_hub is not installed. Update requirements.txt."
        )

    client = InferenceClient(
        model=model,
        token=token,
        timeout=180,
    )

    result = client.image_to_image(
        image=image,
        prompt=prompt,
    )

    if isinstance(result, Image.Image):
        return result.convert("RGB")

    if hasattr(result, "read"):
        return Image.open(result).convert("RGB")

    raise ValueError("The AI model returned an unsupported image result.")


# --------------------------------------------------
# SVG AVATAR FALLBACK
# --------------------------------------------------

def create_svg_avatar(
    name,
    skin,
    hair,
    background,
    eyes,
    expression,
    accessory,
):
    safe_name = escape(name.strip() or "My Avatar")

    mouth = {
        "Happy": '<path d="M145 157 Q180 195 215 157" '
                 'fill="none" stroke="#713f36" stroke-width="6" '
                 'stroke-linecap="round"/>',
        "Neutral": '<path d="M151 169 L209 169" '
                   'fill="none" stroke="#713f36" stroke-width="6" '
                   'stroke-linecap="round"/>',
        "Surprised": '<ellipse cx="180" cy="166" rx="13" ry="17" '
                     'fill="#713f36"/>',
    }.get(expression, "")

    eye_shapes = {
        "Round": (
            '<circle cx="145" cy="132" r="9" fill="#24243b"/>'
            '<circle cx="215" cy="132" r="9" fill="#24243b"/>'
        ),
        "Soft": (
            '<ellipse cx="145" cy="132" rx="9" ry="5" fill="#24243b"/>'
            '<ellipse cx="215" cy="132" rx="9" ry="5" fill="#24243b"/>'
        ),
    }.get(eyes, "")

    accessory_svg = {
        "None": "",
        "Glasses": (
            '<g fill="none" stroke="#26324b" stroke-width="5">'
            '<circle cx="145" cy="132" r="20"/>'
            '<circle cx="215" cy="132" r="20"/>'
            '<path d="M165 132 L195 132"/>'
            '</g>'
        ),
        "Crown": (
            '<path d="M112 69 L105 35 L143 57 L180 23 '
            'L217 57 L255 35 L248 69 Z" fill="#fbbf24"/>'
        ),
    }.get(accessory, "")

    return f"""<svg xmlns="http://www.w3.org/2000/svg"
        width="360" height="420" viewBox="0 0 360 420">
      <rect width="360" height="420" rx="24" fill="{background}"/>
      <ellipse cx="180" cy="360" rx="100" ry="18" fill="#000000" opacity=".08"/>
      <path d="M65 355 Q70 245 180 245 Q290 245 295 355 Z"
            fill="#6366f1"/>
      <path d="M145 235 L145 265 Q180 290 215 265 L215 235 Z"
            fill="{skin}"/>
      <ellipse cx="180" cy="150" rx="82" ry="100" fill="{skin}"/>
      <path d="M98 132 Q88 47 180 47 Q270 43 262 132
               L250 112 Q225 81 177 85 Q134 81 108 113 Z"
            fill="{hair}"/>
      <path d="M99 117 Q83 158 105 190 L113 150 Z" fill="{hair}"/>
      <path d="M261 117 Q277 158 255 190 L247 150 Z" fill="{hair}"/>
      {eye_shapes}
      {mouth}
      {accessory_svg}
      <text x="180" y="394" text-anchor="middle"
            font-family="Arial, sans-serif" font-size="17"
            font-weight="600" fill="#ffffff">{safe_name}</text>
    </svg>"""


# --------------------------------------------------
# SAVE IMAGE TO SUPABASE STORAGE AND DATABASE
# --------------------------------------------------

def save_avatar_to_supabase(
    image_bytes,
    filename,
    content_type,
    avatar_style,
    prompt,
):
    if supabase is None:
        raise RuntimeError(
            supabase_error or "Supabase connection is not configured."
        )

    # Unique file path prevents filename collisions.
    safe_filename = re.sub(
        r"[^A-Za-z0-9._-]",
        "_",
        filename,
    )
    storage_path = (
        f"{datetime.now(timezone.utc):%Y/%m/%d}/"
        f"{uuid.uuid4().hex}_{safe_filename}"
    )

    # Upload the actual image file.
    supabase.storage.from_("avatars").upload(
        path=storage_path,
        file=image_bytes,
        file_options={
            "content-type": content_type,
            "upsert": "false",
        },
    )

    # Get the URL for this public bucket.
    public_result = supabase.storage.from_("avatars").get_public_url(
        storage_path
    )

    if isinstance(public_result, str):
        image_url = public_result
    elif isinstance(public_result, dict):
        image_url = (
            public_result.get("publicUrl")
            or public_result.get("publicURL")
            or ""
        )
    else:
        image_url = str(public_result)

    # Save the metadata only after the upload succeeds.
    record = {
        "filename": filename,
        "avatar_style": avatar_style,
        "prompt": prompt,
        "storage_path": storage_path,
        "image_url": image_url,
    }

    supabase.table("avatar_history").insert(record).execute()

    return image_url, storage_path


# --------------------------------------------------
# WEBSITE HEADER
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <h1>✦ Avatar Creator AI</h1>
    <p>Create a custom avatar, transform your photo with AI,
    save your creation to the cloud, and download it anytime.</p>
</div>
""", unsafe_allow_html=True)


# --------------------------------------------------
# SIDEBAR CUSTOMIZATION
# --------------------------------------------------

st.sidebar.title("🎨 Avatar Studio")
st.sidebar.caption("Customize your avatar")

avatar_name = st.sidebar.text_input(
    "Avatar name",
    value="My Avatar",
)

avatar_style = st.sidebar.selectbox(
    "Avatar style",
    [
        "3D Cartoon",
        "Anime",
        "Digital Art",
        "Cute Character",
        "Professional Portrait",
    ],
)

skin = st.sidebar.selectbox(
    "Skin tone",
    ["#F1C7A5", "#D99A72", "#A96D4F", "#70452F", "#F6D8C4"],
)

hair = st.sidebar.selectbox(
    "Hair color",
    ["#2D1B13", "#5B3524", "#111827", "#D4A72C", "#9B4D35"],
)

background = st.sidebar.selectbox(
    "Background",
    ["#DDE7FF", "#FCE7F3", "#DCFCE7", "#FEF3C7", "#EDE9FE"],
)

eyes = st.sidebar.selectbox("Eyes", ["Round", "Soft"])
expression = st.sidebar.selectbox(
    "Expression",
    ["Happy", "Neutral", "Surprised"],
)
accessory = st.sidebar.selectbox(
    "Accessory",
    ["None", "Glasses", "Crown"],
)


# --------------------------------------------------
# MAIN WORKSPACE
# --------------------------------------------------

left, right = st.columns([1, 1], gap="large")

with left:
    st.subheader("1. Upload your photo")
    uploaded_photo = st.file_uploader(
        "Choose a photo (optional)",
        type=["png", "jpg", "jpeg", "webp"],
        help="Upload a photo if you want to try AI image-to-image generation.",
    )

    if uploaded_photo is not None:
        try:
            original_image = Image.open(uploaded_photo).convert("RGB")
            st.image(
                original_image,
                caption="Your original photo",
                use_container_width=True,
            )
        except Exception:
            original_image = None
            st.error("The uploaded image could not be opened.")
    else:
        original_image = None

    st.subheader("2. Describe your avatar")
    prompt = st.text_area(
        "AI prompt",
        value=(
            f"Create a {avatar_style.lower()} avatar inspired by the uploaded "
            "photo. Keep the person's recognizable facial features, hairstyle, "
            "and expression. Clean background, polished details, high quality."
        ),
        height=120,
        key="avatar_prompt",
    )

    generate_mode = st.radio(
        "Generation method",
        [
            "AI transform uploaded photo",
            "Create customizable SVG avatar",
        ],
    )

    if st.button("✨ Generate Avatar", type="primary", use_container_width=True):
        if generate_mode == "AI transform uploaded photo":
            if original_image is None:
                st.warning("Upload a photo first to use AI image transformation.")
            else:
                with st.spinner("Generating your avatar..."):
                    try:
                        generated_image = generate_ai_avatar(
                            original_image,
                            prompt,
                        )
                        output = io.BytesIO()
                        generated_image.save(output, format="PNG")

                        st.session_state["avatar_bytes"] = output.getvalue()
                        st.session_state["avatar_filename"] = "avatar.png"
                        st.session_state["avatar_content_type"] = "image/png"
                        st.session_state["avatar_style"] = avatar_style
                        st.session_state["avatar_prompt"] = prompt
                        st.session_state["avatar_generated"] = True

                    except Exception as exc:
                        st.error(f"AI generation failed: {exc}")

        else:
            svg = create_svg_avatar(
                avatar_name,
                skin,
                hair,
                background,
                eyes,
                expression,
                accessory,
            )
            st.session_state["avatar_bytes"] = svg.encode("utf-8")
            st.session_state["avatar_filename"] = "avatar.svg"
            st.session_state["avatar_content_type"] = "image/svg+xml"
            st.session_state["avatar_style"] = avatar_style
            st.session_state["avatar_prompt"] = prompt
            st.session_state["avatar_generated"] = True


with right:
    st.subheader("3. Avatar preview")

    if st.session_state.get("avatar_generated", False):
        avatar_bytes = st.session_state["avatar_bytes"]
        avatar_filename = st.session_state["avatar_filename"]
        avatar_content_type = st.session_state["avatar_content_type"]

        if avatar_content_type == "image/svg+xml":
            svg_b64 = base64.b64encode(avatar_bytes).decode("utf-8")
            st.markdown(
                f'<div class="preview">'
                f'<img alt="Generated avatar" '
                f'src="data:image/svg+xml;base64,{svg_b64}" '
                f'style="width:100%;max-width:360px;height:auto;"/>'
                f'</div>',
                unsafe_allow_html=True,
            )
        else:
            st.image(
                avatar_bytes,
                caption="Your generated avatar",
                use_container_width=True,
            )

        st.caption(f"File: {avatar_filename}")

        st.download_button(
            label="⬇️ Download Image",
            data=avatar_bytes,
            file_name=avatar_filename,
            mime=avatar_content_type,
            use_container_width=True,
        )

        st.divider()
        st.subheader("4. Save to cloud")

        if supabase is None:
            st.warning(
                "Supabase is not connected. Check SUPABASE_URL and "
                "SUPABASE_KEY in Streamlit Secrets."
            )

        if st.button(
            "☁️ Save Avatar to Supabase",
            type="primary",
            use_container_width=True,
            disabled=(supabase is None),
        ):
            # Avoid duplicate uploads from repeated clicks in the same session.
            if st.session_state.get("avatar_saved_bytes") == avatar_bytes:
                st.info("This avatar has already been saved in this session.")
            else:
                with st.spinner("Uploading image and saving its details..."):
                    try:
                        image_url, storage_path = save_avatar_to_supabase(
                            image_bytes=avatar_bytes,
                            filename=avatar_filename,
                            content_type=avatar_content_type,
                            avatar_style=st.session_state.get(
                                "avatar_style", avatar_style
                            ),
                            prompt=st.session_state.get(
                                "avatar_prompt", prompt
                            ),
                        )

                        st.session_state["avatar_saved_bytes"] = avatar_bytes
                        st.session_state["avatar_saved_url"] = image_url
                        st.session_state["avatar_saved_path"] = storage_path

                        st.success("Avatar image and details saved successfully!")
                        st.write("**Storage path:**")
                        st.code(storage_path)

                        if image_url:
                            st.markdown(
                                f"[Open saved avatar image]({image_url})"
                            )

                    except Exception as exc:
                        st.error(
                            "Could not save the avatar. Check your Supabase "
                            "bucket, table, and security policies."
                        )
                        st.code(str(exc))

    else:
        st.info(
            "Generate an avatar first. Your image preview, download option, "
            "and Supabase Save button will appear here."
        )


# --------------------------------------------------
# CONNECTION STATUS
# --------------------------------------------------

st.divider()
with st.expander("Backend connection status"):
    if supabase is not None:
        st.success("Supabase client configured")
    else:
        st.error(supabase_error or "Supabase is not configured")

    if secret_value("HF_TOKEN"):
        st.success("Hugging Face token configured")
    else:
        st.warning("Hugging Face token missing; AI transformation is unavailable.")
