const API = "http://127.0.0.1:8000";
const promptEl = document.getElementById("promptInput");
const providerEl = document.getElementById("provider");
const statusEl = document.getElementById("status");
const outputEl = document.getElementById("output");

document.getElementById("analyzeBtn").addEventListener("click", async () => {
  const prompt = promptEl.value.trim();
  if (!prompt) return (statusEl.textContent = "Enter a prompt first.");
  statusEl.textContent = "Analyzing...";
  try {
    const res = await fetch(`${API}/analyze`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(data.detail || "Analyze failed");
    statusEl.textContent = `Score: ${Number(data.overall_score).toFixed(1)}% (${data.grade})`;
  } catch (err) {
    statusEl.textContent = `Error: ${err.message}`;
  }
});

document.getElementById("optimizeBtn").addEventListener("click", async () => {
  const prompt = promptEl.value.trim();
  if (!prompt) return (statusEl.textContent = "Enter a prompt first.");
  statusEl.textContent = "Optimizing...";
  try {
    const res = await fetch(`${API}/optimize`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ prompt, provider: providerEl.value, quality_threshold: 70 }),
    });
    const data = await res.json();
    if (!res.ok) throw new Error(typeof data.detail === "string" ? data.detail : JSON.stringify(data.detail));
    outputEl.value = data.optimized_prompt || "";
    statusEl.textContent = `Optimized: ${Number(data.original_score).toFixed(1)}% -> ${Number(data.optimized_score).toFixed(1)}%`;
  } catch (err) {
    statusEl.textContent = `Error: ${err.message}`;
  }
});

document.getElementById("copyBtn").addEventListener("click", async () => {
  if (!outputEl.value) return;
  await navigator.clipboard.writeText(outputEl.value);
  statusEl.textContent = "Copied optimized prompt.";
});
