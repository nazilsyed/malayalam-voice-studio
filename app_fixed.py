import os
import io
import base64

import streamlit as st
from pydub import AudioSegment
from google import genai


st.set_page_config(
    page_title="Malayalam Voice Studio",
    page_icon="🎙️",
    layout="wide",
)


# --- CUSTOM DESIGN ---
st.markdown(
    """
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
    h1, h2, h3 {
        color: #f5f7fb !important;
    }
    h1 {
        font-weight: 800 !important;
        letter-spacing: -1px;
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
    .smalltext {
        color: #929bac;
        font-size: 14px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_api_key():
    """Read the key from Streamlit Secrets first, then environment variables."""
    secret_key = ""
    try:
        secret_key = st.secrets.get("GEMINI_API_KEY", "")
    except Exception:
        # st.secrets may be unavailable when running locally without secrets.toml.
        pass
    return secret_key or os.environ.get("GEMINI_API_KEY", "")


def create_mp3(wav_data: bytes) -> bytes:
    """Convert a complete WAV file to MP3 using the FFmpeg backend."""
    audio = AudioSegment.from_wav(io.BytesIO(wav_data))
    mp3_buffer = io.BytesIO()
    audio.export(mp3_buffer, format="mp3", bitrate="192k")
    return mp3_buffer.getvalue()


# --- HEADER ---
st.markdown("# 🎙️ Malayalam Voice Studio")
st.markdown(
    '<p class="smalltext">Transform Malayalam text into natural AI voiceovers.</p>',
    unsafe_allow_html=True,
)
st.divider()


# --- SIDEBAR ---
with st.sidebar:
    st.markdown("## ⚙️ Voice Settings")

    voice_options = [
        "Charon",
        "Kore",
        "Puck",
        "Fenrir",
        "Aoede",
        "Leda",
        "Zephyr",
        "Orus",
    ]

    selected_voice = st.selectbox("Voice", voice_options, index=1)

    style_options = [
        "Natural Malayalam narration",
        "Cinematic storytelling",
        "Emotional narration",
        "Calm and soothing",
        "News presenter",
        "Energetic",
        "Conversational",
        "Custom",
    ]

    selected_style = st.selectbox("Speaking Style", style_options)
    custom_style = ""

    if selected_style == "Custom":
        custom_style = st.text_area(
            "Custom voice instructions",
            placeholder="Example: Speak slowly with suspense and emotion",
        )

    st.markdown("---")
    st.caption("Powered by Gemini AI")


# --- MAIN INPUT ---
st.markdown("### ✍️ Script")
text_input = st.text_area(
    "Paste or type your Malayalam script",
    height=300,
    placeholder="ഇവിടെ നിങ്ങളുടെ മലയാളം സ്ക്രിപ്റ്റ് എഴുതുക...",
    label_visibility="collapsed",
)

if text_input:
    st.caption(f"Characters: {len(text_input):,}")

st.markdown("")
generate = st.button("✨ Generate Voice", type="primary")


# --- GENERATION ---
if generate:
    # Clear any previous result so an old audio file is not mistaken for a new one.
    st.session_state.pop("wav_data", None)
    st.session_state.pop("mp3_data", None)

    if not text_input.strip():
        st.warning("Please enter your script first.")
    else:
        api_key = get_api_key()

        if not api_key:
            st.error(
                "Gemini API key not found. Add GEMINI_API_KEY in your "
                "Streamlit app Secrets."
            )
        else:
            instruction = (
                custom_style.strip()
                if selected_style == "Custom"
                else selected_style
            )

            if not instruction:
                st.warning("Please enter your custom speaking style.")
            else:
                # Keep the transcript separate from the delivery instructions.
                style_instruction = (
                    "Use clear, natural Malayalam pronunciation. "
                    f"Speaking style: {instruction}."
                )

                with st.spinner("Creating your voice..."):
                    try:
                        client = genai.Client(
                            api_key=api_key,
                            http_options={"api_version": "v1beta"},
                        )

                        # Current Gemini TTS API: Interactions API + Gemini 3.8 Flash TTS.
                        interaction = client.interactions.create(
                            model="gemini-3.8-flash-tts",
                            input=[
                                {
                                    "type": "user_input",
                                    "content": [
                                        {
                                            "type": "text",
                                            "text": text_input.strip(),
                                            "annotations": [
                                                {
                                                    "type": "speech_metadata",
                                                    "style": style_instruction,
                                                }
                                            ],
                                        }
                                    ],
                                }
                            ],
                            response_format={"type": "audio"},
                            generation_config={
                                "speech_config": [
                                    {"voice": selected_voice}
                                ]
                            },
                        )

                        output_audio = getattr(interaction, "output_audio", None)
                        encoded_audio = getattr(output_audio, "data", None)

                        if not encoded_audio:
                            status = getattr(interaction, "status", "unknown")
                            api_error = getattr(interaction, "error", None)
                            detail = f"Gemini returned no audio. Response status: {status}."
                            if api_error:
                                detail += f" Details: {api_error}"
                            raise RuntimeError(detail)

                        # Gemini 3.8 unary TTS returns a complete WAV file (RIFF header included).
                        wav_data = base64.b64decode(encoded_audio)
                        if not wav_data.startswith(b"RIFF"):
                            raise RuntimeError(
                                "Gemini returned audio, but it was not in the expected WAV format."
                            )

                        st.session_state["wav_data"] = wav_data

                        # MP3 is optional: keep WAV available even if conversion fails.
                        try:
                            st.session_state["mp3_data"] = create_mp3(wav_data)
                        except Exception as mp3_error:
                            st.session_state["mp3_data"] = None
                            st.warning(
                                "WAV audio was generated, but MP3 conversion failed: "
                                f"{mp3_error}"
                            )

                    except Exception as error:
                        st.error(f"Generation failed: {type(error).__name__}: {error}")


# --- OUTPUT: KEEP AUDIO VISIBLE AFTER DOWNLOAD BUTTON CLICKS ---
if st.session_state.get("wav_data"):
    st.success("Your voice is ready!")
    st.markdown("### 🎧 Generated Audio")
    st.audio(st.session_state["wav_data"], format="audio/wav")

    st.markdown("### ⬇️ Download Your Audio")
    col1, col2 = st.columns(2)

    with col1:
        st.download_button(
            "⬇️ Download WAV",
            data=st.session_state["wav_data"],
            file_name="malayalam_voice.wav",
            mime="audio/wav",
            key="download_wav",
        )

    with col2:
        mp3_data = st.session_state.get("mp3_data")
        if mp3_data:
            st.download_button(
                "⬇️ Download MP3",
                data=mp3_data,
                file_name="malayalam_voice.mp3",
                mime="audio/mpeg",
                key="download_mp3",
            )
        else:
            st.button("MP3 unavailable", disabled=True)


# --- FOOTER ---
st.markdown("---")
st.markdown(
    '<p class="smalltext" style="text-align:center">'
    "Malayalam Voice Studio · Local AI Voice Workspace"
    "</p>",
    unsafe_allow_html=True,
)
