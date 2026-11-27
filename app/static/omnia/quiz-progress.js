(() => {
  const form = document.getElementById("awareness-quiz-form");
  if (!form) return;

  const progress = document.getElementById("quiz-progress");
  const bar = document.getElementById("quiz-progress-bar");
  const label = document.getElementById("quiz-progress-label");

  function updateProgress() {
    const answered = form.querySelectorAll('input[type="radio"]:checked').length;
    bar.value = answered;
    const message = `${answered} of ${bar.max} answered`;
    if (label.textContent !== message) label.textContent = message;
  }

  form.addEventListener("change", updateProgress);
  window.addEventListener("pageshow", updateProgress);
  updateProgress();
  progress.hidden = false;
})();
