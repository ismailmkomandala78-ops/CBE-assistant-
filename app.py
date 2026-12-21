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

MAX_HISTORY_MESSAGES = 6

LENGTH_PROFILES = {
    "Fupi": {
        "max_output_tokens": 300,
        "thinking_level": types.ThinkingLevel.MINIMAL,
        "rule": "Keep the answer very brief and direct (2-4 short bullets or a quick summary).",
    },
    "Kawaida": {
        "max_output_tokens": 700,
        "thinking_level": types.ThinkingLevel.MINIMAL,
        "rule": "Keep the answer concise, clear, and scannable with short sections.",
    },
    "Kirefu": {
        "max_output_tokens": 1800,
        "thinking_level": types.ThinkingLevel.LOW,
        "rule": "Give a thorough, step-by-step explanation with examples where helpful.",
    },
}

with st.sidebar:
    st.header("Mipangilio ya Majibu")
    response_length = st.radio(
        "Urefu wa jibu",
        options=["Fupi", "Kawaida", "Kirefu"],
        index=1,
    )
    use_memory = st.toggle(
        "Kumbukumbu ya chat (6 za mwisho)",
        value=True,
        help="Hutuma ujumbe 6 wa mwisho pekee ili kubana MB na tokens.",
    )
    if st.button("Futa historia ya chat", use_container_width=True):
        st.session_state.messages = []
        st.session_state.last_request = None
        st.rerun()


def build_system_instruction(length_label: str) -> str:
    profile = LENGTH_PROFILES[length_label]
    return (
        "You are Tzaim AI, a study assistant for students and general concepts. "
        "Always reply in the exact same language as the user's latest message "
        "(English if asked in English, Swahili if asked in Swahili). "
        f"{profile['rule']} "
        "Remind users to verify official rules or sources when needed."
    )


def build_contents(prompt_text: str, image_bytes=None, mime_type=None, history=None):
    contents = []

    if use_memory and history:
        recent = history[-MAX_HISTORY_MESSAGES:]
        for item in recent:
            text = (item.get("raw_prompt") or item.get("content") or "").strip()
            if not text:
                continue
            role = "user" if item.get("role") == "user" else "model"
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=text[:600])],
                )
            )

    current_parts = [types.Part.from_text(text=prompt_text)]
    if image_bytes:
        current_parts.append(
            types.Part.from_bytes(
                data=image_bytes,
                mime_type=mime_type or "image/jpeg",
            )
        )

    contents.append(types.Content(role="user", parts=current_parts))
    return contents


def generate_resilient_response(contents, length_label: str):
    last_error = None
    profile = LENGTH_PROFILES[length_label]
    system_instruction = build_system_instruction(length_label)

    for model_name in MODELS_TO_TRY:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        max_output_tokens=profile["max_output_tokens"],
                        thinking_config=types.ThinkingConfig(
                            thinking_level=profile["thinking_level"],
                        ),
                    ),
                )
                return response.text, model_name, None
            except APIError as e:
                last_error = e
                if e.code in (503, 429) and attempt < 2:
                    time.sleep(2 ** attempt)
                    continue
                break
            except Exception as e:
                last_error = e
                break

    return None, None, f"{MODELS_TO_TRY[0]}: {last_error}"


if "messages" not in st.session_state:
    st.session_state.messages = []
if "last_request" not in st.session_state:
    st.session_state.last_request = None

for i, msg in enumerate(st.session_state.messages):
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("meta"):
            st.caption(msg["meta"])
        if msg.get("error_details"):
            with st.expander("Angalia maelezo ya hitilafu"):
                st.code(msg["error_details"], language="text")

        is_last_assistant = (
            msg["role"] == "assistant"
            and i == len(st.session_state.messages) - 1
            and st.session_state.last_request is not None
        )
        if is_last_assistant:
            cols = st.columns(3)
            for idx, opt in enumerate(["Fupi", "Kawaida", "Kirefu"]):
                if cols[idx].button(
                    f"Badili: {opt}",
                    key=f"rewrite_{opt}_{i}",
                    use_container_width=True,
                ):
                    req = st.session_state.last_request
                    prior_history = st.session_state.messages[:-2]
                    contents = build_contents(
                        req["prompt"],
                        req["image_bytes"],
                        req["mime_type"],
                        history=prior_history,
                    )
                    with st.spinner(f"Inaandika upya ({opt})..."):
                        reply_text, used_model, error_details = generate_resilient_response(
                            contents, opt
                        )
                    if reply_text:
                        meta_caption = (
                            f"Modeli: `{used_model}` · Urefu: `{opt}` · "
                            "Hakiki taarifa rasmi inapohitajika."
                        )
                        st.session_state.messages[-1] = {
                            "role": "assistant",
                            "content": reply_text,
                            "raw_prompt": reply_text[:600],
                            "meta": meta_caption,
                            "error_details": None,
                        }
                    else:
                        st.session_state.messages[-1]["error_details"] = error_details
                    st.rerun()

uploaded_image = st.file_uploader(
    "Pakia picha au screenshot (hiari)",
    type=["png", "jpg", "jpeg", "webp"],
)

prompt = st.chat_input("Uliza swali la kimasomo au dhana yoyote...")

if prompt:
    image_bytes = uploaded_image.getvalue() if uploaded_image is not None else None
    mime_type = uploaded_image.type if uploaded_image is not None else None

    user_display = (
        prompt
        if uploaded_image is None
        else f"{prompt}\n\n*(Picha imeambatishwa: {uploaded_image.name})*"
    )

    prior_history = list(st.session_state.messages)

    st.session_state.messages.append(
        {
            "role": "user",
            "content": user_display,
            "raw_prompt": prompt,
        }
    )
    st.session_state.last_request = {
        "prompt": prompt,
        "image_bytes": image_bytes,
        "mime_type": mime_type,
    }

    with st.chat_message("user"):
        st.markdown(prompt)
        if uploaded_image is not None:
            st.image(uploaded_image, caption=uploaded_image.name, use_container_width=True)

    contents = build_contents(
        prompt,
        image_bytes,
        mime_type,
        history=prior_history,
    )

    with st.chat_message("assistant"):
        with st.spinner("Tzaim AI anafikiri..."):
            reply_text, used_model, error_details = generate_resilient_response(
                contents, response_length
            )

        if reply_text:
            meta_caption = (
                f"Modeli: `{used_model}` · Urefu: `{response_length}` · "
                "Hakiki taarifa rasmi inapohitajika."
            )
            st.markdown(reply_text)
            st.caption(meta_caption)
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": reply_text,
                    "raw_prompt": reply_text[:600],
                    "meta": meta_caption,
                    "error_details": None,
                }
            )
        else:
            friendly_msg = (
                "Pole Mkuu, imeshindikana kupata jibu sasa hivi. Jaribu tena baada ya sekunde chache."
            )
            st.markdown(friendly_msg)
            with st.expander("Angalia maelezo ya hitilafu"):
                st.code(error_details, language="text")
            st.session_state.messages.append(
                {
                    "role": "assistant",
                    "content": friendly_msg,
                    "raw_prompt": "",
                    "meta": None,
                    "error_details": error_details,
                }
            )
