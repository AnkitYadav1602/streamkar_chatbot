# StreamKar Training Bot

A **training bot** for [StreamKar](https://streamkar.com/) that answers users' questions about StreamKar using **FastAPI** (backend) and **Streamlit** (UI). The bot is trained by adding FAQ pairs via the API; answers are generated with **RAG + LLM** (Google Gemini).

---

## What it does

- **Backend (FastAPI)**  
  - `POST /add_faq` — Add a question/answer pair (training). Matches the Postman spec: `{"question": "...", "answer": "..."}`.  
  - `POST /ask` — Ask a question; returns an answer using retrieval over stored FAQs + Gemini.  
  - `GET /faqs` — List all stored FAQs.  
  - `GET /health` — Health check.

- **Frontend (Streamlit)**  
  - Ask questions about StreamKar in natural language.  
  - Sidebar: “Add FAQ” to train the bot (calls `POST /add_faq`).

- **Storage**  
  - FAQs are stored in `faqs.json` in the project folder.  
  - A FAISS vector index is built from FAQs for semantic search; the LLM (Gemini) generates a short answer from the retrieved context.

---

## Project structure

```
streamkar_bot/
├── api.py           # FastAPI app (add_faq, ask, faqs, health)
├── bot_ui.py        # Streamlit UI
├── faqs.json        # Created at runtime (FAQ store)
├── requirements.txt
├── README.md
└── .env             # GOOGLE_API_KEY (you create this)
```

---

## Dependencies

Install:

```bash
cd streamkar_bot
pip install -r requirements.txt
```

Or with **uv**:

```bash
uv pip install -r requirements.txt
```

Main packages: `fastapi`, `uvicorn`, `streamlit`, `requests`, `python-dotenv`, `pydantic`, `langchain`, `langchain-google-genai`, `faiss-cpu`.

---

## Environment

Create a **`.env`** file in the `streamkar_bot` folder:

```env
GOOGLE_API_KEY=your_gemini_api_key
```

Get a key from [Google AI Studio](https://aistudio.google.com/). The backend uses it for **embeddings** (FAISS index) and **chat** (answer generation).

---

## How to run

### 1. Start the backend (port 8000)

From the `streamkar_bot` folder:

```bash
python api.py
```

Or with uvicorn:

```bash
uvicorn api:app --reload --host 0.0.0.0 --port 8000
```

- API docs: http://localhost:8000/docs  
- `POST /add_faq` and `POST /ask` are available as in the Postman collection.

### 2. Start the Streamlit UI

In another terminal, from `streamkar_bot`:

```bash
streamlit run bot_ui.py
```

- Open the URL shown (e.g. http://localhost:8501).  
- Use the main page to **ask** questions; use the sidebar to **add FAQs** (training).

### 3. Train the bot

- **Via UI:** Sidebar → “Add FAQ” → enter question and answer → “Add FAQ”.  
- **Via Postman/curl:**  
  `POST http://localhost:8000/add_faq`  
  Body: `{"question": "what is your name", "answer": "my name is streamkar"}`  

After adding FAQs, the backend rebuilds the vector index; the next “Ask” will use the new content.

---

## Flow (how it works)

1. **Training:** Each `POST /add_faq` appends a pair to `faqs.json` and rebuilds a FAISS index over strings like `"Question: ... Answer: ..."` using Gemini embeddings.  
2. **Ask:** For `POST /ask`, the question is embedded, FAISS returns the top-4 similar FAQ blocks, and the Gemini chat model is called with that context to produce a concise answer.  
3. **Streamlit** simply calls `POST /ask` and `POST /add_faq`; all RAG and LLM logic lives in the FastAPI app.

---

## StreamKar reference

From [streamkar.com](https://streamkar.com/):  
*“StreamKar is the top live streaming app. Watch the best talent live & stream. From live video streaming to real-time interaction, StreamKar allows you to watch live videos, broadcast your life, video chat with friends and make new friends globally. India's best 24x7 live streaming mobile application.”*

You can add FAQs that describe the app, safety, downloads (App Store, Play Store, APK), and support so the bot can answer user questions accurately.

---

## Video

Record a short video that shows:

1. Starting the API and Streamlit app.  
2. Adding 1–2 FAQs (Postman or UI).  
3. Asking 2–3 questions and showing the answers.  
4. A quick walkthrough of the code: `api.py` (add_faq, ask, RAG) and `bot_ui.py` (calling the API).

This README and the code together give you everything needed to run and explain the StreamKar training bot.
