
import io
import os
import re
import uuid
import statistics
from datetime import datetime, timezone

import streamlit as st
import torch
from PIL import Image, ImageOps
from diffusers import StableDiffusionImg2ImgPipeline
from supabase import create_client


# =========================================================
# PAGE CONFIGURATION
# =========================================================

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


# =========================================================
# AI SETTINGS
# =========================================================

MODEL_ID = "stable-diffusion-v1-5/stable-diffusion-v1-5"
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"

if DEVICE == "cpu":
    torch.set_num_threads(min(4, os.cpu_count() or 2))


# =========================================================
# SUPABASE CONNECTION
# =========================================================

def read_secret(name):
    try:
        value = st.secrets.get(name, "")
        if value:
            return str(value).strip()
    except Exception:
        pass

    return os.getenv(name, "").strip()


@st.cache_resource
def connect_supabase(url, key):
    return create_client(url, key)


supabase = None
supabase_error = None

try:
    supabase_url = read_secret("SUPABASE_URL")
    supabase_key = read_secret("SUPABASE_KEY")

    if supabase_url and supabase_key:
        supabase = connect_supabase(
            supabase_url,
            supabase_key,
        )
    else:
        supabase_error = (
            "Add SUPABASE_URL and SUPABASE_KEY "
            "to Streamlit Secrets."
        )

except Exception as error:
    supabase_error = str(error)


# =========================================================
# LOAD AI MODEL
# =========================================================

@st.cache_resource(show_spinner=False)
def load_ai_model():
    dtype = (
        torch.float16
        if DEVICE == "cuda"
        else torch.float32
    )

    pipeline = StableDiffusionImg2ImgPipeline.from_pretrained(
        MODEL_ID,
        torch_dtype=dtype,
    )

    pipeline = pipeline.to(DEVICE)
    pipeline.enable_attention_slicing()

    return pipeline


# =========================================================
# GENERATE AVATAR
# =========================================================

def generate_avatar(
    original_image,
    prompt,
    negative_prompt,
    strength,
    steps,
    seed,
):
    pipeline = load_ai_model()

    # Correct image orientation and color mode.
    image = ImageOps.exif_transpose(
        original_image
    ).convert("RGB")

    # Resize while preserving the original aspect ratio.
    image.thumbnail((256, 256), Image.Resampling.LANCZOS)

    # Stable Diffusion works with dimensions divisible by 8.
    width = max(256, (image.width // 8) * 8)
    height = max(256, (image.height // 8) * 8)

    image = image.resize(
        (width, height),
        Image.Resampling.LANCZOS,
    )

    generator = torch.Generator(
        device=DEVICE
    ).manual_seed(int(seed))

    full_negative_prompt = (
        negative_prompt
        + ", black image, completely black image, "
          "blank image, empty image, dark output, "
          "low brightness, blurry, distorted face"
    )

    with torch.inference_mode():
        result = pipeline(
            prompt=prompt,
            negative_prompt=full_negative_prompt,
            image=image,
            strength=float(strength),
            guidance_scale=7.0,
            num_inference_steps=max(5, int(steps)),
            generator=generator,
        )

    # Get the generated image.
    avatar = result.images[0].convert("RGB")

    # Check for nearly black output.
    brightness = statistics.mean(
        avatar.convert("L").getdata()
    )

    if brightness < 5:
        raise RuntimeError(
            "The AI model returned a nearly black image. "
            "Try another photo or restart the application. "
            "The black result has not been saved."
        )

    return avatar


# =========================================================
# SAVE AVATAR TO SUPABASE
# =========================================================

def save_avatar(image_bytes, filename, style, prompt):
    if supabase is None:
        raise RuntimeError(
            supabase_error or "Supabase is not configured."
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
        public_data = getattr(
            public_result,
            "data",
            public_result,
        )

        if isinstance(public_data, dict):
            image_url = (
                public_data.get("publicUrl")
                or public_data.get("publicURL")
                or ""
            )
        else:
            image_url = str(public_data)

    record = {
        "filename": safe_filename,
        "avatar_style": style,
        "prompt": prompt,
        "storage_path": storage_path,
        "image_url": image_url,
    }

    try:
        supabase.table("avatar_history").insert(
            record
        ).execute()

    except Exception as error:
        error_text = str(error).lower()

        if (
            "image_url" in error_text
            and (
                "column" in error_text
                or "schema cache" in error_text
                or "pgrst204" in error_text
            )
        ):
            record.pop("image_url", None)

            supabase.table("avatar_history").insert(
                record
            ).execute()

        else:
            raise

    return image_url, storage_path


# =========================================================
# HEADER
# =========================================================

st.markdown("""
<div class="hero">
    <h1>🎨 Avatar Creator AI</h1>
    <p>Transform your photo into a stylized avatar using AI.</p>
    <p>Create cartoon, anime, digital art, and professional portraits.</p>
</div>
""", unsafe_allow_html=True)


# =========================================================
# SIDEBAR SETTINGS
# =========================================================

with st.sidebar:
    st.header("🎨 Avatar Studio")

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
        min_value=0.45,
        max_value=0.85,
        value=0.70,
        step=0.05,
        help="Higher values change the input photo more.",
    )

    steps = st.slider(
        "AI generation steps",
        min_value=5,
        max_value=10,
        value=5,
        step=1,
        help="More steps may improve quality but take longer.",
    )

    seed = st.number_input(
        "Variation seed",
        min_value=0,
        max_value=999999,
        value=42,
        step=1,
    )

    st.caption(f"AI device: {DEVICE.upper()}")


# =========================================================
# UPLOAD AND GENERATION
# =========================================================

left, right = st.columns(2, gap="large")

with left:
    st.subheader("1. Upload your photo")

    uploaded_file = st.file_uploader(
        "Choose your photo",
        type=["png", "jpg", "jpeg", "webp"],
        key="avatar_upload",
    )

    prompt = st.text_area(
        "Describe your avatar",
        value=(
            "Transform the input photo into a beautiful "
            "stylized cartoon portrait. Preserve the person's "
            "general hairstyle, skin tone, pose and recognizable "
            "facial features. Create a colorful, polished "
            "digital illustration with expressive eyes, "
            "smooth shading, detailed hair, attractive lighting "
            "and a clean background. The result must be a "
            "new illustrated avatar, not the original photograph."
        ),
        height=160,
    )

    negative_prompt = st.text_input(
        "Avoid",
        value=(
            "blurry, distorted face, deformed features, "
            "extra eyes, duplicate person, watermark, text, "
            "black output, empty canvas"
        ),
    )

    original_image = None

    if uploaded_file is not None:
        try:
            original_image = Image.open(
                uploaded_file
            )

            original_image = ImageOps.exif_transpose(
                original_image
            ).convert("RGB")

            st.image(
                original_image,
                caption="Original photo",
                use_container_width=True,
            )

        except Exception:
            st.error("Could not open this image.")
            original_image = None

    generate_clicked = st.button(
        "✨ Generate AI Avatar",
        type="primary",
        use_container_width=True,
    )

    if generate_clicked:
        if original_image is None:
            st.warning("Please upload a valid photo first.")

        elif not prompt.strip():
            st.warning("Please enter an avatar description.")

        else:
            try:
                full_prompt = (
                    f"{avatar_style}, {prompt.strip()}"
                )

                with st.spinner(
                    "Generating your avatar. "
                    "The first run may take several minutes..."
                ):
                    avatar_image = generate_avatar(
                        original_image=original_image,
                        prompt=full_prompt,
                        negative_prompt=negative_prompt,
                        strength=strength,
                        steps=int(steps),
                        seed=int(seed),
                    )

                output = io.BytesIO()
                avatar_image.save(output, format="PNG")
                avatar_bytes = output.getvalue()

                clean_name = re.sub(
                    r"[^A-Za-z0-9_-]",
                    "_",
                    avatar_name.strip(),
                ) or "avatar"

                st.session_state[
                    "generated_avatar_bytes"
                ] = avatar_bytes

                st.session_state[
                    "generated_avatar_filename"
                ] = clean_name + ".png"

                st.session_state[
                    "generated_avatar_style"
                ] = avatar_style

                st.session_state[
                    "generated_avatar_prompt"
                ] = full_prompt

                for key in (
                    "saved_avatar_bytes",
                    "saved_avatar_url",
                    "saved_avatar_path",
                ):
                    st.session_state.pop(key, None)

                st.success(
                    "AI avatar generated successfully!"
                )

            except Exception as error:
                st.error(
                    "Avatar generation failed. "
                    "Check the details below."
                )
                st.code(str(error))


# =========================================================
# PREVIEW, DOWNLOAD AND SAVE
# =========================================================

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
                "Supabase is not configured. "
                "You can still download your avatar."
            )

        save_clicked = st.button(
            "☁️ Save Avatar",
            type="primary",
            disabled=(supabase is None),
            use_container_width=True,
        )

        if save_clicked:
            if (
                st.session_state.get("saved_avatar_bytes")
                == avatar_bytes
            ):
                st.info("This avatar has already been saved.")

            else:
                try:
                    with st.spinner(
                        "Uploading avatar and saving details..."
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

                    st.session_state[
                        "saved_avatar_bytes"
                    ] = avatar_bytes

                    st.session_state[
                        "saved_avatar_url"
                    ] = image_url

                    st.session_state[
                        "saved_avatar_path"
                    ] = storage_path

                    st.success(
                        "Avatar and details saved!"
                    )

                except Exception as error:
                    st.error(
                        "Could not save to Supabase. "
                        "Check the bucket, table columns "
                        "and access policies."
                    )
                    st.code(str(error))

        saved_path = st.session_state.get(
            "saved_avatar_path"
        )

        if saved_path:
            st.write("**Supabase storage path**")
            st.code(saved_path)

            saved_url = st.session_state.get(
                "saved_avatar_url",
                "",
            )

            if saved_url:
                st.markdown(
                    f"[View saved avatar]({saved_url})"
                )

    else:
        st.info(
            "Your generated avatar will appear here. "
            "Upload a photo and click Generate AI Avatar."
        )


# =========================================================
# BACKEND STATUS
# =========================================================

st.divider()

with st.expander("Backend status"):
    st.write(f"AI device: `{DEVICE}`")

    if supabase is not None:
        st.success("Supabase client configured")
    else:
        st.warning("Supabase is not connected")
        st.caption(
            supabase_error or "Check your Streamlit Secrets."
        )

    st.caption(
        "Model: Stable Diffusion image-to-image. "
        "No Hugging Face API token is configured. "
        "The public model must still be downloadable."
    )
