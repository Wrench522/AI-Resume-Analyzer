const fileInput = document.getElementById("resume");
const fileName = document.getElementById("fileName");
if (fileInput) fileInput.addEventListener("change", () => {
  fileName.textContent = fileInput.files.length ? fileInput.files[0].name : "Choose a resume to upload";
});
const toggle = document.getElementById("themeToggle");
const savedTheme = localStorage.getItem("resumeiq-theme");
if (savedTheme === "dark") document.documentElement.dataset.theme = "dark";
if (toggle) toggle.addEventListener("click", () => {
  const dark = document.documentElement.dataset.theme !== "dark";
  document.documentElement.dataset.theme = dark ? "dark" : "light";
  localStorage.setItem("resumeiq-theme", dark ? "dark" : "light");
});
const drop = document.querySelector(".dropzone");
if (drop && fileInput) {
  ["dragenter", "dragover"].forEach(e => drop.addEventListener(e, ev => {ev.preventDefault(); drop.style.opacity = ".7";}));
  ["dragleave", "drop"].forEach(e => drop.addEventListener(e, ev => {ev.preventDefault(); drop.style.opacity = "1";}));
  drop.addEventListener("drop", ev => { if (ev.dataTransfer.files.length) {fileInput.files = ev.dataTransfer.files; fileInput.dispatchEvent(new Event("change"));}});
}
