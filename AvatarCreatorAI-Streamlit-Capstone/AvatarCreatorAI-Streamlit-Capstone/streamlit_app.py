import io
import os
import re
import uuid
from datetime import datetime, timezone

import streamlit as st
import torch
from PIL import Image, ImageOps
from diffusers import StableDiffusionImg2ImgPipeline
from supabase import create_client


# ==================================================
# PAGE CONFIGURATION
# ==================================================

st.set_page_config(
    page_title="Avatar Creator AI",
    page_icon="🎨",
    layout="wide",
)

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #f5f3ff, #eff6ff);
}
.block-container {
    max-width: 1150px;
    padding-top: 2rem;
}
.hero {
    background: white;
    border: 1px solid #e0e7ff;
    border-radius: 20px;
    padding: 24px;
    margin-bottom: 22px;
}
.hero h1 {
    color: #4338ca;
}
div.stButton > button,
div.stDownloadButton > button {
    border-radius: 10px;
    min-height: 44px;
}
</style>
""", unsafe_allow_html=True)


# ==================================================
# SETTINGS
# ==================================================

MODEL_ID = "stable-diffusion-v1-5/stable-diffusion-v1-5"

# CPU works without a GPU, but generation can be very slow.
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"


# ==================================================
# SUPABASE CONNECTION
# ==================================================

@st.cache_resource
def connect_supabase(url, key):
    return create_client(url, key)


def read_secret(name):
    try:
        return str(st.secrets.get(name, "")).strip()
    except Exception:
        return os.getenv(name, "").strip()


supabase = None
supabase_error = None

try:
    supabase_url = read_secret("SUPABASE_URL")
    supabase_key = read_secret("SUPABASE_KEY")

    if supabase_url and supabase_key:
        supabase = connect_supabase(supabase_url, supabase_key)
    else:
        supabase_error = (
            "Add SUPABASE_URL and SUPABASE_KEY "
            "to Streamlit Secrets."
        )
except Exception as error:
    supabase_error = str(error)


# ==================================================
# LOAD OPEN-SOURCE IMAGE-TO-IMAGE MODEL
# ==================================================

@st.cache_resource(show_spinner=False)
def load_ai_model():
    dtype = torch.float16 if torch.cuda.is_available() else torch.float32

    pipeline = StableDiffusionImg2ImgPipeline.from_pretrained(
        MODEL_ID,
        torch_dtype=dtype,
        safety_checker=None,
    )

    pipeline = pipeline.to(DEVICE)

    # Reduce memory use where supported.
    pipeline.enable_attention_slicing()

    return pipeline


# ==================================================
# GENERATE AVATAR
# ==================================================

def generate_avatar(
    original_image,
    prompt,
    strength,
    steps,
    seed,
):
    pipeline = load_ai_model()

    image = ImageOps.exif_transpose(original_image).convert("RGB")

    # Keep dimensions compatible with the model.
    image.thumbnail((512, 512))

    width = max(256, (image.width // 8) * 8)
    height = max(256, (image.height // 8) * 8)

    image = image.resize((width, height), Image.Resampling.LANCZOS)

    generator = torch.Generator(device=DEVICE).manual_seed(seed)

    result = pipeline(
        prompt=prompt,
        image=image,
        strength=strength,
        guidance_scale=7.5,
        num_inference_steps=steps,
        generator=generator,
    )

    return result.images[0].convert("RGB")


# ==================================================
# SAVE TO SUPABASE STORAGE AND DATABASE
# ==================================================

def save_avatar(image_bytes, filename, style, prompt):
    if supabase is None:
        raise RuntimeError(
            supabase_error or "Supabase connection is unavailable."
        )

    safe_filename = re.sub(
        r"[^A-Za-z0-9._-]",
        "_",
        filename,
    )

    storage_path = (
        datetime.now(timezone.utc).strftime("%Y/%m/%d")
        + "/"
        + uuid.uuid4().hex
        + "_"
        + safe_filename
    )

    # Upload the actual PNG image.
    supabase.storage.from_("avatars").upload(
        path=storage_path,
        file=image_bytes,
        file_options={
            "content-type": "image/png",
            "upsert": "false",
        },
    )

    public_result = (
        supabase.storage
        .from_("avatars")
        .get_public_url(storage_path)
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

    # Save the uploaded image's details.
    supabase.table("avatar_history").insert({
        "filename": safe_filename,
        "avatar_style": style,
        "prompt": prompt,
        "storage_path": storage_path,
        "image_url": image_url,
    }).execute()

    return image_url, storage_path


# ==================================================
# WEBSITE HEADER
# ==================================================

st.markdown("""
<div class="hero">
    <h1>🎨 Avatar Creator AI</h1>
    <p>Transform your photo into a stylized avatar using an
    open-source image-to-image model. No Hugging Face API token
    is used by this application.</p>
</div>
""", unsafe_allow_html=True)


# ==================================================
# SIDEBAR
# ==================================================

with st.sidebar:
    st.header("Avatar Studio")

    avatar_name = st.text_input(
        "Avatar name",
        value="My Avatar",
    )

    avatar_style = st.selectbox(
        "Avatar style",
        [
            "3D cartoon portrait",
            "Anime portrait",
            "Digital art portrait",
            "Cute cartoon character",
            "Professional illustrated portrait",
        ],
    )

    strength = st.slider(
        "Transformation strength",
        min_value=0.35,
        max_value=0.85,
        value=0.65,
        step=0.05,
        help=(
            "Higher values change the photo more, but may also "
            "change facial features."
        ),
    )

    steps = st.slider(
        "AI quality steps",
        min_value=10,
        max_value=30,
        value=20,
        step=5,
    )

    seed = st.number_input(
        "Variation seed",
        min_value=0,
        max_value=999999,
        value=42,
        step=1,
    )


# ==================================================
# UPLOAD AND GENERATION
# ==================================================

left, right = st.columns(2, gap="large")

with left:
    st.subheader("1. Upload your photo")

    uploaded_file = st.file_uploader(
        "Choose your original photo",
        type=["png", "jpg", "jpeg", "webp"],
    )

    prompt = st.text_area(
        "Describe your avatar",
        value=(
            "Transform this photo into a beautiful "
            "3D cartoon portrait, stylized character illustration, "
            "clean smooth shading, detailed eyes, attractive lighting, "
            "vibrant colors, high quality. Preserve the person's "
            "general hairstyle, skin tone, pose and recognizable "
            "facial features. Do not create a different person."
        ),
        height=150,
    )

    negative_prompt = st.text_input(
        "Avoid",
        value=(
            "blurry, low quality, distorted face, extra eyes, "
            "deformed features, duplicate person, text, watermark"
        ),
    )

    if uploaded_file is not None:
        try:
            original_image = Image.open(uploaded_file)
            original_image = ImageOps.exif_transpose(
                original_image
            ).convert("RGB")

            st.image(
                original_image,
                caption="Original photo",
                use_container_width=True,
            )

        except Exception:
            original_image = None
            st.error("Could not open this image.")
    else:
        original_image = None

    generate_clicked = st.button(
        "✨ Generate AI Avatar",
        type="primary",
        use_container_width=True,
    )

    if generate_clicked:
        if original_image is None:
            st.warning("Upload a photo first.")
        else:
            with st.spinner(
                "Loading the AI model and generating your avatar. "
                "The first run may take several minutes..."
            ):
                try:
                    # Add selected style to the prompt.
                    full_prompt = (
                        f"{avatar_style}, {prompt.strip()}"
                    )

                    avatar_image = generate_avatar(
                        original_image=original_image,
                        prompt=full_prompt,
                        strength=strength,
                        steps=steps,
                        seed=int(seed),
                    )

                    output = io.BytesIO()
                    avatar_image.save(output, format="PNG")

                    clean_name = re.sub(
                        r"[^A-Za-z0-9_-]",
                        "_",
                        avatar_name.strip(),
                    ) or "avatar"

                    st.session_state["generated_avatar_bytes"] = (
                        output.getvalue()
                    )
                    st.session_state["generated_avatar_filename"] = (
                        clean_name + ".png"
                    )
                    st.session_state["generated_avatar_style"] = (
                        avatar_style
                    )
                    st.session_state["generated_avatar_prompt"] = (
                        full_prompt
                    )

                    # A new generation needs a new save action.
                    st.session_state.pop("saved_avatar_bytes", None)
                    st.session_state.pop("saved_avatar_url", None)

                    st.success("Avatar generation completed!")

                except Exception as error:
                    st.error("AI avatar generation failed.")
                    st.code(str(error))


# ==================================================
# PREVIEW, DOWNLOAD, AND SAVE
# ==================================================

with right:
    st.subheader("2. Your generated avatar")

    avatar_bytes = st.session_state.get(
        "generated_avatar_bytes"
    )

    if avatar_bytes:
        st.image(
            avatar_bytes,
            caption="AI-generated avatar",
            use_container_width=True,
        )

        filename = st.session_state.get(
            "generated_avatar_filename",
            "avatar.png",
        )

        st.download_button(
            "⬇️ Download Avatar",
            data=avatar_bytes,
            file_name=filename,
            mime="image/png",
            use_container_width=True,
        )

        st.divider()
        st.subheader("3. Save to Supabase")

        if supabase is None:
            st.warning(
                "Supabase is not configured. Check your Secrets."
            )

        if st.button(
            "☁️ Save Avatar",
            type="primary",
            disabled=(supabase is None),
            use_container_width=True,
        ):
            if st.session_state.get(
                "saved_avatar_bytes"
            ) == avatar_bytes:
                st.info("This avatar has already been saved.")
            else:
                try:
                    with st.spinner(
                        "Uploading image and saving details..."
                    ):
                        image_url, storage_path = save_avatar(
                            image_bytes=avatar_bytes,
                            filename=filename,
                            style=st.session_state.get(
                                "generated_avatar_style",
                                avatar_style,
                            ),
                            prompt=st.session_state.get(
                                "generated_avatar_prompt",
                                prompt,
                            ),
                        )

                    st.session_state["saved_avatar_bytes"] = (
                        avatar_bytes
                    )
                    st.session_state["saved_avatar_url"] = image_url

                    st.success(
                        "Avatar image and details saved to Supabase!"
                    )
                    st.write("**Storage path**")
                    st.code(storage_path)

                    if image_url:
                        st.markdown(
                            f"[View saved avatar]({image_url})"
                        )

                except Exception as error:
                    st.error(
                        "Could not save the avatar. Check your "
                        "Supabase bucket, table and policies."
                    )
                    st.code(str(error))

    else:
        st.info(
            "Your generated avatar will appear here. "
            "Upload a photo and click Generate AI Avatar."
        )


# ==================================================
# BACKEND STATUS
# ==================================================

st.divider()

with st.expander("Backend status"):
    st.write(f"AI device: `{DEVICE}`")

    if supabase is not None:
        st.success("Supabase client configured")
    else:
        st.error("Supabase is not connected")
        st.caption(supabase_error or "Check your secrets.")

    st.caption(
        "The image-to-image model runs locally in the Python "
        "environment. No Hugging Face API token is required."
    )
