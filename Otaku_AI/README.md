# 🌸 Sakura AI Companion — Full Stack

A beautiful local AI companion with a Python Flask backend + animated HTML frontend.

---

## 📁 Files

```
sakura_backend/
├── app.py        ← Python Flask backend (API server)
├── index.html    ← Frontend (open in browser)
└── README.md     ← This file
```

---

## 🚀 Quick Start

### Step 1 — Set your Anthropic API Key

**Option A:** Edit `app.py` line 17:
```python
ANTHROPIC_API_KEY = "sk-ant-your-key-here"
```

**Option B:** Set as environment variable (recommended):
```bash
# Windows
set ANTHROPIC_API_KEY=sk-ant-your-key-here

# Mac / Linux
export ANTHROPIC_API_KEY=sk-ant-your-key-here
```

### Step 2 — Install Flask (if not installed)
```bash
pip install flask
```

### Step 3 — Run the backend
```bash
python app.py
```
You should see:
```
═══════════════════════════════════════════════════════
  🌸  Sakura AI Companion — Backend Starting  🌸
═══════════════════════════════════════════════════════
  ✅  Server running at http://localhost:5000
═══════════════════════════════════════════════════════
```

### Step 4 — Open the frontend
Open `index.html` in your browser.  
The status panel will show **"Backend: Python Flask ✅"** when connected.

---

## ✨ Features

| Feature | Description |
|---|---|
| 🌸 Real photo avatar | Your uploaded image, animated |
| 💬 Streaming replies | Tokens appear as Sakura types |
| 🗣️ Soft talk | Sakura speaks gently while thinking |
| 📊 Live emotions | Bars update after every reply |
| 🧠 Memory panel | Grows as Sakura learns about you |
| 🌸 Falling petals | Animated cherry blossoms |
| ⚡ Flask backend | Handles API calls + streaming SSE |
| 🔄 Health check | Frontend shows backend status |

---

## 🔧 Backend Endpoints

| Endpoint | Method | Description |
|---|---|---|
| `GET /` | GET | Serves index.html |
| `GET /soft-talk` | GET | Returns a random soft phrase |
| `POST /chat` | POST | Streams Sakura's reply (SSE) |
| `POST /memory` | POST | Receives memory updates |

---

## 💡 Tips

- Press **Enter** to send, **Shift+Enter** for new line
- Sakura shows soft talk bubbles on her avatar while thinking
- Memories persist in the session (extend `app.py` to save to file/DB)
- Change `MODEL` in `app.py` to use a different Claude model