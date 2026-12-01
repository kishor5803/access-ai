document.addEventListener("DOMContentLoaded", () => {
  document.querySelectorAll("[data-dismiss]").forEach(el => el.addEventListener("click", () => el.remove()));
});
