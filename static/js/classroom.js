(() => {
 const output = document.getElementById("caption-output");
 if (!output) return;
 const start = document.getElementById("start-recognition"), stop = document.getElementById("stop-recognition");
 const status = document.getElementById("speech-status");
 const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
 let recognition, finalText = "";
 if (!SpeechRecognition) {
   status.textContent = "Live browser speech recognition is not available. Try the latest Chrome or Edge browser.";
   start.disabled = true; return;
 }
 recognition = new SpeechRecognition();
 recognition.continuous = true; recognition.interimResults = true;
 recognition.onstart = () => { status.textContent = "Listening… speak clearly into your microphone."; start.disabled = true; stop.disabled = false; };
 recognition.onerror = e => { status.textContent = "Speech recognition error: " + e.error + ". Check microphone permission and network support."; };
 recognition.onend = () => { start.disabled = false; stop.disabled = true; };
 recognition.onresult = event => {
   let interim = "";
   for (let i = event.resultIndex; i < event.results.length; i++) {
     const part = event.results[i][0].transcript;
     if (event.results[i].isFinal) finalText += part + " ";
     else interim += part;
   }
   output.textContent = (finalText + interim).trim() || "Listening…";
 };
 start.addEventListener("click", () => { recognition.lang = document.getElementById("speech-language").value; try { recognition.start(); } catch(e) { status.textContent = "Recognition is already starting."; } });
 stop.addEventListener("click", () => recognition.stop());
 document.getElementById("clear-captions").addEventListener("click", () => { finalText = ""; output.textContent = ""; });
 document.getElementById("copy-captions").addEventListener("click", async () => { await navigator.clipboard.writeText(finalText.trim()); status.textContent = "Final captions copied."; });
 document.getElementById("caption-size").addEventListener("input", e => output.style.fontSize = e.target.value + "px");
 document.getElementById("high-contrast").addEventListener("change", e => output.classList.toggle("contrast", e.target.checked));
 document.getElementById("save-live-lecture").addEventListener("click", async () => {
   if (!finalText.trim()) { status.textContent = "Capture some speech before saving."; return; }
   const title = document.getElementById("live-title").value.trim() || "Live classroom lecture";
   const lang = document.getElementById("speech-language").value;
   status.textContent = "Saving lecture…";
   try {
     const response = await fetch("/api/lectures", {
       method: "POST", headers: {"Content-Type":"application/json"},
       body: JSON.stringify({title, language: lang, transcript: finalText.trim()})
     });
     const data = await response.json();
     if (!response.ok) throw new Error(data.error || "Could not save lecture.");
     status.textContent = "Lecture saved. Opening your lecture workspace…";
     window.location.href = data.redirect;
   } catch (error) { status.textContent = error.message; }
 });
})();
