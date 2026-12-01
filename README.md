# ACCESS-AI
**Accessible Text-to-Speech & Speech-to-Text Classroom Assistant**

An advanced Flask-based prototype based on the uploaded BGSIT synopsis. It combines live browser speech captions, text-to-speech, OCR/document extraction, lecture storage, extractive NLP summaries, keyword extraction, revision questions and lecture PDF reports.

## 1. Requirements
- Windows 10/11, Python 3.10 or 3.11 recommended
- Chrome or Edge for browser speech recognition
- Microphone permission
- Optional: Tesseract OCR with English and Kannada language data
- Optional: faster-whisper for server-side audio transcription

## 2. Install on Windows
Open PowerShell in the project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
python app.py
```

Open http://127.0.0.1:5000

If PowerShell blocks activation:
```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

## 3. First login
The local database creates a demonstration administrator on first run:
- Email: `admin@accessai.local`
- Password: `ChangeMe123!`

**Immediately change/remove this demo account before any deployment or real use.** Create teacher and student accounts through Register. Admin can change roles under User Management.

## 4. Features and current implementation notes
- Live classroom: uses the browser Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition`). Language options are `en-IN` and `kn-IN`; actual Kannada recognition depends on browser/platform support. It is not guaranteed to work offline.
- Text-to-speech: uses browser `speechSynthesis`; available voices depend on installed operating-system/browser voices. Kannada voice availability varies.
- OCR: image OCR uses Tesseract. Install Tesseract separately and add its installation directory to PATH. Install Kannada trained data (`kan`) for Kannada OCR. PDF text extraction uses pypdf; scanned PDFs need OCR conversion in a future enhancement.
- DOCX: extracts paragraph text.
- NLP: current summarizer is lightweight extractive ranking, not a trained generative language model. It works locally and does not require an API.
- Lecture Q&A: retrieval-style matching against transcript sentences; it is not a general-purpose LLM.
- Whisper: optional server-side transcription endpoint. Install `faster-whisper` separately if needed; the model downloads on first use and can be slow on an 8 GB RAM laptop.
- Hardware: ESP32/OLED/vibration support is intentionally deferred. `hardware/` integration can be added in the next milestone.

## 5. Tesseract setup
Install Tesseract OCR for Windows and ensure `tesseract.exe` is on PATH. Verify:
```powershell
tesseract --version
tesseract --list-langs
```
The list should include `eng`; install `kan` language data for Kannada OCR. If Tesseract is installed in a custom location, configure `pytesseract.pytesseract.tesseract_cmd` in `modules/documents.py`.

## 6. Test checklist
1. Register a teacher and a student.
2. Sign in as admin and change the teacher account role to `teacher` if needed.
3. Sign in as teacher, create a lecture from Dashboard.
4. Open Live Classroom, allow microphone access, select English or Kannada and test captions.
5. Copy the captions into a lecture transcript using the lecture save workflow; see note below.
6. Upload a TXT/DOCX/PDF or image in Reading & OCR.
7. Test Read Aloud and adjust language/speed.
8. Open a lecture and test summary, keywords, questions and Q&A.
9. Download the lecture PDF report.
10. Test role restrictions using student and teacher accounts.

## 7. Known next-step improvements
The current release is a runnable foundation, not a validated production assistive device. Before institutional deployment:
- Add CSRF protection, rate limiting, email verification, password reset and audit logs.
- Replace demo admin bootstrap with a one-time secure CLI command.
- Add ownership checks and per-user access policy for all document/report routes.
- Add server-side upload malware scanning, file size/type validation and randomized filenames.
- Add real persistent storage (PostgreSQL) and durable file storage for hosted deployment.
- Implement a WebSocket lecture room so multiple students receive the same teacher captions.
- Implement robust browser microphone capture and reliable transcript save API.
- Test Kannada ASR/TTS/OCR with native speakers and assistive technology users.
- Add explicit consent, retention controls and privacy notices for classroom audio.

## 8. Deployment
### Render
1. Push the project to a GitHub repository.
2. In Render, create a Web Service connected to that repository.
3. Build command: `pip install -r requirements.txt`
4. Start command: `gunicorn app:app`
5. Add environment variable `SECRET_KEY` with a long random secret.
6. Add a persistent disk and set `DATABASE_PATH` and `UPLOAD_FOLDER` to paths on that disk if you need data to survive redeploys.
7. Do not rely on the default local SQLite filesystem for production data; use managed PostgreSQL for multi-user deployment.

### Local production run
```powershell
gunicorn app:app
```
On Windows, use the Flask development server for local testing; Gunicorn is intended for Linux-based hosting.

## 9. Important security note\nThis is an academic prototype. Do not expose it publicly with the demo admin password or without adding CSRF protection, secure session settings, upload scanning, HTTPS, database backups and a persistent database. Set a unique SECRET_KEY in the hosting environment.\n\n## 10. Synopsis mapping
- STT: live captions and optional Whisper transcription.
- TTS: browser speech synthesis.
- OCR: Tesseract image OCR and PDF/DOCX/TXT extraction.
- NLP: lecture summaries, keywords and revision questions.
- Hardware requirements: laptop/microphone now; ESP32, display, vibration motor and buttons in later phase.
