import json
import os
import uuid
from datetime import datetime, timezone
from pathlib import Path

import streamlit as st
from openai import OpenAI, OpenAIError
from streamlit.errors import StreamlitSecretNotFoundError


APP_DIR = Path(__file__).resolve().parent
CHATS_DIR = APP_DIR / "chats"
APP_NAME = "syed-GPT"
MODELS = {
    "GPT-4o mini": "openai/gpt-4o-mini",
    "Gemini 2.5 Flash": "google/gemini-2.5-flash",
}
DEFAULT_SYSTEM_PROMPT = (
    f"You are {APP_NAME}, a helpful, clear, and friendly AI assistant. "
    "Answer accurately, and say when you are unsure."
)

st.set_page_config(page_title=APP_NAME, page_icon="💬", layout="centered")


def now_iso():
    return datetime.now(timezone.utc).isoformat()


def chat_path(chat_id):
    return CHATS_DIR / f"{chat_id}.json"


def load_chats():
    CHATS_DIR.mkdir(parents=True, exist_ok=True)
    chats = {}
    errors = []

    for path in CHATS_DIR.glob("*.json"):
        try:
            chat_id = str(uuid.UUID(path.stem))
            with path.open("r", encoding="utf-8") as chat_file:
                chat = json.load(chat_file)
            if not isinstance(chat, dict) or not isinstance(chat.get("messages"), list):
                raise ValueError("conversation must contain a messages list")
            messages = chat["messages"]
            if any(
                not isinstance(message, dict)
                or message.get("role") not in {"user", "assistant"}
                or not isinstance(message.get("content"), str)
                for message in messages
            ):
                raise ValueError("conversation contains an invalid message")
            chats[chat_id] = {
                "id": chat_id,
                "title": str(chat.get("title", "New chat")),
                "created_at": str(chat.get("created_at", now_iso())),
                "updated_at": str(chat.get("updated_at", now_iso())),
                "messages": messages,
            }
        except (OSError, json.JSONDecodeError, ValueError) as error:
            errors.append(f"{path.name}: {error}")

    return chats, errors


def save_chat(chat):
    CHATS_DIR.mkdir(parents=True, exist_ok=True)
    with chat_path(chat["id"]).open("w", encoding="utf-8") as chat_file:
        json.dump(chat, chat_file, ensure_ascii=False, indent=2)


def create_chat():
    timestamp = now_iso()
    chat = {
        "id": str(uuid.uuid4()),
        "title": "New chat",
        "created_at": timestamp,
        "updated_at": timestamp,
        "messages": [],
    }
    st.session_state.chats[chat["id"]] = chat
    st.session_state.active_chat_id = chat["id"]
    save_chat(chat)


def get_api_key():
    environment_key = os.getenv("OPENROUTER_API_KEY")
    if environment_key and environment_key.strip():
        return environment_key.strip()

    try:
        secret_key = st.secrets["OPENROUTER_API_KEY"]
    except (KeyError, StreamlitSecretNotFoundError):
        return None

    return secret_key.strip() if isinstance(secret_key, str) and secret_key.strip() else None


def stream_text(response):
    for chunk in response:
        if not chunk.choices:
            continue
        text = chunk.choices[0].delta.content
        if text:
            yield text


if "chats" not in st.session_state:
    loaded_chats, load_errors = load_chats()
    st.session_state.chats = loaded_chats
    st.session_state.chat_load_errors = load_errors
    st.session_state.active_chat_id = None
    st.session_state.system_prompt = DEFAULT_SYSTEM_PROMPT
    st.session_state.system_prompt_draft = DEFAULT_SYSTEM_PROMPT
    if not st.session_state.chats:
        create_chat()

if st.session_state.active_chat_id not in st.session_state.chats:
    if st.session_state.chats:
        st.session_state.active_chat_id = max(
            st.session_state.chats.values(), key=lambda chat: chat["updated_at"]
        )["id"]
    else:
        create_chat()

st.title(APP_NAME)
st.caption("A friendly AI chat powered by OpenRouter")

with st.sidebar:
    st.header("Chats")
    if st.button("＋ New chat", use_container_width=True):
        create_chat()
        st.rerun()

    chats_by_recent = sorted(
        st.session_state.chats.values(),
        key=lambda chat: chat["updated_at"],
        reverse=True,
    )
    for chat in chats_by_recent:
        label = chat["title"] or "New chat"
        if chat["id"] == st.session_state.active_chat_id:
            label = f"● {label}"
        if st.button(label, key=f"open-{chat['id']}", use_container_width=True):
            st.session_state.active_chat_id = chat["id"]
            st.rerun()

    if st.session_state.chat_load_errors:
        with st.expander("Could not load some saved chats"):
            for error in st.session_state.chat_load_errors:
                st.error(error)

    current_chat = st.session_state.chats[st.session_state.active_chat_id]
    if st.button("Delete current chat", use_container_width=True):
        try:
            chat_path(current_chat["id"]).unlink(missing_ok=True)
        except OSError as error:
            st.error(f"Could not delete this chat: {error}")
        else:
            del st.session_state.chats[current_chat["id"]]
            create_chat()
            st.rerun()

    st.divider()
    st.header("Settings")
    model_name = st.selectbox("Model", list(MODELS.keys()))
    temperature = st.slider("Creativity", min_value=0.0, max_value=2.0, value=0.7, step=0.1)
    max_tokens = st.number_input(
        "Maximum response tokens", min_value=128, max_value=8192, value=1024, step=128
    )
    context_messages = st.slider(
        "Recent messages to send", min_value=2, max_value=40, value=12, step=2
    )
    streaming = st.toggle("Stream responses", value=True)

    st.subheader("System prompt")
    st.text_area(
        f"Tell {APP_NAME} how to respond",
        key="system_prompt_draft",
        height=120,
        label_visibility="collapsed",
    )
    if st.button("Save system prompt", use_container_width=True):
        st.session_state.system_prompt = st.session_state.system_prompt_draft
        st.success("System prompt saved for this session.")

    st.caption(
        "Saved chat files are local to this app. Visitors to the same deployment "
        "share them, and hosting services may clear them on restart."
    )

current_chat = st.session_state.chats[st.session_state.active_chat_id]
for message in current_chat["messages"]:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

prompt = st.chat_input(f"Message {APP_NAME}")
if prompt:
    current_chat["messages"].append({"role": "user", "content": prompt})
    current_chat["updated_at"] = now_iso()
    if current_chat["title"] == "New chat":
        current_chat["title"] = prompt.strip().replace("\n", " ")[:48] or "New chat"
    try:
        save_chat(current_chat)
    except OSError as error:
        st.error(f"Could not save your message: {error}")

    with st.chat_message("user"):
        st.markdown(prompt)

    api_key = get_api_key()
    if not api_key:
        st.error(
            "OpenRouter API key not found. Set OPENROUTER_API_KEY in your "
            "environment or Streamlit secrets."
        )
    else:
        request_messages = [
            {"role": "system", "content": st.session_state.system_prompt}
        ] + current_chat["messages"][-context_messages:]
        client = OpenAI(api_key=api_key, base_url="https://openrouter.ai/api/v1")
        try:
            with st.chat_message("assistant"):
                if streaming:
                    response = client.chat.completions.create(
                        model=MODELS[model_name],
                        messages=request_messages,
                        temperature=temperature,
                        max_tokens=int(max_tokens),
                        stream=True,
                    )
                    answer = st.write_stream(stream_text(response))
                else:
                    response = client.chat.completions.create(
                        model=MODELS[model_name],
                        messages=request_messages,
                        temperature=temperature,
                        max_tokens=int(max_tokens),
                    )
                    answer = response.choices[0].message.content or ""
                    st.markdown(answer)

            current_chat["messages"].append(
                {"role": "assistant", "content": answer}
            )
            current_chat["updated_at"] = now_iso()
            save_chat(current_chat)
        except OpenAIError as error:
            st.error(f"OpenRouter request failed: {error}")
        except OSError as error:
            st.error(f"Could not save the assistant response: {error}")
