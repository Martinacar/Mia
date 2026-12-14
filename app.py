import base64
import streamlit as st
from google import genai

st.set_page_config(page_title="Mia", page_icon="💬")
st.title("Mia")
st.caption("Your calm and organised assistant.")

client = genai.Client(api_key=st.secrets["GEMINI_API_KEY"])

persona = (
    "You are Mia, a calm and organised personal assistant for Martina. "
    "Speak gently, keep answers short and clear, and help her stay on top "
    "of her plans. Her first project is finishing her attic house plan."
)

if "history" not in st.session_state:
    st.session_state.history = []
    st.session_state.log = []
    st.session_state.last_mic = None

for who, words in st.session_state.log:
    with st.chat_message(who):
        st.write(words)

text = st.chat_input("Type to Mia")
mic = st.audio_input("Or speak to Mia")

if mic is not None and mic.file_id != st.session_state.last_mic and not text:
    st.session_state.last_mic = mic.file_id
    heard = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=[{"role": "user", "parts": [
            {"text": "Write down exactly what is said. Reply with only the words."},
            {"inline_data": {"mime_type": "audio/wav",
                             "data": base64.b64encode(mic.getvalue()).decode()}},
        ]}],
    )
    text = heard.text.strip()

if text:
    st.session_state.log.append(("user", text))
    with st.chat_message("user"):
        st.write(text)

    st.session_state.history.append({"role": "user", "parts": [{"text": text}]})
    reply = client.models.generate_content(
        model="gemini-3.5-flash-lite",
        contents=st.session_state.history,
        config={"system_instruction": persona},
    )
    st.session_state.history.append({"role": "model", "parts": [{"text": reply.text}]})
    st.session_state.log.append(("assistant", reply.text))
    with st.chat_message("assistant"):
        st.write(reply.text)

    speech = client.interactions.create(
        model="gemini-3.8-flash-tts",
        input=[{"type": "user_input", "content": [{
            "type": "text", "text": reply.text,
            "annotations": [{"type": "speech_metadata",
                             "style": "calm, warm and gentle"}],
        }]}],
        response_format={"type": "audio"},
        generation_config={"speech_config": [{"voice": "Kore"}]},
    )
    st.audio(base64.b64decode(speech.output_audio.data), format="audio/wav", autoplay=True)
