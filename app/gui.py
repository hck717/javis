from __future__ import annotations

import os
import threading
import webbrowser
from pathlib import Path

from fastapi import FastAPI, File, Form, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, StreamingResponse
import uvicorn

from app.config import settings
from app.memory.store import MemoryStore
from app.service import AssistantService
from app.speech.stt import transcribe_audio_bytes
from app.speech.tts import speak_text


GUI_PORT = int(os.environ.get("JAVIS_GUI_PORT", "8001"))
app = FastAPI(title="Javis Local UI", docs_url=None, redoc_url=None)
store = MemoryStore(settings.database_url)
schema_sql = Path(__file__).with_name("memory").joinpath("schema.sql").read_text(encoding="utf-8")
store.init_schema(schema_sql)
service = AssistantService(store)


HTML = """<!doctype html>
<html>
<head>
  <meta charset='utf-8' />
  <meta name='viewport' content='width=device-width, initial-scale=1' />
  <title>Javis</title>
  <style>
    :root { color-scheme: dark; }
    body { margin: 0; font-family: -apple-system, BlinkMacSystemFont, sans-serif; background: linear-gradient(180deg, #09111f, #0f172a 45%, #111827); color: #e2e8f0; }
    .wrap { max-width: 920px; margin: 0 auto; padding: 28px 18px 40px; }
    .hero { display: flex; justify-content: space-between; align-items: end; gap: 16px; flex-wrap: wrap; margin-bottom: 18px; }
    h1 { margin: 0; font-size: 48px; letter-spacing: -0.03em; }
    .sub { margin-top: 6px; color: #94a3b8; }
    .card { background: rgba(15, 23, 42, 0.86); border: 1px solid #1f2937; border-radius: 20px; padding: 18px; box-shadow: 0 18px 60px rgba(0,0,0,0.25); backdrop-filter: blur(10px); }
    input, button { border-radius: 14px; border: 1px solid #334155; background: #0b1220; color: #e2e8f0; padding: 12px 14px; }
    input { width: 100%; box-sizing: border-box; }
    textarea { width: 100%; min-height: 120px; box-sizing: border-box; border-radius: 14px; border: 1px solid #334155; background: #0b1220; color: #e2e8f0; padding: 12px 14px; }
    .row { display: flex; gap: 12px; flex-wrap: wrap; margin-top: 12px; }
    button { cursor: pointer; background: linear-gradient(135deg, #38bdf8, #0ea5e9); color: #00111f; font-weight: 700; }
    button.secondary { background: linear-gradient(135deg, #4ade80, #22c55e); }
    button.ghost { background: #111827; color: #cbd5e1; }
    .chat { margin-top: 18px; white-space: pre-wrap; line-height: 1.6; }
    .bubble { padding: 12px 14px; border-radius: 14px; margin-bottom: 12px; border: 1px solid #243244; }
    .user { background: rgba(56, 189, 248, 0.08); }
    .assistant { background: rgba(74, 222, 128, 0.08); }
    .muted { color: #94a3b8; }
    .pill { padding: 6px 10px; border-radius: 999px; background: #111827; border: 1px solid #243244; color: #cbd5e1; font-size: 12px; }
    #micStatus { margin-left: 8px; }
  </style>
</head>
<body>
  <div class='wrap'>
    <div class='hero'>
      <div>
        <h1>Javis</h1>
        <div class='sub'>Free, local-only voice assistant on your Mac.</div>
      </div>
      <div class='pill'>Port 8001</div>
    </div>

    <div class='card'>
      <div class='row' style='margin-top:0; align-items:center;'>
        <div class='pill'>Language</div>
        <select id='language' style='flex:1; min-width: 180px; border-radius: 14px; border: 1px solid #334155; background: #0b1220; color: #e2e8f0; padding: 12px 14px;'>
          <option value='en'>English</option>
          <option value='yue'>粵語 / Cantonese</option>
        </select>
      </div>
      <input id='message' placeholder='Type a message' />
      <div class='row' id='buttonRow'>
        <button id='btnSend'>Send</button>
        <button id='btnRecord' class='secondary'>Record voice</button>
        <button id='btnClear' class='ghost'>Clear</button>
        <button id='btnNewSession' class='ghost'>New Session</button>
        <button id='btnMemory' class='ghost'>Memory</button>
        <label class='pill'><input id='speak' type='checkbox' checked /> Speak reply</label>
        <span id='micStatus' class='muted'></span>
      </div>
      <input id='audio' type='file' accept='audio/*' style='display:none' />
      <div class='chat' id='chat'></div>
      <div id='memoryPanel' style='display:none; margin-top:12px; padding:12px; background:#1f2937; border-radius:14px;'>
        <div style='font-weight:700; margin-bottom:8px;'>Session Memory</div>
        <div id='memoryList' style='font-size:12px; line-height:1.6;'></div>
      </div>
    </div>
  </div>
  <script>
    console.log('Javis UI starting...');
    const sessionId = localStorage.getItem('javis.session') || crypto.randomUUID();
    localStorage.setItem('javis.session', sessionId);
    const chat = document.getElementById('chat');
    const message = document.getElementById('message');
    const speak = document.getElementById('speak');
    const language = document.getElementById('language');
    const micStatus = document.getElementById('micStatus');
    let mediaRecorder = null;
    let chunks = [];
    console.log('Elements loaded:', {chat, message, speak, language, micStatus});

    // Attach button handlers
    document.getElementById('btnSend').addEventListener('click', sendText);
    document.getElementById('btnRecord').addEventListener('click', () => toggleMic());
    document.getElementById('btnClear').addEventListener('click', () => clearChat());
    document.getElementById('btnNewSession').addEventListener('click', () => newSession());
    document.getElementById('btnMemory').addEventListener('click', () => toggleMemoryPanel());

    language.value = localStorage.getItem('javis.language') || 'en';
    language.addEventListener('change', () => localStorage.setItem('javis.language', language.value));

    function addBubble(role, text) {
      const div = document.createElement('div');
      div.className = 'bubble ' + role;
      div.textContent = (role === 'user' ? 'You: ' : 'Javis: ') + text;
      chat.appendChild(div);
      chat.scrollTop = chat.scrollHeight;
    }

    function clearChat() { chat.innerHTML = ''; }
    function newSession() { localStorage.removeItem('javis.session'); location.reload(); }
    function toggleTheme() {
      const root = document.documentElement;
      const isDark = root.style.colorScheme === 'dark';
      root.style.colorScheme = isDark ? 'light' : 'dark';
      document.body.style.background = isDark ? 'linear-gradient(180deg, #ffffff, #f1f5f9 45%, #f8fafc)' : 'linear-gradient(180deg, #09111f, #0f172a 45%, #111827)';
    }
    let showMemory = false;
    async function toggleMemoryPanel() {
      showMemory = !showMemory;
      const panel = document.getElementById('memoryPanel');
      if (!panel) return;
      panel.style.display = showMemory ? 'block' : 'none';
      if (showMemory) {
        const res = await fetch('/memory/list?session_id=' + sessionId);
        const data = await res.json();
        const list = document.getElementById('memoryList');
        if (list) {
          list.innerHTML = data.memories.map(m => '<div class="mem-item"><span class="mem-role">'+m.role+'</span><span class="mem-content">'+m.content.substring(0,80)+'</span><button onclick="delMem(\''+m.id+'\')">x</button></div>').join('');
        }
      }
    }
    async function delMem(id) {
      await fetch('/memory/' + id, { method: 'DELETE' });
      toggleMemoryPanel();
    }

    async function toggleRecordingFromShortcut() {
      micStatus.textContent = 'Shortcut activated';
      await toggleMic();
    }

    async function sendText() {
      const text = message.value.trim();
      if (!text) return;
      message.value = '';
      addBubble('user', text);
      micStatus.textContent = 'Thinking...';
      const form = new FormData();
      form.append('session_id', sessionId);
      form.append('message', text);
      form.append('language', language.value);
      const res = await fetch('/chat', { method: 'POST', body: form });
      if (!res.ok) {
        micStatus.textContent = 'Error: LLM unavailable';
        try { const err = await res.json(); addBubble('error', err.detail || 'LLM error'); } catch { addBubble('error', 'LLM error'); }
        return;
      }
      const data = await res.json();
      addBubble('assistant', data.reply);
      micStatus.textContent = 'Ready';
      if (speak.checked) {
        await fetch('/speak', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({ text: data.reply, language: language.value }) });
      }
    }

    async function toggleMic() {
      if (!navigator.mediaDevices || !window.MediaRecorder) {
        micStatus.textContent = 'Microphone recording not supported in this browser';
        return;
      }
      if (mediaRecorder && mediaRecorder.state === 'recording') {
        mediaRecorder.stop();
        micStatus.textContent = 'Stopping...';
        return;
      }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      chunks = [];
      mediaRecorder = new MediaRecorder(stream);
      mediaRecorder.ondataavailable = (e) => { if (e.data.size > 0) chunks.push(e.data); };
      mediaRecorder.onstop = async () => {
        const blob = new Blob(chunks, { type: mediaRecorder.mimeType || 'audio/webm' });
        const arrayBuffer = await blob.arrayBuffer();
        const audioCtx = new (window.AudioContext || window.webkitAudioContext)();
        const decoded = await audioCtx.decodeAudioData(arrayBuffer);
        const wavBlob = audioBufferToWav(decoded);
        const form = new FormData();
        form.append('session_id', sessionId);
        form.append('language', language.value);
        form.append('audio', wavBlob, 'voice.wav');
        micStatus.textContent = 'Transcribing...';
        const res = await fetch('/voice/respond', { method: 'POST', body: form });
        const data = await res.json();
        if (data.transcript) addBubble('user', data.transcript);
        addBubble('assistant', data.reply);
        micStatus.textContent = 'Ready';
      };
      mediaRecorder.start();
      micStatus.textContent = 'Recording... click again to stop';
    }

    function audioBufferToWav(buffer) {
      const numChannels = buffer.numberOfChannels;
      const sampleRate = buffer.sampleRate;
      const length = buffer.length * numChannels * 2 + 44;
      const arrayBuffer = new ArrayBuffer(length);
      const view = new DataView(arrayBuffer);
      let offset = 0;
      function writeString(str) {
        for (let i = 0; i < str.length; i++) view.setUint8(offset++, str.charCodeAt(i));
      }
      function writeUint32(value) { view.setUint32(offset, value, true); offset += 4; }
      function writeUint16(value) { view.setUint16(offset, value, true); offset += 2; }
      writeString('RIFF');
      writeUint32(36 + buffer.length * numChannels * 2);
      writeString('WAVE');
      writeString('fmt ');
      writeUint32(16);
      writeUint16(1);
      writeUint16(numChannels);
      writeUint32(sampleRate);
      writeUint32(sampleRate * numChannels * 2);
      writeUint16(numChannels * 2);
      writeUint16(16);
      writeString('data');
      writeUint32(buffer.length * numChannels * 2);
      const channels = [];
      for (let i = 0; i < numChannels; i++) channels.push(buffer.getChannelData(i));
      for (let i = 0; i < buffer.length; i++) {
        for (let ch = 0; ch < numChannels; ch++) {
          let sample = Math.max(-1, Math.min(1, channels[ch][i]));
          sample = sample < 0 ? sample * 0x8000 : sample * 0x7fff;
          view.setInt16(offset, sample, true);
          offset += 2;
        }
      }
      return new Blob([arrayBuffer], { type: 'audio/wav' });
    }

    document.addEventListener('keydown', (event) => {
      const key = event.key.toLowerCase();
      const hotkey = (event.metaKey || event.ctrlKey) && event.shiftKey && key === 'r';
      if (hotkey) {
        event.preventDefault();
        toggleRecordingFromShortcut();
      }
    });

    window.addEventListener('load', () => {
      const savedLanguage = localStorage.getItem('javis.language') || 'en';
      language.value = ['en', 'yue'].includes(savedLanguage) ? savedLanguage : 'en';
      micStatus.textContent = language.value === 'yue' ? 'Cantonese mode ready' : 'Ready';
    });
  </script>
</body>
</html>"""


@app.get("/", response_class=HTMLResponse)
def index() -> HTMLResponse:
    response = HTMLResponse(HTML)
    response.headers["Cache-Control"] = "no-store, no-cache, must-revalidate, max-age=0"
    response.headers["Pragma"] = "no-cache"
    return response


@app.post("/chat")
def chat(session_id: str = Form("desktop"), message: str = Form(...), language: str = Form("auto")) -> JSONResponse:
    language = "yue" if language == "yue" else "en"
    reply, _memory = service.chat(session_id, message, language=language)
    return JSONResponse({"session_id": session_id, "reply": reply})


@app.post("/voice/respond")
async def voice_respond(session_id: str = Form("desktop"), language: str = Form("auto"), audio: UploadFile = File(...)) -> JSONResponse:
    audio_bytes = await audio.read()
    suffix = Path(audio.filename or "audio.webm").suffix or ".webm"
    try:
        language = "yue" if language == "yue" else "en"
        transcript = transcribe_audio_bytes(audio_bytes, suffix=suffix, language=language)
    except Exception as exc:
        return JSONResponse({"error": f"transcription failed: {exc}"}, status_code=400)
    reply, _memory = service.chat(session_id, transcript, language=language)
    if os.environ.get("JAVIS_AUTO_SPEAK", "1") == "1":
        threading.Thread(target=speak_text, args=(reply, language), daemon=True).start()
    return JSONResponse({"session_id": session_id, "transcript": transcript, "reply": reply})


@app.get("/memory/list")
def list_memories(session_id: str) -> JSONResponse:
    memories = store.list_memories(session_id)
    return JSONResponse({"memories": memories})


@app.delete("/memory/{memory_id}")
def delete_memory(memory_id: str) -> JSONResponse:
    try:
        from sqlalchemy import text
        with store.engine.begin() as conn:
            conn.execute(text("delete from conversations where id = :id"), {"id": memory_id})
        return JSONResponse({"ok": True})
    except Exception as e:
        return JSONResponse({"error": str(e)}, status_code=400)


@app.get("/reminders")
def get_reminders(status: str = "pending") -> JSONResponse:
    reminders = store.get_reminders(status=status)
    return JSONResponse({"reminders": reminders})


@app.post("/reminders")
def add_reminder(title: str = Form(...), detail: str = Form(""), remind_at: str | None = Form(None)) -> JSONResponse:
    reminder_id = store.add_reminder(title, detail, remind_at)
    return JSONResponse({"ok": True, "id": reminder_id})


@app.post("/reminders/{reminder_id}/complete")
def complete_reminder(reminder_id: str) -> JSONResponse:
    store.complete_reminder(reminder_id)
    return JSONResponse({"ok": True})


@app.post("/warmup")
def warmup() -> JSONResponse:
    threading.Thread(target=lambda: transcribe_audio_bytes(b"dummy", suffix=".wav"), daemon=True).start()
    return JSONResponse({"ok": True})


@app.post("/speak")
def speak(payload: dict) -> JSONResponse:
    text = str(payload.get("text", ""))
    language = str(payload.get("language", "en"))
    language = "yue" if language == "yue" else "en"
    if text:
        threading.Thread(target=speak_text, args=(text, language), daemon=True).start()
    return JSONResponse({"ok": True})


def main() -> None:
    webbrowser.open(f"http://127.0.0.1:{GUI_PORT}")
    uvicorn.run(app, host="127.0.0.1", port=GUI_PORT, reload=False)


if __name__ == "__main__":
    main()
