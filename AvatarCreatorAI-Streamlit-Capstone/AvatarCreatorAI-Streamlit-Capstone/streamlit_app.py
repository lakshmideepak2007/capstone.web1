import io
import re
import uuid
import html
from datetime import datetime, timezone

import streamlit as st
from PIL import Image, ImageDraw, ImageOps, ImageFilter
from supabase import create_client

st.set_page_config(
    page_title="Avatar Creator AI",
    page_icon="✦",
    layout="wide"
)

st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #f5f3ff, #eff6ff);
}
.block-container {
    max-width: 1100px;
    padding-top: 2rem;
}
h1, h2, h3 {
    color: #4338ca;
}
</style>
""", unsafe_allow_html=True)


# ---------------- SUPABASE ----------------

@st.cache_resource
def get_supabase():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


try:
    supabase = get_supabase()
    supabase_connected = True
except Exception as e:
    supabase = None
    supabase_connected = False
    connection_error = str(e)


# ---------------- AVATAR CREATOR ----------------

def create_avatar(photo, style, background, cartoon_strength):
    image = ImageOps.exif_transpose(photo).convert("RGB")
    image.thumbnail((700, 700))

    # Apply a cartoon-like effect locally; no external API required.
    image = ImageOps.posterize(image, 4)
    image = ImageOps.autocontrast(image)
    image = image.filter(
        ImageFilter.ModeFilter(size=3)
    )
    image = image.filter(
        ImageFilter.SMOOTH_MORE
    )

    if style == "Soft Cartoon":
        image = image.filter(ImageFilter.GaussianBlur(0.5))
    elif style == "Bold Cartoon":
        image = image.filter(ImageFilter.EDGE_ENHANCE_MORE)

    canvas = Image.new("RGB", (700, 760), background)
    image.thumbnail((600, 620))

    x = (700 - image.width) // 2
    y = 35 + (620 - image.height) // 2

    # Rounded portrait mask
    mask = Image.new("L", image.size, 0)
    mask_draw = ImageDraw.Draw(mask)
    mask_draw.rounded_rectangle(
        (0, 0, image.width - 1, image.height - 1),
        radius=35,
        fill=255
    )

    canvas.paste(image, (x, y), mask)

    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle(
        (x, y, x + image.width - 1, y + image.height - 1),
        radius=35,
        outline="#ffffff",
        width=8
    )

    return canvas


# ---------------- HEADER ----------------

st.title("✦ Avatar Creator")
st.write(
    "Create a cartoon-style avatar from your photo, "
    "download it, or save it to your Supabase cloud database."
)

with st.sidebar:
    st.header("🎨 Customize")
    avatar_name = st.text_input("Avatar name", "My Avatar")
    avatar_style = st.selectbox(
        "Avatar style",
        ["Soft Cartoon", "Bold Cartoon", "Classic Cartoon"]
    )
    background = st.color_picker(
        "Background color",
        "#DDE7FF"
    )

st.subheader("1. Upload your photo")

uploaded_file = st.file_uploader(
    "Choose a JPG, JPEG, or PNG image",
    type=["jpg", "jpeg", "png"]
)

if uploaded_file:
    original = Image.open(uploaded_file)
    st.image(
        original,
        caption="Original photo",
        width=350
    )

    st.subheader("2. Create your avatar")

    if st.button("✨ Create Cartoon Avatar", type="primary"):
        with st.spinner("Creating your avatar..."):
            avatar = create_avatar(
                original,
                avatar_style,
                background,
                50
            )

            buffer = io.BytesIO()
            avatar.save(buffer, format="PNG")
            avatar_bytes = buffer.getvalue()

            st.session_state["avatar_bytes"] = avatar_bytes
            st.session_state["avatar_filename"] = (
                re.sub(r"[^A-Za-z0-9_-]", "_", avatar_name).strip("_")
                or "avatar"
            ) + ".png"
            st.session_state["avatar_style_value"] = avatar_style
            st.session_state["avatar_name_value"] = avatar_name

    if st.session_state.get("avatar_bytes"):
        avatar_bytes = st.session_state["avatar_bytes"]
        filename = st.session_state["avatar_filename"]

        st.subheader("3. Your avatar")
        st.image(avatar_bytes, width=420)

        st.download_button(
            "⬇️ Download Avatar",
            data=avatar_bytes,
            file_name=filename,
            mime="image/png",
            use_container_width=True
        )

        st.subheader("4. Save to Supabase")

        if not supabase_connected:
            st.error(
                "Supabase is not connected. Check SUPABASE_URL "
                "and SUPABASE_KEY in Streamlit Cloud Secrets."
            )

        if st.button(
            "☁️ Save Avatar",
            type="primary",
            disabled=not supabase_connected,
            use_container_width=True
        ):
            if st.session_state.get("saved_avatar_bytes") == avatar_bytes:
                st.info("This avatar has already been saved in this session.")
            else:
                storage_path = (
                    datetime.now(timezone.utc).strftime("%Y/%m/%d")
                    + "/"
                    + uuid.uuid4().hex
                    + "_"
                    + filename
                )

                try:
                    supabase.storage.from_("avatars").upload(
                        path=storage_path,
                        file=avatar_bytes,
                        file_options={
                            "content-type": "image/png",
                            "upsert": "false"
                        }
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

                    supabase.table("avatar_history").insert({
                        "filename": filename,
                        "avatar_style": st.session_state.get(
                            "avatar_style_value", "Cartoon"
                        ),
                        "prompt": (
                            "Token-free local cartoon transformation"
                        ),
                        "storage_path": storage_path,
                        "image_url": image_url
                    }).execute()

                    st.session_state["saved_avatar_bytes"] = avatar_bytes

                    st.success("Avatar saved successfully!")
                    st.write("**Storage path:**")
                    st.code(storage_path)

                    if image_url:
                        st.markdown(f"[View saved avatar]({image_url})")

                except Exception as e:
                    st.error("Could not save avatar to Supabase.")
                    st.code(str(e))

else:
    st.info("Upload a photo to start creating your avatar.")

with st.expander("Backend connection status"):
    if supabase_connected:
        st.success("Supabase connected")
    else:
        st.error("Supabase connection failed")
        st.caption(connection_error)
