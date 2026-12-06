import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="Tzaim AI", page_icon="🎓", layout="centered")

# --- MUONEKANO MPYA KAMA KWENYE PICHA ---
st.markdown("""
<style>
.main { background-color: #FFFFFF; }
h1 { text-align: center; color: #0077B6; font-size: 48px !important; }
h3 { text-align: center; color: #333; }
div[data-testid="stChatMessage"]:nth-child(odd) { background-color: #FFE8CC; border-radius: 15px; }
div[data-testid="stChatMessage"]:nth-child(even) { background-color: #D6F0FF; border-radius: 15px; }
</style>
""", unsafe_allow_html=True)

st.markdown("<h1>Tzaim <span style='color:#FF8C00'>AI</span> 🎓</h1>", unsafe_allow_html=True)
st.markdown("<h3>Jifunze Biashara Kama ChatGPT<br>Uliza Swali Lolote la CBE</h3>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center; background:#FF8C00; color:white; padding:12px; border-radius:20px; font-weight:bold;'>Karibu Darasani! Uliza Swali, Pata Jibu Papo Hapo</p>", unsafe_allow_html=True)
st.write("Msaidizi wa majaribio wa kujifunzia dhana za masomo (ikiwemo masomo ya biashara, uchumi, na taaluma mbalimbali). Sio mfumo rasmi wa taasisi yoyote.")

# --- CHUKUA API KEY KUTOKA STREAMLIT SECRETS ---
api_key = st.secrets.get("GEMINI_API_KEY", "")

if not api_key:
    st.sidebar.header("🔑 Setting")
    api_key = st.sidebar.text_input("Weka API Key yako", type="password")
    st.sidebar.caption("Key yako haionekani kwa wengine.")

if not api_key:
    st.warning("Weka GEMINI_API_KEY kwenye Streamlit Secrets au hapo pembeni kuanza.")
    st.info("Huna Key? Nenda Google AI Studio kuipata.")
    st.stop()

@st.cache_resource
def get_client(key: str):
    return genai.Client(api_key=key)

client = get_client(api_key)

MODELS = [
    "gemini-3.5-flash-lite",
]

SYSTEM_INSTRUCTION = (
    "Wewe ni Tzaim AI, msaidizi wa kujifunzia dhana za masomo kwa wanafunzi "
    "(ikiwemo masomo ya biashara, uhasibu, manunuzi, masoko, fedha, na taaluma "
    "mbalimbali) na si msemaji rasmi wa taasisi yoyote. "
    "Masomo mengi ya biashara na vyuo hufundishwa kwa Kiingereza: ukiulizwa "
    "kwa Kiingereza, jibu kwa Kiingereza fasaha cha kitaaluma; ukiulizwa kwa "
    "Kiswahili, jibu kwa Kiswahili huku ukiweka istilahi muhimu (key terms) "
    "kwa Kiingereza. Jibu kwa ufupi, uwazi, na mifano rahisi ya kibiashara. "
    "Mwanafunzi akituma picha (mfano screenshot ya swali au maelezo ya somo) "
    "bila kuandika swali, soma kilichopo kwenye picha na utoe maelezo au jibu "
    "la kimasomo kwa ufupi na ufasaha. Kama swali linahusu taarifa rasmi za "
    "utawala, ada, au matangazo ya chuo, mshauri mwanafunzi ahakiki kwenye "
    "vyanzo rasmi."
)

# --- CHAT ---
if "chat" not in st.session_state:
    st.session_state.chat = []

for msg in st.session_state.chat:
    with st.chat_message(msg["role"]):
        if msg.get("image"):
            st.image(msg["image"], caption="Picha iliyotumwa", use_container_width=True)
        st.markdown(msg["text"])

# --- SEHEMU YA KUPAKIA PICHA / SCREENSHOT ---
with st.expander("📷 Pakia picha au screenshot (hiari - unaweza kutuma bila kuandika swali)"):
    uploaded_image = st.file_uploader(
        "Chagua picha ya swali au maelezo",
        type=["png", "jpg", "jpeg", "webp"],
        key="picha_uploader",
    )
    tuma_picha_peke_yake = False
    if uploaded_image is not None:
        st.image(uploaded_image, caption="Hakikisho la picha", use_container_width=True)
        tuma_picha_peke_yake = st.button("📤 Tuma picha hii sasa (bila kuandika swali)")

swali_maandishi = st.chat_input("Uliza swali la kimasomo au dhana yoyote...")

maudhui_kwa_ai = None
ujumbe_wa_kuonyesha = None
picha_bytes_kwa_historia = None

if swali_maandishi:
    ujumbe_wa_kuonyesha = swali_maandishi
    if uploaded_image is not None:
        picha_bytes_kwa_historia = uploaded_image.getvalue()
        image_part = types.Part.from_bytes(
            data=picha_bytes_kwa_historia,
            mime_type=uploaded_image.type or "image/jpeg",
        )
        maudhui_kwa_ai = [image_part, swali_maandishi]
    else:
        maudhui_kwa_ai = swali_maandishi

elif tuma_picha_peke_yake and uploaded_image is not None:
    picha_bytes_kwa_historia = uploaded_image.getvalue()
    image_part = types.Part.from_bytes(
        data=picha_bytes_kwa_historia,
        mime_type=uploaded_image.type or "image/jpeg",
    )
    ujumbe_wa_kuonyesha = (
        "Nimepakia picha bila swali la maandishi. "
        "Tafadhali nisaidie kuelewa au kujibu kilichomo kwenye picha hii."
    )
    maudhui_kwa_ai = [
        image_part,
        "Read the content in this academic image. Reply in the same language used in the image (if the question in the image is in English, answer in English; if in Swahili, answer in Swahili). Explain clearly and concisely.",
    ]

if maudhui_kwa_ai is not None:
    st.session_state.chat.append(
        {
            "role": "user",
            "text": ujumbe_wa_kuonyesha,
            "image": picha_bytes_kwa_historia,
        }
    )
    with st.chat_message("user"):
        if picha_bytes_kwa_historia:
            st.image(picha_bytes_kwa_historia, caption="Picha iliyotumwa", use_container_width=True)
        st.markdown(ujumbe_wa_kuonyesha)

    with st.chat_message("assistant"):
        jibu = None
        makosa = []

        for model_name in MODELS:
            try:
                stream = client.models.generate_content_stream(
                    model=model_name,
                    contents=maudhui_kwa_ai,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                        temperature=0.4,
                    ),
                )
                jibu = st.write_stream(
                    chunk.text for chunk in stream if chunk.text
                )
                if jibu:
                    break
            except Exception as e:
                makosa.append(f"{model_name}: {e}")
                continue

        if jibu:
            st.session_state.chat.append({"role": "assistant", "text": jibu})
        else:
            st.warning(
                "Pole Mkuu, imeshindikana kupata jibu sasa hivi. "
                "Jaribu tena baada ya sekunde chache."
            )
            if makosa:
                with st.expander("Angalia maelezo ya hitilafu (kwa ajili ya kurekebisha)"):
                    for k in makosa:
                        st.caption(k)

st.caption(
    "Kumbuka: Tzaim AI ni msaidizi wa kujifunzia na anaweza kukosea; "
    "hakiki taarifa rasmi kwenye miongozo au vyanzo halisi."
)
