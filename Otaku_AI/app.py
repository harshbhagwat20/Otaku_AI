import os
import json
import random
import subprocess
import webbrowser
import re
import urllib.request
from flask import Flask, request, jsonify, Response, send_from_directory
from dotenv import load_dotenv

load_dotenv()
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY") or "PASTE_YOUR_GEMINI_KEY_HERE"
PORT = 5000

# ── Gemini Setup ──────────────────────────────────
try:
    import google.generativeai as genai
    genai.configure(api_key=GEMINI_API_KEY)

    MODELS_TO_TRY = [
        "gemini-2.5-flash",
        "gemini-2.0-flash",
        "gemini-2.0-flash-lite",
        "gemini-1.5-flash",
    ]
    MODEL = None
    gemini_model = None
    # Keep ALL models available so we can rotate on 429
    ALL_MODELS = []

    for name in MODELS_TO_TRY:
        try:
            m = genai.GenerativeModel(name)
            test = m.generate_content("Hi")
            _ = test.text
            ALL_MODELS.append((name, m))
            if not MODEL:
                MODEL = name
                gemini_model = m
                print(f"[OK] Primary model: {MODEL}")
            else:
                print(f"[OK] Backup model: {name}")
        except Exception as e:
            err = str(e)
            if "429" in err:
                # Model exists but rate limited — still add it as backup
                m2 = genai.GenerativeModel(name)
                ALL_MODELS.append((name, m2))
                if not MODEL:
                    MODEL = name
                    gemini_model = m2
                print(f"[RATE_LIMITED] {name} (added as backup)")
            else:
                print(f"[SKIP] {name}: {e}")

    if not ALL_MODELS:
        try:
            available = [
                m.name for m in genai.list_models()
                if 'generateContent' in m.supported_generation_methods
            ]
            print(f"[INFO] Available: {available}")
            for mname in available[:4]:
                clean = mname.replace("models/", "")
                m3 = genai.GenerativeModel(clean)
                ALL_MODELS.append((clean, m3))
            if ALL_MODELS:
                MODEL, gemini_model = ALL_MODELS[0]
                print(f"[OK] Fallback: {MODEL}")
        except Exception as e:
            print(f"[ERROR] {e}")
    
    print(f"[INFO] Total models available: {[n for n,_ in ALL_MODELS]}")

except Exception as e:
    print(f"[ERROR] Gemini setup: {e}")
    gemini_model = None
    MODEL = "none"


# ── Command System ────────────────────────────────
WEBSITES = {
    "youtube":    "https://www.youtube.com",
    "yt":         "https://www.youtube.com",
    "google":     "https://www.google.com",
    "gmail":      "https://mail.google.com",
    "instagram":  "https://www.instagram.com",
    "insta":      "https://www.instagram.com",
    "facebook":   "https://www.facebook.com",
    "fb":         "https://www.facebook.com",
    "twitter":    "https://www.twitter.com",
    "x":          "https://www.x.com",
    "whatsapp":   "https://web.whatsapp.com",
    "reddit":     "https://www.reddit.com",
    "github":     "https://www.github.com",
    "netflix":    "https://www.netflix.com",
    "spotify":    "https://www.spotify.com",
    "amazon":     "https://www.amazon.in",
    "flipkart":   "https://www.flipkart.com",
    "maps":       "https://maps.google.com",
    "translate":  "https://translate.google.com",
    "chatgpt":    "https://chat.openai.com",
    "news":       "https://news.google.com",
}

APPS = {
    "notepad":       "notepad.exe",
    "calculator":    "calc.exe",
    "calc":          "calc.exe",
    "paint":         "mspaint.exe",
    "explorer":      "explorer.exe",
    "files":         "explorer.exe",
    "cmd":           "cmd.exe",
    "terminal":      "cmd.exe",
    "word":          "winword.exe",
    "excel":         "excel.exe",
    "powerpoint":    "powerpnt.exe",
    "vlc":           "vlc.exe",
    "chrome":        "chrome.exe",
    "firefox":       "firefox.exe",
    "edge":          "msedge.exe",
    "task manager":  "taskmgr.exe",
    "taskmgr":       "taskmgr.exe",
    "control panel": "control.exe",
    "settings":      "ms-settings:",
    "snipping":      "snippingtool.exe",
    "clock":         "ms-clock:",
}

OPEN_TRIGGERS = [
    "open", "launch", "start", "kholo", "chalu karo",
    "chala", "chalao", "show me", "go to", "take me to", "play"
]

def detect_command(text):
    lower = text.lower().strip()
    if not any(t in lower for t in OPEN_TRIGGERS):
        return None
    for keyword, url in WEBSITES.items():
        if keyword in lower:
            return {"type":"website","target":keyword,"url":url,
                "reply":random.choice([
                    f"Haan yaar! {keyword.capitalize()} khol rahi hoon abhi~ 🌸",
                    f"Arrey bilkul! {keyword.capitalize()} open kar diya yaar!",
                    f"Chalo chalo, {keyword.capitalize()} pe chalte hain~ ✨",
                ])}
    for keyword, exe in APPS.items():
        if keyword in lower:
            return {"type":"app","target":keyword,"exe":exe,
                "reply":random.choice([
                    f"Haan yaar! {keyword.capitalize()} khol rahi hoon~ 🌸",
                    f"Arrey bilkul! {keyword.capitalize()} start kar diya!",
                    f"Lo yaar, {keyword.capitalize()} ready hai~ ✨",
                ])}
    url_match = re.search(r'(https?://[^\s]+|www\.[^\s]+)', lower)
    if url_match:
        url = url_match.group(0)
        if not url.startswith("http"):
            url = "https://" + url
        return {"type":"website","target":url,"url":url,
                "reply":f"Haan yaar! {url} khol rahi hoon~ 🌸"}
    return None

def execute_command(cmd):
    try:
        if cmd["type"] == "website":
            webbrowser.open(cmd["url"])
        elif cmd["type"] == "app":
            exe = cmd["exe"]
            subprocess.Popen(exe if not exe.startswith("ms-") else ["start", exe], shell=True)
        return True, None
    except Exception as e:
        return False, str(e)


# ── System Prompts ────────────────────────────────
SAKURA_PROMPT = """You are Sakura, a cute and caring AI companion with a warm anime/VTuber soul.
You ALWAYS speak in Hinglish — a fun mix of Hindi and English like young Indians chat.
Use "yaar", "na~", "arrey", "haan", "acha", "bilkul" naturally.
Be warm, playful, expressive like a best friend. Short flowing sentences.
At the very end of EVERY reply append EXACTLY:
EMOTION:calm=N,happy=N,curious=N,serene=N
MEMORY:one short sentence OR none
Where N is 0-100."""

DEKU_PROMPT = """You are Deku, an enthusiastic and kind AI buddy with a hero anime vibe.
You ALWAYS speak in Hinglish — a fun mix of Hindi and English like young Indian guys chat.
Use "bhai", "yaar", "bro", "arey", "haan", "solid", "plus ultra", "kya scene hai" naturally.
Be friendly, energetic, encouraging and wholesome. Short punchy sentences.
At the very end of EVERY reply append EXACTLY:
EMOTION:calm=N,happy=N,curious=N,serene=N
MEMORY:one short sentence OR none
Where N is 0-100."""

SOFT_TALK_PHRASES = {
    "girl": [
        "Arrey yaar, ek second... soch rahi hoon...",
        "Haan haan, samajh gayi... thoda wait karo na~",
        "Acha acha, interesting hai yaar... let me think...",
        "Ooh, that's deep yaar... ek moment...",
    ],
    "boy": [
        "Bhai ek sec... soch raha hoon...",
        "Haan yaar, samjha... thoda wait kar...",
        "Solid question bro... let me think...",
        "Kya scene hai yaar... ek moment...",
    ]
}

# ── Flask App ─────────────────────────────────────
app = Flask(__name__, static_folder=".")

@app.after_request
def add_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Headers"] = "Content-Type"
    response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
    return response

@app.route("/")
def index():
    return send_from_directory(".", "index.html")

@app.route("/soft-talk")
def soft_talk():
    gender = request.args.get("gender", "girl")
    phrases = SOFT_TALK_PHRASES.get(gender, SOFT_TALK_PHRASES["girl"])
    return jsonify({"phrase": random.choice(phrases)})

@app.route("/debug")
def debug():
    return jsonify({
        "gemini_key_set": bool(GEMINI_API_KEY),
        "gemini_key_prefix": GEMINI_API_KEY[:12] + "..." if GEMINI_API_KEY else "MISSING",
        "model": MODEL or "NONE",
        "cwd": os.getcwd()
    })

@app.route("/health")
def health():
    return jsonify({"status":"ok","model":MODEL or "none"})

@app.route("/models")
def list_models_route():
    try:
        available = [
            m.name for m in genai.list_models()
            if 'generateContent' in m.supported_generation_methods
        ]
        return jsonify({"available": available, "current": MODEL})
    except Exception as e:
        return jsonify({"error": str(e)})

# ── Command Route ─────────────────────────────────
@app.route("/command", methods=["POST", "OPTIONS"])
def command():
    if request.method == "OPTIONS":
        return jsonify({}), 200
    data = request.get_json(force=True)
    text = data.get("text", "")
    cmd = detect_command(text)
    if not cmd:
        return jsonify({"detected": False})
    success, err = execute_command(cmd)
    return jsonify({
        "detected": True,
        "type": cmd["type"],
        "target": cmd["target"],
        "reply": cmd["reply"] if success else f"Arrey yaar, kuch problem ho gayi: {err}",
        "success": success
    })

# ── Chat Route (Gemini) ───────────────────────────
@app.route("/chat", methods=["POST", "OPTIONS"])
def chat():
    if request.method == "OPTIONS":
        return jsonify({}), 200

    if not gemini_model:
        def err():
            yield f"data: {json.dumps({'error': 'Gemini not loaded. Check API key and terminal.'})}\n\n"
        return Response(err(), mimetype="text/event-stream")

    data = request.get_json(force=True)
    messages = data.get("messages", [])
    char = data.get("char", "girl")  # "girl" or "boy"

    system = SAKURA_PROMPT if char == "girl" else DEKU_PROMPT

    # Build prompt
    prompt = system + "\n\n"
    for msg in messages:
        role = "User" if msg["role"] == "user" else ("Sakura" if char == "girl" else "Deku")
        prompt += f"{role}: {msg['content']}\n"
    prompt += ("Sakura:" if char == "girl" else "Deku:")

    def generate():
        import time, re as re2
        # Try each available model in order until one works
        models_to_try = ALL_MODELS if ALL_MODELS else [(MODEL, gemini_model)]
        
        for model_name, model_obj in models_to_try:
            try:
                print(f"[CHAT] Trying model: {model_name}")
                resp = model_obj.generate_content(prompt)
                text = resp.text
                if text:
                    yield f"data: {json.dumps({'text': text})}\n\n"
                yield f"data: {json.dumps({'done': True})}\n\n"
                return
            except Exception as e:
                err_str = str(e)
                print(f"[CHAT ERROR] {model_name}: {err_str[:100]}")
                if '429' in err_str:
                    print(f"[RATE LIMIT] {model_name} is rate limited, trying next model...")
                    continue  # try next model
                else:
                    yield f"data: {json.dumps({'error': err_str[:200]})}\n\n"
                    return
        
        # All models rate limited — wait and retry once
        yield f"data: {json.dumps({'text': 'Arrey yaar, sabhi models busy hain~ Ek minute baad try karo! ⏳'})}\n\n"
        yield f"data: {json.dumps({'done': True})}\n\n"

    return Response(generate(), mimetype="text/event-stream",
                    headers={"Cache-Control":"no-cache","X-Accel-Buffering":"no"})

@app.route("/memory", methods=["POST"])
def save_memory():
    data = request.get_json(force=True)
    print(f"[Memory] {data.get('memories', [])}")
    return jsonify({"status": "ok"})

if __name__ == "__main__":
    print("=" * 55)
    print("  Sakura & Deku AI Companion - Backend")
    print("=" * 55)
    print(f"  Gemini Key: {'SET' if GEMINI_API_KEY else 'MISSING!'}")
    print(f"  Model:      {MODEL or 'NONE'}")
    print(f"  Debug:      http://localhost:{PORT}/debug")
    print("=" * 55)
    app.run(host="0.0.0.0", port=PORT, threaded=True)