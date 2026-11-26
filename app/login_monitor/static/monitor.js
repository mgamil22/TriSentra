const passphrase = document.querySelector("#passphrase");
const toggle = document.querySelector("#toggle-passphrase");

if (passphrase && toggle) {
  toggle.hidden = false;
  toggle.addEventListener("click", () => {
    const show = passphrase.type === "password";
    passphrase.type = show ? "text" : "password";
    toggle.textContent = show ? "Hide" : "Show";
  });
}

const canvas = document.querySelector("#activity");
const details = document.querySelector("#activity-data");
const ctx = canvas?.getContext("2d");

if (ctx && details) {
  const tooltip = document.querySelector("#chart-detail");
  const plot = canvas.parentElement;
  const rows = Array.from(details.querySelectorAll("tbody tr"), (row) => ({
    label: row.cells[0].textContent,
    successful: Number(row.cells[1].textContent),
    failed: Number(row.cells[2].textContent),
  }));
  const maxCount = Math.max(...rows.flatMap((row) => [row.successful, row.failed]));
  const step = Math.max(1, Math.ceil(maxCount / 4));
  const left = 34;
  const inset = 13;
  let selected = null;

  function drawChart() {
    const ratio = window.devicePixelRatio || 1;
    const width = canvas.clientWidth;
    const height = canvas.clientHeight;
    canvas.width = width * ratio;
    canvas.height = height * ratio;
    ctx.scale(ratio, ratio);
    const right = width - inset;
    const top = 12;
    const bottom = height - 25;
    const palette = getComputedStyle(document.documentElement);
    const x = (index) => left + index * (right - left) / (rows.length - 1);
    const y = (count) => bottom - count * (bottom - top) / (step * 4);
    ctx.font = "11px Segoe UI, sans-serif";
    ctx.fillStyle = palette.getPropertyValue("--muted");
    ctx.strokeStyle = palette.getPropertyValue("--line");
    for (let tick = 0; tick <= 4; tick += 1) {
      const position = y(tick * step);
      ctx.beginPath();
      ctx.moveTo(left, position);
      ctx.lineTo(right, position);
      ctx.stroke();
      ctx.textAlign = "right";
      ctx.fillText(tick * step, left - 7, position + 4);
    }
    const labelCount = Math.min(rows.length, width < 420 ? 4 : width < 680 ? 6 : 10);
    for (let tick = 0; tick < labelCount; tick += 1) {
      const index = Math.round(tick * (rows.length - 1) / (labelCount - 1));
      const label = rows.length === 7 ? rows[index].label.slice(0, 6) : rows[index].label.slice(-5);
      ctx.beginPath();
      ctx.moveTo(x(index), top);
      ctx.lineTo(x(index), bottom);
      ctx.stroke();
      ctx.textAlign = tick === 0 ? "left" : tick === labelCount - 1 ? "right" : "center";
      ctx.fillText(label, x(index), bottom + 16);
    }
    if (selected !== null) {
      ctx.beginPath();
      ctx.strokeStyle = palette.getPropertyValue("--muted");
      ctx.moveTo(x(selected), top);
      ctx.lineTo(x(selected), bottom);
      ctx.stroke();
    }
    for (const [key, color, dash] of [["successful", "--chart-success", []], ["failed", "--chart-failed", [5, 3]]]) {
      ctx.beginPath();
      ctx.strokeStyle = palette.getPropertyValue(color);
      ctx.lineWidth = 2.3;
      ctx.lineJoin = "round";
      ctx.setLineDash(dash);
      rows.forEach((row, index) => {
        if (index === 0) ctx.moveTo(x(index), y(row[key]));
        else ctx.lineTo(x(index), y(row[key]));
      });
      ctx.stroke();
      ctx.fillStyle = palette.getPropertyValue(color);
      rows.forEach((row, index) => {
        ctx.beginPath();
        ctx.arc(x(index), y(row[key]), index === selected ? 4.5 : 2.4, 0, 2 * Math.PI);
        ctx.fill();
      });
    }
  }

  function inspect(index) {
    if (selected === index) return;
    selected = index;
    tooltip.hidden = index === null;
    if (index !== null) {
      const row = rows[index];
      tooltip.textContent = row.label + " · " + row.successful + " successful · " + row.failed + " failed";
    }
    drawChart();
  }

  plot.hidden = false;
  document.querySelector(".legend").hidden = false;
  details.open = false;
  const inspectPointer = (event) => {
    const offset = event.clientX - canvas.getBoundingClientRect().left - left;
    const index = Math.round(offset * (rows.length - 1) / (canvas.clientWidth - left - inset));
    inspect(Math.min(rows.length - 1, Math.max(0, index)));
  };
  canvas.addEventListener("pointermove", inspectPointer);
  canvas.addEventListener("pointerdown", inspectPointer);
  canvas.addEventListener("pointerleave", () => {
    if (document.activeElement !== canvas) inspect(null);
  });
  canvas.addEventListener("blur", () => inspect(null));
  canvas.addEventListener("keydown", (event) => {
    if (event.key === "Escape") {
      inspect(null);
    } else if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
      event.preventDefault();
      const shift = event.key === "ArrowLeft" ? -1 : 1;
      const index = selected === null ? 0 : selected + shift;
      inspect(Math.min(rows.length - 1, Math.max(0, index)));
    }
  });
  new ResizeObserver(drawChart).observe(canvas);
  document.addEventListener("trisentra-theme-change", drawChart);
}
