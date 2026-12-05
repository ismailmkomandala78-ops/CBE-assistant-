import streamlit as st
from google import genai
from google.genai import types

st.set_page_config(page_title="CBE Assistant - AI")
st.title("🎓 CBE Assistant - AI")
st.write("Sasa najibu swali LOLOTE linalohusu CBE na masomo!")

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

# Modeli kuu (anza na moja ya haraka; ongeza mbadala ikihitajika)
MODELS = [
    "gemini-2.5-flash",
    "gemini-3.5-flash-lit",                                                                                                                                                                                                                       
]
    SYSTEM_INSTRUCTION = (
    "Wewe ni mwalimu msaidizi wa Chuo cha Elimu ya Biashara (CBE - College of Business Education). "
    "Masomo ya CBE yanafundishwa kwa Kiingereza. Mwanafunzi akiuliza swali kwa Kiingereza, "
    "jibu kwa Kiingereza fasaha cha kitaaluma. Akiuliza kwa Kiswahili, jibu kwa Kiswahili "
    "lakini weka istilahi muhimu za kimasomo (key terms) kwa Kiingereza. "
    "Jibu kwa ufupi, uwazi, na mifano rahisi ya kibiashara."
    )






# --- CHAT ---
if "chat" not in st.session_state:
    st.session_state.chat = []

for msg in st.session_state.chat:
    with st.chat_message(msg["role"]):
        st.markdown(msg["text"])

swali = st.chat_input("Andika swali lolote la CBE hapa...")

if swali:
    st.session_state.chat.append({"role": "user", "text": swali})
    with st.chat_message("user"):
        st.markdown(swali)

    with st.chat_message("assistant"):
        jibu = None
        makosa = []

        for model_name in MODELS:
            try:
                stream = client.models.generate_content_stream(
                    model=model_name,
                    contents=swali,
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
            st.warning("Pole Mkuu, imeshindikana kupata jibu sasa hivi. Jaribu tena baada ya sekunde chache.")
            if makosa:
                with st.expander("Angalia maelezo ya hitilafu (kwa ajili ya kurekebisha)"):
                    for k in makosa:
                        st.caption(k)
    
