"""
StreamKar Training Bot - Streamlit UI.
Ask questions about StreamKar and (optionally) add FAQs.
Uses the FastAPI backend at http://localhost:8000
"""
import streamlit as st
import requests

# ─────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────
API_BASE = "http://localhost:8000"

st.set_page_config(
    page_title="StreamKar Bot",
    page_icon="📺",
    layout="centered",
    initial_sidebar_state="expanded",
)

# StreamKar branding (from https://streamkar.com/)
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
    .stApp { font-family: 'Inter', sans-serif; }
    .streamkar-header {
        text-align: center;
        padding: 1rem 0 1.5rem;
        border-bottom: 2px solid #ff6b35;
        margin-bottom: 1.5rem;
    }
    .streamkar-title {
        font-size: 1.8rem;
        font-weight: 700;
        color: #1a1a2e;
        margin-bottom: 0.25rem;
    }
    .streamkar-tagline {
        font-size: 0.95rem;
        color: #666;
    }
    .answer-box {
        background: #f8f9fa;
        border-left: 4px solid #ff6b35;
        padding: 1rem 1.25rem;
        border-radius: 0 8px 8px 0;
        margin: 1rem 0;
        font-size: 0.95rem;
        line-height: 1.6;
    }
    .sidebar .block-container { padding-top: 1rem; }
</style>
<div class="streamkar-header">
    <div class="streamkar-title">StreamKar</div>
    <div class="streamkar-tagline">Stream & Live your Dreams · India's 24x7 live streaming app</div>
</div>
""", unsafe_allow_html=True)


def api_add_faq(question: str, answer: str):
    """POST /add_faq. Returns (success, message)."""
    try:
        r = requests.post(
            f"{API_BASE}/add_faq",
            json={"question": question.strip(), "answer": answer.strip()},
            timeout=30,
        )
        r.raise_for_status()
        data = r.json()
        return True, data.get("message", "FAQ added.") + f" Total FAQs: {data.get('total_faqs', 0)}"
    except requests.exceptions.ConnectionError:
        return False, "Cannot reach API. Is the backend running? Start it with: python api.py or uvicorn api:app --reload --port 8000"
    except requests.exceptions.HTTPError as e:
        try:
            msg = e.response.json().get("detail", str(e))
        except Exception:
            msg = str(e)
        return False, msg
    except Exception as e:
        return False, str(e)


def api_ask(question: str):
    """POST /ask. Returns (success, answer, sources_used)."""
    try:
        r = requests.post(
            f"{API_BASE}/ask",
            json={"question": question.strip()},
            timeout=60,
        )
        r.raise_for_status()
        data = r.json()
        return True, data.get("answer", ""), data.get("sources_used", 0)
    except requests.exceptions.ConnectionError:
        return False, "Cannot reach API. Start the backend first: uvicorn api:app --reload --port 8000", 0
    except requests.exceptions.HTTPError as e:
        try:
            msg = e.response.json().get("detail", str(e))
        except Exception:
            msg = str(e)
        return False, msg, 0
    except Exception as e:
        return False, str(e), 0


# ─────────────────────────────────────────────
# Main: Ask tab
# ─────────────────────────────────────────────
st.subheader("Ask about StreamKar")
user_question = st.text_input(
    "Your question",
    placeholder="e.g. What is StreamKar? How do I broadcast?",
    label_visibility="collapsed",
)
if st.button("Ask", type="primary"):
    if not (user_question and user_question.strip()):
        st.warning("Please enter a question.")
    else:
        with st.spinner("Thinking..."):
            ok, answer, sources = api_ask(user_question)
        if ok:
            st.markdown(f'<div class="answer-box">{answer}</div>', unsafe_allow_html=True)
            if sources:
                st.caption(f"Used {sources} FAQ(s) to answer.")
        else:
            st.error(answer)

st.markdown("---")
st.markdown("**Example questions:** What is StreamKar? How can I earn? How do I download the app? Is StreamKar safe?")

# ─────────────────────────────────────────────
# Sidebar: Add FAQ (training)
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("### Add FAQ (Training)")
    st.caption("Add a question and its answer to train the bot. Uses POST /add_faq.")
    train_q = st.text_area("Question", height=80, placeholder="e.g. What is your name?")
    train_a = st.text_area("Answer", height=80, placeholder="e.g. My name is StreamKar.")
    if st.button("Add FAQ"):
        if not (train_q and train_a) or not (train_q.strip() and train_a.strip()):
            st.warning("Fill both question and answer.")
        else:
            ok, msg = api_add_faq(train_q, train_a)
            if ok:
                st.success(msg)
            else:
                st.error(msg)

    st.markdown("---")
    st.markdown("**Backend:** [StreamKar API](http://localhost:8000/docs)")
    st.caption("Ensure the API is running on port 8000 and GOOGLE_API_KEY is set in .env")
