/* SEO Audit Dashboard – client-side interactivity */

document.addEventListener("DOMContentLoaded", () => {
  /* ── Animate progress bars from 0 to their target width ─── */
  const animateBars = () => {
    document.querySelectorAll(".bar-fill[data-target]").forEach((bar) => {
      // bars start at 0 via CSS; trigger the transition by setting width
      bar.style.width = bar.dataset.target + "%";
    });
  };

  // Small delay so the transition is visible on page load
  requestAnimationFrame(() => setTimeout(animateBars, 100));

  /* ── Analyse-form: show spinner & disable button on submit ─ */
  const form = document.getElementById("auditForm");
  if (form) {
    form.addEventListener("submit", (e) => {
      const urlInput = document.getElementById("urlInput");
      const btn = document.getElementById("analyseBtn");
      const label = btn?.querySelector(".btn-label");
      const spinner = btn?.querySelector(".btn-spinner");

      const raw = urlInput?.value.trim();
      if (!raw) return; // let HTML5 validation handle it

      if (btn) btn.disabled = true;
      if (label) label.textContent = "Analysing…";
      if (spinner) spinner.classList.remove("hidden");
    });
  }

  /* ── Smooth-scroll the score-hero ring animation on report ─ */
  const ring = document.querySelector(".ring-fill");
  if (ring) {
    // Read the target dasharray set inline (e.g. "283.7 326.7")
    const target = ring.getAttribute("stroke-dasharray");
    ring.setAttribute("stroke-dasharray", "0 326.7");
    requestAnimationFrame(() =>
      setTimeout(() => ring.setAttribute("stroke-dasharray", target), 80)
    );
  }

  /* ── Collapsible internal-link list (if present) ────────── */
  document.querySelectorAll(".toggle-links").forEach((btn) => {
    btn.addEventListener("click", () => {
      const target = document.getElementById(btn.dataset.target);
      if (!target) return;
      const hidden = target.style.display === "none" || !target.style.display;
      target.style.display = hidden ? "block" : "none";
      btn.textContent = hidden ? "Hide links ▲" : "Show links ▼";
    });
  });
});
