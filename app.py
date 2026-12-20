import time
import streamlit as st
from google import genai
from google.genai import types
from google.genai.errors import APIError

st.set_page_config(page_title="Tzaim AI", page_icon="🤖")
st.title("Tzaim AI")

client = genai.Client()

MODELS_TO_TRY = [
    "gemini-3.5-flash-lite",
    "gemini-3.8-flash",
]

SYSTEM_INSTRUCTION = (
    "Wewe ni Tzaim AI, msaidizi wa kujifunzia na kujibu maswali ya kimasomo "
    "au dhana mbalimbali kwa uwazi na usahihi. Kumbusha watumiaji kuhakiki "
    "taarifa rasmi kwenye miongozo au vyanzo halisi inapohitajika."
)


def generate_resilient_response(contents):
    last_error = None

    for model_name in MODELS_TO_TRY:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=SYSTEM_INSTRUCTION,
                    ),
                )
                return response.text, model_name, None
            except APIError as e:
                last_error = e
                # Jaribu tena kwa 503 (seva imejaa) au 429 (rate limit)
                if e.code in (503, 429) and attempt < 2:
                    time.sleep(2 ** attempt)  # husubiri sekunde 1, kisha 2
                    continue
                break  # hamia modeli inayofuata kama imeshindikana hapa
            except Exception as e:
                last_error = e
                break

    return None, None, f"{MODELS_TO_TRY[0]}: {last_error}"


if "messages" not in st.session_state:
    st.session_state.messages = []

# Onyesha ujumbe wa awali
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("error_details"):
            with st.expander("Angalia maelezo ya hitilafu (kwa ajili ya kurekebisha)"):
                st.code(msg["error_details"], language="text")

uploaded_image = st.file_uploader(
    "Pakia picha au screenshot (hiari)",
    type=["png", "jpg", "jpeg", "webp"],
)

prompt = st.chat_input("Uliza swali la kimasomo au dhana yoyote...")

if prompt:
    user_display = (
        prompt
        if not uploaded_image
        else f"{prompt}\n\n*(Picha imeambatishwa: {uploaded_image.name})*"
    )
    st.session_state.messages.append({"role": "user", "content": user_display})

    with st.chat_message("user"):
        st.markdown(prompt)
        if uploaded_image is not None:
            st.image(uploaded_image, caption=uploaded_image.name, use_container_width=True)

    # Andaa contents kwa ajili ya google-genai SDK
    contents = [prompt]
    if uploaded_image is not None:
        image_bytes = uploaded_image.getvalue()
        mime_type = uploaded_image.type or "image/jpeg"
        contents.append(
            types.Part.from_bytes(
                data=image_bytes,
                mime_type=mime_type,
            )
        )

    with st.chat_message("assistant"):
        with st.spinner("Tzaim AI anafikiri..."):
            reply_text, used_model, error_details = generate_resilient_response(contents)

        if reply_text:
            st.markdown(reply_text)
            st.caption(
                f"Modeli iliyotumika: `{used_model}` · Kumbuka: Tzaim AI ni msaidizi wa "
                "kujifunzia na anaweza kukosea; hakiki taarifa rasmi kwenye miongozo au vyanzo halisi."
            )
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": reply_text,
                    "error_details": None,
                }
            )
        else:
            friendly_msg = (
                "Hali hii ni ya muda mfupi tu. Ili kutatua hili, subiri kwa sekunde chache "
                "au jaribu kutuma tena swali lako.\n\n"
                "> Pole Mkuu, imeshindikana kupata jibu sasa hivi. Jaribu tena baada ya sekunde chache."
            )
            st.markdown(friendly_msg)
            with st.expander("Angalia maelezo ya hitilafu (kwa ajili ya kurekebisha)"):
                st.code(error_details, language="text")

            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": friendly_msg,
                    "error_details": error_details,
                }
            )
