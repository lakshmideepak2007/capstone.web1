
import os
import html
import base64
import requests
import streamlit as st
import streamlit.components.v1 as components

# --------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------

st.set_page_config(
    page_title="Avatar Creator AI",
    page_icon="✦",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --------------------------------------------------
# HUGGING FACE CONFIGURATION
# --------------------------------------------------

DEFAULT_MODEL = "stabilityai/stable-diffusion-xl-base-1.0"

try:
    HF_TOKEN = str(st.secrets.get("HF_TOKEN", "")).strip()
    HF_MODEL = str(
        st.secrets.get("HF_MODEL", DEFAULT_MODEL)
    ).strip()
except Exception:
    HF_TOKEN = os.getenv("HF_TOKEN", "").strip()
    HF_MODEL = os.getenv("HF_MODEL", DEFAULT_MODEL).strip()

# --------------------------------------------------
# PAGE THEME
# --------------------------------------------------

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: linear-gradient(135deg, #f8f9ff, #eef2ff);
    color: #20243a;
}

.block-container {
    max-width: 1250px;
    padding-top: 1.8rem;
    padding-bottom: 3rem;
}

.hero {
    padding: 30px;
    border-radius: 24px;
    background: linear-gradient(120deg, #6d5dfc, #b15cff, #f19acb);
    color: white;
    margin-bottom: 24px;
    box-shadow: 0 12px 35px rgba(95, 75, 220, 0.18);
}

.hero h1 {
    font-size: clamp(30px, 5vw, 48px);
    font-weight: 800;
    margin-bottom: 8px;
}

.hero p {
    font-size: 16px;
    margin-bottom: 0;
    opacity: 0.96;
}

.panel {
    padding: 22px;
    background: white;
    border: 1px solid #e6e8f5;
    border-radius: 20px;
    box-shadow: 0 8px 25px rgba(45, 48, 90, 0.06);
}

.stButton > button {
    border-radius: 12px;
    min-height: 43px;
    font-weight: 600;
}

.stDownloadButton > button {
    border-radius: 12px;
    width: 100%;
    min-height: 43px;
    font-weight: 600;
}

div[data-testid="stSidebar"] {
    background: #ffffff;
}

.small-note {
    color: #6b7280;
    font-size: 13px;
}

</style>
""", unsafe_allow_html=True)

# --------------------------------------------------
# OPTIONS
# --------------------------------------------------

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
    "Chestnut": "#9a5336",
    "Blonde": "#e7c56c",
    "Platinum": "#eee8d6",
    "Red": "#b84436",
    "Pink": "#ed75b5",
    "Purple": "#8855d7",
    "Blue": "#437bd5",
    "Green": "#3e9b78",
    "White": "#eeeeee",
}

EYE_COLORS = {
    "Brown": "#68412c",
    "Dark brown": "#35251f",
    "Blue": "#4c91d8",
    "Green": "#4d9a68",
    "Hazel": "#a47a3f",
    "Grey": "#8b98a8",
    "Purple": "#8d63c7",
}

BACKGROUND_COLORS = {
    "Lavender": "#e9e3ff",
    "Sky blue": "#dff1ff",
    "Peach": "#ffe5d8",
    "Mint": "#dff8ec",
    "Pink": "#ffe2f0",
    "Cream": "#fff4d9",
    "Night": "#24243e",
    "White": "#ffffff",
}

OUTFIT_COLORS = {
    "Royal purple": "#6c50d9",
    "Ocean blue": "#2878bc",
    "Rose pink": "#d95d9d",
    "Emerald": "#26876b",
    "Sunset orange": "#e47a40",
    "Black": "#292938",
    "White": "#f5f5fa",
    "Red": "#d94855",
}

# --------------------------------------------------
# AVATAR SVG GENERATOR
# --------------------------------------------------

def create_avatar(settings):
    skin = SKIN_TONES[settings["skin"]]
    hair = HAIR_COLORS[settings["hair_color"]]
    eyes = EYE_COLORS[settings["eye_color"]]
    bg = BACKGROUND_COLORS[settings["background"]]
    outfit = OUTFIT_COLORS[settings["outfit"]]

    face_shape = settings["face_shape"]
    eye_shape = settings["eye_shape"]
    nose_style = settings["nose_style"]
    mouth_style = settings["mouth_style"]
    hair_style = settings["hair_style"]
    eyebrows = settings["eyebrows"]
    facial_hair = settings["facial_hair"]
    accessory = settings["accessory"]

    # Face outlines
    face_paths = {
        "Oval": "M100 48 C65 48 43 78 45 119 C47 163 69 190 100 190 C131 190 153 163 155 119 C157 78 135 48 100 48 Z",
        "Round": "M100 49 C62 49 42 78 43 117 C44 159 66 188 100 190 C134 188 156 159 157 117 C158 78 138 49 100 49 Z",
        "Square": "M57 57 Q100 38 143 57 L151 132 Q145 181 100 190 Q55 181 49 132 Z",
        "Heart": "M100 189 C83 174 46 145 45 105 C44 66 74 43 100 67 C126 43 156 66 155 105 C154 145 117 174 100 189 Z",
        "Long": "M100 39 C67 39 48 72 50 121 C52 166 70 193 100 198 C130 193 148 166 150 121 C152 72 133 39 100 39 Z",
    }
    face = face_paths[face_shape]

    # Hair at the back of the head
    hair_back = f'<path d="M43 111 C30 42 60 20 100 25 C144 20 170 56 157 112 L151 150 L49 150 Z" fill="{hair}"/>'

    # Hair at the front of the head
    hair_front_options = {
        "Short": f'<path d="M45 91 Q42 38 100 35 Q157 35 155 91 L143 77 Q128 60 107 62 Q75 57 55 84 Z" fill="{hair}"/>',
        "Long": f'<path d="M44 91 Q40 35 100 34 Q160 35 156 91 L165 174 L143 177 L144 91 Q130 63 104 63 Q74 59 56 87 L56 176 L35 174 Z" fill="{hair}"/>',
        "Curly": f'''
            <g fill="{hair}">
                <circle cx="55" cy="65" r="21"/>
                <circle cx="76" cy="45" r="22"/>
                <circle cx="101" cy="39" r="23"/>
                <circle cx="126" cy="45" r="22"/>
                <circle cx="146" cy="66" r="21"/>
                <path d="M43 76 Q100 39 157 76 L151 96 Q100 65 49 96 Z"/>
            </g>
        ''',
        "Wavy": f'<path d="M43 92 Q29 55 58 42 Q78 27 94 43 Q117 24 135 44 Q165 54 155 94 Q140 73 128 73 Q110 85 96 72 Q75 85 58 77 Z" fill="{hair}"/>',
        "Ponytail": f'''
            <path d="M47 91 Q38 35 100 35 Q160 35 153 91 L143 78 Q120 56 101 63 Q72 58 55 83 Z" fill="{hair}"/>
            <path d="M145 66 Q178 80 164 126 Q157 141 148 129 L151 83 Z" fill="{hair}"/>
        ''',
        "Bald": "",
        "Bob cut": f'<path d="M43 95 Q34 31 100 33 Q166 31 157 95 L157 148 L140 162 L142 91 Q126 66 101 64 Q74 64 57 91 L60 162 L43 148 Z" fill="{hair}"/>',
        "Bun": f'''
            <circle cx="101" cy="29" r="23" fill="{hair}"/>
            <path d="M44 91 Q41 37 100 37 Q159 37 156 91 L143 78 Q124 60 101 64 Q75 59 56 84 Z" fill="{hair}"/>
        ''',
    }

    hair_front = hair_front_options[hair_style]

    # Eyes
    if eye_shape == "Round":
        left_eye = '<ellipse cx="76" cy="112" rx="10" ry="11" fill="white"/><circle cx="76" cy="112" r="6" fill="EYE"/><circle cx="78" cy="109" r="2" fill="white"/>'
        right_eye = '<ellipse cx="124" cy="112" rx="10" ry="11" fill="white"/><circle cx="124" cy="112" r="6" fill="EYE"/><circle cx="126" cy="109" r="2" fill="white"/>'
    elif eye_shape == "Almond":
        left_eye = '<path d="M61 112 Q76 96 91 112 Q76 128 61 112 Z" fill="white"/><circle cx="76" cy="112" r="6" fill="EYE"/><circle cx="78" cy="109" r="2" fill="white"/>'
        right_eye = '<path d="M109 112 Q124 96 139 112 Q124 128 109 112 Z" fill="white"/><circle cx="124" cy="112" r="6" fill="EYE"/><circle cx="126" cy="109" r="2" fill="white"/>'
    elif eye_shape == "Sleepy":
        left_eye = '<path d="M62 112 Q76 102 90 112" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>'
        right_eye = '<path d="M110 112 Q124 102 138 112" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>'
    else:
        left_eye = '<path d="M62 112 Q76 100 90 112" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/><circle cx="76" cy="111" r="5" fill="EYE"/>'
        right_eye = '<path d="M110 112 Q124 100 138 112" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/><circle cx="124" cy="111" r="5" fill="EYE"/>'

    left_eye = left_eye.replace("EYE", eyes)
    right_eye = right_eye.replace("EYE", eyes)

    # Eyebrows
    brow_paths = {
        "Natural": (
            '<path d="M62 98 Q76 90 90 98" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>',
            '<path d="M110 98 Q124 90 138 98" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>'
        ),
        "Thick": (
            '<path d="M60 98 Q76 87 92 98 L90 102 Q76 94 62 102 Z" fill="#49332e"/>',
            '<path d="M108 98 Q124 87 140 98 L138 102 Q124 94 110 102 Z" fill="#49332e"/>'
        ),
        "Arched": (
            '<path d="M61 100 Q75 83 91 99" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>',
            '<path d="M109 99 Q125 83 139 100" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>'
        ),
        "Straight": (
            '<path d="M62 97 L90 97" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>',
            '<path d="M110 97 L138 97" stroke="#49332e" stroke-width="4" fill="none" stroke-linecap="round"/>'
        ),
    }
    left_brow, right_brow = brow_paths[eyebrows]

    # Nose
    nose_paths = {
        "Small": '<path d="M100 116 L95 137 Q100 141 105 137" stroke="#9c624a" stroke-width="2.5" fill="none" stroke-linecap="round"/>',
        "Button": '<path d="M100 118 L96 135 Q100 139 104 135 Q103 132 100 134" stroke="#9c624a" stroke-width="2.5" fill="none" stroke-linecap="round"/>',
        "Defined": '<path d="M100 114 L91 138 Q100 145 109 138" stroke="#9c624a" stroke-width="3" fill="none" stroke-linecap="round"/>',
        "Upturned": '<path d="M100 118 L95 136 Q100 133 105 136" stroke="#9c624a" stroke-width="2.5" fill="none" stroke-linecap="round"/>',
    }
    nose = nose_paths[nose_style]

    # Mouth expressions
    mouth_paths = {
        "Smile": '<path d="M81 151 Q100 169 119 151" stroke="#9a4f51" stroke-width="4" fill="none" stroke-linecap="round"/>',
        "Big smile": '<path d="M77 149 Q100 177 123 149 Q100 185 77 149 Z" fill="#9a4f51"/><path d="M83 154 Q100 162 117 154" stroke="white" stroke-width="4" fill="none"/>',
        "Neutral": '<path d="M84 156 L116 156" stroke="#9a4f51" stroke-width="4" fill="none" stroke-linecap="round"/>',
        "Surprised": '<ellipse cx="100" cy="157" rx="7" ry="9" fill="#9a4f51"/>',
        "Laughing": '<path d="M78 148 Q100 178 122 148 Q100 193 78 148 Z" fill="#873c48"/><path d="M84 153 Q100 160 116 153" stroke="white" stroke-width="5" fill="none"/>',
    }
    mouth = mouth_paths[mouth_style]

    # Facial hair
    facial_hair_svg = ""
    if facial_hair == "Mustache":
        facial_hair_svg = '<path d="M79 143 Q88 137 99 144 Q110 137 121 143 Q113 155 100 148 Q87 155 79 143 Z" fill="#49332e"/>'
    elif facial_hair == "Beard":
        facial_hair_svg = '<path d="M55 130 Q60 169 100 185 Q140 169 145 130 L136 159 Q122 178 100 181 Q78 178 64 159 Z" fill="#49332e"/>'
    elif facial_hair == "Goatee":
        facial_hair_svg = '<path d="M88 161 Q100 170 112 161 L109 177 Q100 186 91 177 Z" fill="#49332e"/>'
    elif facial_hair == "Short beard":
        facial_hair_svg = '<path d="M57 137 Q64 174 100 183 Q136 174 143 137 L135 160 Q120 176 100 178 Q80 176 65 160 Z" fill="#49332e"/>'

    # Accessories
    accessory_svg = ""
    if accessory == "Glasses":
        accessory_svg = '''
            <g fill="none" stroke="#343247" stroke-width="4">
                <rect x="58" y="101" width="35" height="27" rx="9"/>
                <rect x="107" y="101" width="35" height="27" rx="9"/>
                <path d="M93 112 L107 112"/>
            </g>
        '''
    elif accessory == "Sunglasses":
        accessory_svg = '''
            <g fill="#28263b" stroke="#28263b" stroke-width="3">
                <rect x="58" y="101" width="35" height="26" rx="8"/>
                <rect x="107" y="101" width="35" height="26" rx="8"/>
                <path d="M93 112 L107 112"/>
            </g>
        '''
    elif accessory == "Earrings":
        accessory_svg = '''
            <g fill="#e6b84e" stroke="#e6b84e" stroke-width="3">
                <circle cx="46" cy="135" r="4"/>
                <circle cx="154" cy="135" r="4"/>
            </g>
        '''
    elif accessory == "Headphones":
        accessory_svg = '''
            <path d="M42 104 A58 58 0 0 1 158 104" fill="none" stroke="#48445d" stroke-width="9"/>
            <rect x="36" y="99" width="15" height="31" rx="6" fill="#48445d"/>
            <rect x="149" y="99" width="15" height="31" rx="6" fill="#48445d"/>
        '''

    # Optional freckles and blush
    freckles_svg = ""
    if settings["freckles"]:
        freckles_svg = """
        <g fill="#a76d51">
            <circle cx="66" cy="133" r="1.8"/>
            <circle cx="72" cy="137" r="1.8"/>
            <circle cx="78" cy="132" r="1.8"/>
            <circle cx="122" cy="132" r="1.8"/>
            <circle cx="128" cy="137" r="1.8"/>
            <circle cx="134" cy="133" r="1.8"/>
        </g>
        """

    blush_svg = ""
    if settings["blush"]:
        blush_svg = """
        <g fill="#f28a99" opacity="0.35">
            <ellipse cx="67" cy="140" rx="12" ry="6"/>
            <ellipse cx="133" cy="140" rx="12" ry="6"/>
        </g>
        """

    # Outfit
    outfit_svg = f"""
        <path d="M58 185 Q100 167 142 185 L170 225 L30 225 Z" fill="{outfit}"/>
        <path d="M84 180 L100 202 L116 180" fill="#ffffff" opacity="0.9"/>
    """

    # Optional facial hair overlays the chin area.
    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg"
         width="400" height="440" viewBox="0 0 200 220">
        <defs>
            <clipPath id="canvasClip">
                <rect width="200" height="220" rx="20"/>
            </clipPath>
        </defs>

        <g clip-path="url(#canvasClip)">
            <rect width="200" height="220" fill="{bg}"/>

            <circle cx="25" cy="30" r="14" fill="#ffffff" opacity=".3"/>
            <circle cx="174" cy="48" r="20" fill="#ffffff" opacity=".25"/>
            <circle cx="166" cy="187" r="10" fill="#ffffff" opacity=".35"/>

            {outfit_svg}

            <!-- Hair behind the head -->
            {hair_back}

            <!-- Ears -->
            <ellipse cx="47" cy="122" rx="10" ry="15" fill="{skin}"/>
            <ellipse cx="153" cy="122" rx="10" ry="15" fill="{skin}"/>

            <!-- Face -->
            <path d="{face}" fill="{skin}"/>

            <!-- Neck -->
            <path d="M86 173 L86 190 L114 190 L114 173" fill="{skin}"/>

            <!-- Eyebrows -->
            {left_brow}
            {right_brow}

            <!-- Eyes -->
            {left_eye}
            {right_eye}

            <!-- Nose -->
            {nose}

            <!-- Cheeks -->
            {blush_svg}
            {freckles_svg}

            <!-- Mouth -->
            {mouth}

            <!-- Facial hair -->
            {facial_hair_svg}

            <!-- Front hair -->
            {hair_front}

            <!-- Accessories -->
            {accessory_svg}
        </g>
    </svg>
    """

    return svg


# --------------------------------------------------
# SESSION STATE
# --------------------------------------------------

if "generated_ai_image" not in st.session_state:
    st.session_state.generated_ai_image = None

if "last_prompt" not in st.session_state:
    st.session_state.last_prompt = ""


# --------------------------------------------------
# HEADER
# --------------------------------------------------

st.markdown("""
<div class="hero">
    <h1>✦ Avatar Creator AI</h1>
    <p>Create your own digital identity. Customize your face, hair,
    eyes, expression, accessories, and style.</p>
</div>
""", unsafe_allow_html=True)

# --------------------------------------------------
# SIDEBAR CONFIGURATION
# --------------------------------------------------

st.sidebar.title("🎨 Avatar Studio")
st.sidebar.caption("Customize every detail of your avatar.")

st.sidebar.subheader("Quick presets")

preset = st.sidebar.selectbox(
    "Choose a starting style",
    [
        "Custom",
        "Professional",
        "Cute",
        "Creative",
        "Dreamy",
        "Gamer"
    ]
)

PRESETS = {
    "Professional": {
        "face_shape": "Oval",
        "skin": "Medium",
        "hair_style": "Short",
        "hair_color": "Black",
        "eye_shape": "Almond",
        "eye_color": "Brown",
        "eyebrows": "Natural",
        "nose_style": "Small",
        "mouth_style": "Smile",
        "facial_hair": "None",
        "accessory": "Glasses",
        "background": "Sky blue",
        "outfit": "Royal purple",
        "freckles": False,
        "blush": False,
    },
    "Cute": {
        "face_shape": "Round",
        "skin": "Fair",
        "hair_style": "Bob cut",
        "hair_color": "Brown",
        "eye_shape": "Round",
        "eye_color": "Brown",
        "eyebrows": "Natural",
        "nose_style": "Button",
        "mouth_style": "Big smile",
        "facial_hair": "None",
        "accessory": "Earrings",
        "background": "Pink",
        "outfit": "Rose pink",
        "freckles": True,
        "blush": True,
    },
    "Creative": {
        "face_shape": "Heart",
        "skin": "Light",
        "hair_style": "Curly",
        "hair_color": "Purple",
        "eye_shape": "Almond",
        "eye_color": "Green",
        "eyebrows": "Arched",
        "nose_style": "Small",
        "mouth_style": "Smile",
        "facial_hair": "None",
        "accessory": "Headphones",
        "background": "Lavender",
        "outfit": "Emerald",
        "freckles": True,
        "blush": True,
    },
    "Dreamy": {
        "face_shape": "Oval",
        "skin": "Porcelain",
        "hair_style": "Long",
        "hair_color": "Pink",
        "eye_shape": "Round",
        "eye_color": "Blue",
        "eyebrows": "Arched",
        "nose_style": "Upturned",
        "mouth_style": "Smile",
        "facial_hair": "None",
        "accessory": "Earrings",
        "background": "Peach",
        "outfit": "Royal purple",
        "freckles": False,
        "blush": True,
    },
    "Gamer": {
        "face_shape": "Square",
        "skin": "Tan",
        "hair_style": "Wavy",
        "hair_color": "Black",
        "eye_shape": "Almond",
        "eye_color": "Blue",
        "eyebrows": "Thick",
        "nose_style": "Defined",
        "mouth_style": "Neutral",
        "facial_hair": "Short beard",
        "accessory": "Headphones",
        "background": "Night",
        "outfit": "Ocean blue",
        "freckles": False,
        "blush": False,
    },
}

# Select preset defaults only when a preset is selected.
defaults = PRESETS.get(preset, PRESETS["Professional"])

st.sidebar.divider()
st.sidebar.subheader("1. Face")

face_shape = st.sidebar.selectbox(
    "Face shape",
    ["Oval", "Round", "Square", "Heart", "Long"],
    index=["Oval", "Round", "Square", "Heart", "Long"].index(
        defaults["face_shape"]
    )
)

skin = st.sidebar.selectbox(
    "Skin tone",
    list(SKIN_TONES.keys()),
    index=list(SKIN_TONES.keys()).index(defaults["skin"])
)

st.sidebar.subheader("2. Hair")

hair_style = st.sidebar.selectbox(
    "Hairstyle",
    ["Short", "Long", "Curly", "Wavy", "Ponytail", "Bald", "Bob cut", "Bun"],
    index=[
        "Short", "Long", "Curly", "Wavy", "Ponytail",
        "Bald", "Bob cut", "Bun"
    ].index(defaults["hair_style"])
)

hair_color = st.sidebar.selectbox(
    "Hair color",
    list(HAIR_COLORS.keys()),
    index=list(HAIR_COLORS.keys()).index(defaults["hair_color"])
)

st.sidebar.subheader("3. Eyes and eyebrows")

eye_shape = st.sidebar.selectbox(
    "Eye shape",
    ["Round", "Almond", "Sleepy", "Soft"],
    index=["Round", "Almond", "Sleepy", "Soft"].index(
        defaults["eye_shape"]
    )
)

eye_color = st.sidebar.selectbox(
    "Eye color",
    list(EYE_COLORS.keys()),
    index=list(EYE_COLORS.keys()).index(defaults["eye_color"])
)

eyebrows = st.sidebar.selectbox(
    "Eyebrow style",
    ["Natural", "Thick", "Arched", "Straight"],
    index=["Natural", "Thick", "Arched", "Straight"].index(
        defaults["eyebrows"]
    )
)

st.sidebar.subheader("4. Nose and expression")

nose_style = st.sidebar.selectbox(
    "Nose style",
    ["Small", "Button", "Defined", "Upturned"],
    index=["Small", "Button", "Defined", "Upturned"].index(
        defaults["nose_style"]
    )
)

mouth_style = st.sidebar.selectbox(
    "Expression",
    ["Smile", "Big smile", "Neutral", "Surprised", "Laughing"],
    index=[
        "Smile", "Big smile", "Neutral", "Surprised", "Laughing"
    ].index(defaults["mouth_style"])
)

st.sidebar.subheader("5. Extra features")

facial_hair = st.sidebar.selectbox(
    "Facial hair",
    ["None", "Mustache", "Beard", "Goatee", "Short beard"],
    index=[
        "None", "Mustache", "Beard", "Goatee", "Short beard"
    ].index(defaults["facial_hair"])
)

accessory = st.sidebar.selectbox(
    "Accessories",
    ["None", "Glasses", "Sunglasses", "Earrings", "Headphones"],
    index=[
        "None", "Glasses", "Sunglasses", "Earrings", "Headphones"
    ].index(defaults["accessory"])
)

freckles = st.sidebar.checkbox(
    "Add freckles",
    value=defaults["freckles"]
)

blush = st.sidebar.checkbox(
    "Add cheek blush",
    value=defaults["blush"]
)

st.sidebar.subheader("6. Colors")

background = st.sidebar.selectbox(
    "Background color",
    list(BACKGROUND_COLORS.keys()),
    index=list(BACKGROUND_COLORS.keys()).index(defaults["background"])
)

outfit = st.sidebar.selectbox(
    "Outfit color",
    list(OUTFIT_COLORS.keys()),
    index=list(OUTFIT_COLORS.keys()).index(defaults["outfit"])
)

# --------------------------------------------------
# BUILD AVATAR
# --------------------------------------------------

settings = {
    "face_shape": face_shape,
    "skin": skin,
    "hair_style": hair_style,
    "hair_color": hair_color,
    "eye_shape": eye_shape,
    "eye_color": eye_color,
    "eyebrows": eyebrows,
    "nose_style": nose_style,
    "mouth_style": mouth_style,
    "facial_hair": facial_hair,
    "accessory": accessory,
    "freckles": freckles,
    "blush": blush,
    "background": background,
    "outfit": outfit,
}

avatar_svg = create_avatar(settings)

# --------------------------------------------------
# MAIN LAYOUT
# --------------------------------------------------

preview_col, details_col = st.columns([1.15, 1])

with preview_col:
    st.markdown("### Your avatar")

    st.markdown('<div class="panel">', unsafe_allow_html=True)

    components.html(
        avatar_svg,
        height=450,
        scrolling=False
    )

    st.markdown("</div>", unsafe_allow_html=True)

    st.download_button(
        "⬇️ Download avatar as SVG",
        data=avatar_svg.encode("utf-8"),
        file_name="my_avatar.svg",
        mime="image/svg+xml",
        use_container_width=True
    )

    st.caption(
        "SVG is a scalable image format. You can enlarge it without "
        "losing sharpness."
    )

with details_col:
    st.markdown("### Your design")

    st.markdown('<div class="panel">', unsafe_allow_html=True)

    st.write("Your avatar settings")

    st.write(f"**Face:** {face_shape}")
    st.write(f"**Skin tone:** {skin}")
    st.write(f"**Hairstyle:** {hair_style}")
    st.write(f"**Hair color:** {hair_color}")
    st.write(f"**Eyes:** {eye_shape}, {eye_color}")
    st.write(f"**Eyebrows:** {eyebrows}")
    st.write(f"**Nose:** {nose_style}")
    st.write(f"**Expression:** {mouth_style}")
    st.write(f"**Facial hair:** {facial_hair}")
    st.write(f"**Accessory:** {accessory}")
    st.write(f"**Outfit:** {outfit}")
    st.write(f"**Background:** {background}")

    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("### ✨ Generate an AI image")
    st.caption(
        "Optional: use Hugging Face to generate a more realistic "
        "AI-created image based on your avatar description."
    )

    extra_prompt = st.text_area(
        "Describe your preferred appearance",
        placeholder=(
            "Example: friendly digital portrait, soft studio lighting, "
            "modern profile picture, clean background"
        ),
        height=90
    )

    generate_ai = st.button(
        "✨ Generate with Hugging Face AI",
        type="primary",
        use_container_width=True
    )

    if generate_ai:
        if not HF_TOKEN:
            st.warning(
                "Hugging Face token is missing. Add HF_TOKEN to "
                "Streamlit Cloud Secrets to enable AI image generation. "
                "Your customizable SVG avatar still works."
            )
        else:
            prompt = (
                f"Create a polished digital avatar portrait. "
                f"Face shape: {face_shape}. "
                f"Skin tone: {skin}. "
                f"Hairstyle: {hair_style}. "
                f"Hair color: {hair_color}. "
                f"Eye shape: {eye_shape}. "
                f"Eye color: {eye_color}. "
                f"Eyebrows: {eyebrows}. "
                f"Nose: {nose_style}. "
                f"Expression: {mouth_style}. "
                f"Facial hair: {facial_hair}. "
                f"Accessory: {accessory}. "
                f"Outfit color: {outfit}. "
                f"Background color: {background}. "
                f"Freckles: {freckles}. "
                f"Blush: {blush}. "
                f"{extra_prompt}. "
                f"Centered portrait, attractive composition, high quality."
            )

            with st.spinner("Requesting an image from Hugging Face..."):
                try:
                    endpoint = (
                        "https://router.huggingface.co/hf-inference/models/"
                        + HF_MODEL
                    )

                    response = requests.post(
                        endpoint,
                        headers={
                            "Authorization": f"Bearer {HF_TOKEN}",
                            "Content-Type": "application/json",
                        },
                        json={
                            "inputs": prompt,
                            "parameters": {
                                "num_inference_steps": 25,
                                "guidance_scale": 7.0,
                            },
                        },
                        timeout=180,
                    )

                    content_type = response.headers.get(
                        "content-type", ""
                    ).lower()

                    if response.status_code == 200 and (
                        content_type.startswith("image/")
                        or response.content[:4] == b"\x89PNG"
                        or response.content[:3] == b"\xff\xd8\xff"
                    ):
                        st.session_state.generated_ai_image = response.content
                        st.session_state.last_prompt = prompt
                        st.success("AI image generated successfully!")

                    elif response.status_code == 503:
                        st.warning(
                            "The model is loading or temporarily unavailable. "
                            "Please wait a little and try again."
                        )

                    else:
                        try:
                            error_info = response.json()
                        except Exception:
                            error_info = response.text[:1000]

                        st.error(
                            f"AI image request failed "
                            f"(HTTP {response.status_code})."
                        )
                        st.code(str(error_info)[:1500])

                except requests.exceptions.Timeout:
                    st.error(
                        "The image-generation request timed out. "
                        "Try again later."
                    )

                except requests.exceptions.RequestException as exc:
                    st.error(f"Network error: {exc}")

                except Exception as exc:
                    st.error(f"Unexpected error: {exc}")

    if st.session_state.generated_ai_image:
        st.markdown("### Your generated AI image")

        st.image(
            st.session_state.generated_ai_image,
            use_container_width=True
        )

        st.download_button(
            "⬇️ Download AI image",
            data=st.session_state.generated_ai_image,
            file_name="ai_avatar.png",
            mime="image/png",
            use_container_width=True
        )

# --------------------------------------------------
# FOOTER
# --------------------------------------------------

st.divider()

st.markdown(
    """
    <div style="text-align:center; padding:10px; color:#77778d;">
        <b>Avatar Creator AI</b><br>
        Create • Customize • Imagine
    </div>
    """,
    unsafe_allow_html=True
)
