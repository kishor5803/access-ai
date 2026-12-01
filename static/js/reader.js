(() => {
  const text = document.getElementById("reading-text");
  if (!text) return;

  const status = document.getElementById("tts-status");
  const speakBtn = document.getElementById("speak-text");
  const pauseBtn = document.getElementById("pause-text");
  const stopBtn = document.getElementById("stop-text");
  const langSelect = document.getElementById("tts-language");
  const speedInput = document.getElementById("tts-speed");

  let currentAudio = null;
  let currentUrl = null;
  let playbackId = 0;
  let suppressSpeechError = false;

  function resetPauseButton() {
    pauseBtn.textContent = "Pause";
  }

  function stopPlayback(updateStatus = true) {
    playbackId += 1;
    resetPauseButton();

    if (currentAudio) {
      currentAudio.onended = null;
      currentAudio.onerror = null;
      currentAudio.pause();
      currentAudio = null;
    }
    if (currentUrl) {
      URL.revokeObjectURL(currentUrl);
      currentUrl = null;
    }
    if ("speechSynthesis" in window && (speechSynthesis.speaking || speechSynthesis.pending || speechSynthesis.paused)) {
      suppressSpeechError = true;
      speechSynthesis.cancel();
      setTimeout(() => { suppressSpeechError = false; }, 150);
    }
    if (updateStatus) {
      status.textContent = "Playback stopped.";
    }
  }

  function loadVoices() {
    return new Promise(resolve => {
      if (!("speechSynthesis" in window)) {
        resolve([]);
        return;
      }
      const existing = speechSynthesis.getVoices();
      if (existing.length) {
        resolve(existing);
        return;
      }
      let settled = false;
      const done = () => {
        if (settled) return;
        settled = true;
        speechSynthesis.removeEventListener("voiceschanged", done);
        resolve(speechSynthesis.getVoices());
      };
      speechSynthesis.addEventListener("voiceschanged", done);
      setTimeout(done, 400);
    });
  }

  function splitChunks(content, maxLen = 180) {
    const sentences = content.split(/(?<=[.!?।\n])\s+/);
    const chunks = [];
    let buffer = "";
    for (const part of sentences) {
      const piece = part.trim();
      if (!piece) continue;
      if (piece.length > maxLen) {
        if (buffer) { chunks.push(buffer); buffer = ""; }
        for (let i = 0; i < piece.length; i += maxLen) {
          chunks.push(piece.slice(i, i + maxLen));
        }
      } else if ((buffer + " " + piece).trim().length <= maxLen) {
        buffer = (buffer + " " + piece).trim();
      } else {
        if (buffer) chunks.push(buffer);
        buffer = piece;
      }
    }
    if (buffer) chunks.push(buffer);
    return chunks;
  }

  async function speakWithBrowser(content, lang, rate, myId) {
    if (!("speechSynthesis" in window)) {
      status.textContent = "Text-to-Speech is not supported by this browser.";
      return;
    }

    const voices = await loadVoices();
    if (myId !== playbackId) return;

    const target = lang.toLowerCase();
    const prefix = target.slice(0, 2);
    const voice = voices.find(v => v.lang.toLowerCase() === target)
      || voices.find(v => v.lang.toLowerCase().startsWith(prefix));

    if (prefix === "kn" && !voice) {
      status.textContent = "No Kannada browser voice is installed offline. Connect to the internet for neural Kannada TTS or install the Windows Kannada speech pack.";
      return;
    }

    const chunks = splitChunks(content);
    let idx = 0;

    function nextChunk() {
      if (myId !== playbackId) return;
      if (idx >= chunks.length) {
        resetPauseButton();
        status.textContent = "Finished reading.";
        return;
      }
      const utter = new SpeechSynthesisUtterance(chunks[idx++]);
      utter.lang = voice ? voice.lang : lang;
      utter.rate = rate;
      if (voice) utter.voice = voice;
      utter.onstart = () => {
        if (myId === playbackId) status.textContent = "Reading aloud…";
      };
      utter.onend = () => nextChunk();
      utter.onerror = event => {
        if (myId !== playbackId || suppressSpeechError) return;
        if (event.error === "canceled" || event.error === "interrupted") return;
        resetPauseButton();
        status.textContent = `Speech playback error (${event.error || "unavailable"}). Check installed voices.`;
      };
      speechSynthesis.speak(utter);
    }

    nextChunk();
  }

  async function speak() {
    const content = text.value.trim();
    if (!content) {
      status.textContent = "Enter or extract some text first.";
      return;
    }

    stopPlayback(false);
    const myId = playbackId;
    const lang = langSelect.value;
    const rate = Number(speedInput.value) || 1;

    status.textContent = "Preparing voice…";
    try {
      const response = await fetch("/api/tts", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ text: content, language: lang, speed: rate })
      });
      if (myId !== playbackId) return;
      if (!response.ok) throw new Error("Server TTS unavailable");

      const blob = await response.blob();
      if (myId !== playbackId) return;

      currentUrl = URL.createObjectURL(blob);
      const audio = new Audio(currentUrl);
      currentAudio = audio;
      audio.onplay = () => {
        if (myId === playbackId) status.textContent = "Reading aloud…";
      };
      audio.onended = () => {
        if (myId !== playbackId) return;
        resetPauseButton();
        if (currentUrl) { URL.revokeObjectURL(currentUrl); currentUrl = null; }
        currentAudio = null;
        status.textContent = "Finished reading.";
      };
      audio.onerror = () => {
        if (myId !== playbackId) return;
        speakWithBrowser(content, lang, rate, myId);
      };
      await audio.play();
    } catch (_err) {
      if (myId !== playbackId) return;
      await speakWithBrowser(content, lang, rate, myId);
    }
  }

  speakBtn.addEventListener("click", speak);

  pauseBtn.addEventListener("click", () => {
    if (currentAudio) {
      if (currentAudio.paused) {
        currentAudio.play();
        pauseBtn.textContent = "Pause";
        status.textContent = "Reading aloud…";
      } else {
        currentAudio.pause();
        pauseBtn.textContent = "Resume";
        status.textContent = "Paused.";
      }
      return;
    }
    if ("speechSynthesis" in window && speechSynthesis.speaking) {
      if (speechSynthesis.paused) {
        speechSynthesis.resume();
        pauseBtn.textContent = "Pause";
        status.textContent = "Reading aloud…";
      } else {
        speechSynthesis.pause();
        pauseBtn.textContent = "Resume";
        status.textContent = "Paused.";
      }
    }
  });

  stopBtn.addEventListener("click", () => stopPlayback(true));
})();
