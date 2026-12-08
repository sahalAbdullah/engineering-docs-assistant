"""Streamlit chat UI.

Usage: streamlit run app.py
"""

import streamlit as st

from src.config import RagError
from src.rag import Chunk, answer


def show_sources(chunks: list[Chunk]) -> None:
    """Show the retrieved chunks in a collapsed section."""
    with st.expander("Sources"):
        for chunk in chunks:
            st.markdown(f"**{chunk.source}**, page {chunk.page}")
            st.code(chunk.text, language=None, wrap_lines=True)


st.set_page_config(page_title="Engineering Docs Assistant", page_icon="📘")
st.title("Engineering Docs Assistant")
st.caption("Answers from your technical PDFs, with page citations.")

# Each message is displayed again on every rerun. Each question is answered
# independently: earlier messages are not sent to the LLM.
messages = st.session_state.setdefault("messages", [])
for message in messages:
    with st.chat_message(message["role"]):
        st.markdown(message["text"])
        if message["role"] == "assistant":
            show_sources(message["chunks"])

if question := st.chat_input("Ask about your documents"):
    messages.append({"role": "user", "text": question})
    with st.chat_message("user"):
        st.markdown(question)

    with st.chat_message("assistant"):
        try:
            with st.spinner("Searching the documents..."):
                result = answer(question)
        except RagError as exc:
            st.error(str(exc))
        else:
            st.markdown(result.text)
            show_sources(result.chunks)
            messages.append(
                {"role": "assistant", "text": result.text, "chunks": result.chunks}
            )
