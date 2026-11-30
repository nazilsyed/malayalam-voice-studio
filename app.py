
import os
import wave
import io
import streamlit as st
from pydub import AudioSegment
from google import genai
from google.genai import types

st.set_page_config(
    page_title="Malayalam Voice Studio",
    page_icon="🎙️",
    layout="wide"
)

# --- CUSTOM DESIGN ---
st.markdown("""
<style>
.stApp {
    background: #0b0e14;
    color: #e8eaf0;
}
[data-testid="stSidebar"] {
    background: #11151d;
    border-right: 1px solid #262b36;
}
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 1100px;
}
h1 {
    color: #f5f7fb !important;
    font-weight: 800 !important;
    letter-spacing: -1px;
}
h2, h3 {
    color: #f5f7fb !important;
}
.stTextArea textarea {
    background: #151a23 !important;
    color: #f5f7fb !important;
    border: 1px solid #303746 !important;
    border-radius: 12px !important;
}
.stSelectbox div[data-baseweb="select"] > div {
    background: #151a23;
    border-color: #303746;
    border-radius: 10px;
}
.stButton button {
    background: #8b5cf6;
    color: white;
    border: none;
    border-radius: 10px;
    min-height: 3rem;
    font-weight: 700;
    width: 100%;
}
.stButton button:hover {
    background: #7c3aed;
    color: white;
}
.stDownloadButton button {
    border-radius: 10px;
    width: 100%;
}
.card {
    background: #151a23;
    padding: 22px;
    border: 1px solid #262d3a;
    border-radius: 16px;
    margin-bottom: 15px;
}
.smalltext {
    color: #929bac;
    font-size: 14px;
}
</style>
""", unsafe_allow_html=True)

# --- HEADER ---
st.markdown("# 🎙️ Malayalam Voice Studio")
st.markdown(
    '<p class="smalltext">Transform Malayalam text into natural AI voiceovers.</p>',
    unsafe_allow_html=True
)

st.divider()

# --- SIDEBAR ---
with st.sidebar:
    st.markdown("## ⚙️ Voice Settings")

    voice_options = {
        "Charon": "Charon",
        "Kore": "Kore",
        "Puck": "Puck",
        "Fenrir": "Fenrir",
        "Aoede": "Aoede",
        "Leda": "Leda",
        "Zephyr": "Zephyr",
        "Orus": "Orus",
    }

    selected_voice = st.selectbox(
        "Voice",
        list(voice_options.keys())
    )

    style_options = [
        "Natural Malayalam narration",
        "Cinematic storytelling",
        "Emotional narration",
        "Calm and soothing",
        "News presenter",
        "Energetic",
        "Conversational",
        "Custom"
    ]

    selected_style = st.selectbox(
        "Speaking Style",
        style_options
    )

    custom_style = ""

    if selected_style == "Custom":
        custom_style = st.text_area(
            "Custom voice instructions",
            placeholder="Example: Speak slowly with suspense and emotion"
        )

    st.markdown("---")
    st.caption("Powered by Gemini AI")

# --- MAIN INPUT ---
st.markdown("### ✍️ Script")

text_input = st.text_area(
    "Paste or type your Malayalam script",
    height=300,
    placeholder="ഇവിടെ നിങ്ങളുടെ മലയാളം സ്ക്രിപ്റ്റ് എഴുതുക...",
    label_visibility="collapsed"
)

if text_input:
    st.caption(f"Characters: {len(text_input):,}")

st.markdown("")

generate = st.button("✨ Generate Voice", type="primary")

# --- GENERATION ---
if generate:

    if not text_input.strip():
        st.warning("Please enter your script first.")

    elif not os.environ.get("GEMINI_API_KEY"):
        st.error("Gemini API key not found.")

    else:

        with st.spinner("Creating your voice..."):

            try:

                client = genai.Client(
                    api_key=os.environ["GEMINI_API_KEY"],
                    http_options=types.HttpOptions(
                        api_version="v1beta"
                    )
                )

                instruction = (
                    custom_style
                    if selected_style == "Custom"
                    else selected_style
                )

                prompt = (
                    "Speak in Malayalam. "
                    f"Speaking style: {instruction}. "
                    "Read only the following text. "
                    "Do not translate it or add extra words:\n"
                    + text_input
                )

                response = client.models.generate_content(
                    model="gemini-2.5-flash-preview-tts",
                    contents=prompt,
                    config=types.GenerateContentConfig(
                        response_modalities=["AUDIO"],
                        speech_config=types.SpeechConfig(
                            voice_config=types.VoiceConfig(
                                prebuilt_voice_config=types.PrebuiltVoiceConfig(
                                    voice_name=selected_voice
                                )
                            )
                        ),
                    ),
                )

                audio_data = (
                    response.candidates[0]
                    .content.parts[0]
                    .inline_data.data
                )

                # --- WAV CREATION ---
                audio_buffer = io.BytesIO()

                with wave.open(audio_buffer, "wb") as wf:
                    wf.setnchannels(1)
                    wf.setsampwidth(2)
                    wf.setframerate(24000)
                    wf.writeframes(audio_data)

                wav_data = audio_buffer.getvalue()

                # --- MP3 CONVERSION ---
                wav_audio = AudioSegment.from_wav(
                    io.BytesIO(wav_data)
                )

                mp3_buffer = io.BytesIO()

                wav_audio.export(
                    mp3_buffer,
                    format="mp3",
                    bitrate="192k"
                )

                mp3_data = mp3_buffer.getvalue()

                # --- OUTPUT ---
                st.success("Your voice is ready!")

                st.markdown("### 🎧 Generated Audio")

                st.audio(wav_data, format="audio/wav")

                st.markdown("### ⬇️ Download Your Audio")

                col1, col2 = st.columns(2)

                with col1:
                    st.download_button(
                        "⬇️ Download WAV",
                        data=wav_data,
                        file_name="malayalam_voice.wav",
                        mime="audio/wav"
                    )

                with col2:
                    st.download_button(
                        "⬇️ Download MP3",
                        data=mp3_data,
                        file_name="malayalam_voice.mp3",
                        mime="audio/mpeg"
                    )

            except Exception as e:
                st.error(f"Generation failed: {e}")

# --- FOOTER ---
st.markdown("---")
st.markdown(
    '<p class="smalltext" style="text-align:center">'
    'Malayalam Voice Studio · Local AI Voice Workspace'
    '</p>',
    unsafe_allow_html=True
)
