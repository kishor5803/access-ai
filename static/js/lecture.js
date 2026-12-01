(() => {
 const btn = document.getElementById("ask-lecture");
 if (!btn) return;
 btn.addEventListener("click", async () => {
   const question = document.getElementById("lecture-question").value.trim();
   const answer = document.getElementById("lecture-answer");
   if (!question) { answer.textContent = "Enter a question first."; return; }
   answer.textContent = "Thinking…";
   const response = await fetch("/api/assistant", {method:"POST", headers:{"Content-Type":"application/json"}, body:JSON.stringify({text:window.ACCESS_LECTURE_TEXT || "", question})});
   const data = await response.json(); answer.textContent = data.answer || data.error || "No answer available.";
 });
})();
