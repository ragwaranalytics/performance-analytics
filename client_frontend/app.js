"use strict";
const form = document.querySelector("#scope");
const service = document.querySelector("#service");
const status = document.querySelector("#status");
const preview = document.querySelector("#preview");
const brief = document.querySelector("#brief");
const email = document.querySelector("#email");
const copy = document.querySelector("#copy");
const contact = "reggy.otieno@gmail.com";

function resetPreview() {
  preview.hidden = true;
  brief.value = "";
  email.href = "mailto:" + contact;
  status.textContent = "";
}
document.querySelectorAll("[data-service]").forEach(link => {
  link.addEventListener("click", () => {
    service.value = link.dataset.service;
    resetPreview();
  });
});
form.addEventListener("input", resetPreview);
form.addEventListener("submit", event => {
  event.preventDefault();
  if (!form.reportValidity()) return;
  const text = [
    "Ragwar Analytics — engagement inquiry",
    "Service: " + service.selectedOptions[0].textContent,
    "Organization type: " + document.querySelector("#organization").value,
    "Review period: " + document.querySelector("#period").value,
    "Objective: " + (document.querySelector("#objective").value.trim() || "To be discussed"),
    "Please advise on scope, acceptance criteria, independence and secure data exchange."
  ].join("\n");
  brief.value = text;
  email.href = "mailto:" + contact + "?subject=" + encodeURIComponent("Ragwar Analytics engagement inquiry") + "&body=" + encodeURIComponent(text);
  preview.hidden = false;
  status.textContent = "Brief prepared locally. Review, copy or open an email draft.";
});
copy.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(brief.value);
    status.textContent = "Brief copied.";
  } catch {
    brief.focus();
    brief.select();
    status.textContent = "Select and copy the brief manually.";
  }
});
