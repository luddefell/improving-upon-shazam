const indexButton = document.querySelector("#indexButton");
const catalogCount = document.querySelector("#catalogCount");
const trackList = document.querySelector("#trackList");
const caseForm = document.querySelector("#caseForm");
const statusBox = document.querySelector("#status");
const resultsBox = document.querySelector("#results");
const caseState = document.querySelector("#caseState");
const lensBox = document.querySelector("#lens");

let activeCaseId = null;

async function loadCatalog() {
  const response = await fetch("/api/catalog/tracks");
  const data = await response.json();
  catalogCount.textContent = `${data.count} indexed tracks`;
  trackList.innerHTML = data.tracks
    .slice(0, 24)
    .map((track) => {
      const duration = track.duration_seconds ? `${Math.round(track.duration_seconds)}s` : "duration unknown";
      return `<div class="track-row"><strong>${escapeHtml(track.title)}</strong><span>${duration} · ${track.fingerprints} hashes</span></div>`;
    })
    .join("");
}

indexButton.addEventListener("click", async () => {
  statusBox.textContent = "Indexing downloaded songs. This can take a little while.";
  indexButton.disabled = true;
  try {
    const response = await fetch("/api/catalog/index", { method: "POST" });
    const data = await response.json();
    statusBox.textContent = `${data.message} ${data.track_count} tracks, ${data.hash_count} unique hashes.`;
    await loadCatalog();
  } catch (error) {
    statusBox.textContent = `Indexing failed: ${error}`;
  } finally {
    indexButton.disabled = false;
  }
});

caseForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(caseForm);
  statusBox.textContent = "Running fingerprint match.";
  resultsBox.className = "results empty";
  resultsBox.textContent = "Processing...";
  lensBox.className = "lens empty";
  lensBox.textContent = "Select a result to analyze production clues.";

  const response = await fetch("/api/cases", { method: "POST", body: form });
  if (!response.ok) {
    const error = await response.json();
    resultsBox.textContent = error.detail || "Detection failed.";
    return;
  }
  const data = await response.json();
  activeCaseId = data.case_id;
  caseState.textContent = data.status.replace("_", " ");
  statusBox.textContent = `Extracted ${data.clip_fingerprints} clip fingerprints.`;
  renderResults(data.matches);
});

function renderResults(matches) {
  if (!matches.length) {
    resultsBox.className = "results empty";
    resultsBox.textContent = "No confident catalog match. Use clue capture or add more training songs.";
    return;
  }
  resultsBox.className = "results";
  resultsBox.innerHTML = matches
    .map((match, index) => {
      const evidence = match.evidence.map((line) => `<li>${escapeHtml(line)}</li>`).join("");
      return `
        <article class="result-card">
          <div class="result-title">
            <div>
              <strong>${index + 1}. ${escapeHtml(match.title)}</strong>
              <div class="meta">${escapeHtml(match.filename)}</div>
            </div>
            <span class="confidence">${Math.round(match.confidence * 100)}%</span>
          </div>
          <ul class="evidence">${evidence}</ul>
          <button class="primary" data-track-id="${match.track_id}">Open Producer Lens</button>
        </article>
      `;
    })
    .join("");

  resultsBox.querySelectorAll("button[data-track-id]").forEach((button) => {
    button.addEventListener("click", () => loadLens(button.dataset.trackId));
  });
}

async function loadLens(trackId) {
  if (!activeCaseId) return;
  lensBox.className = "lens empty";
  lensBox.textContent = "Analyzing track.";
  const response = await fetch(`/api/cases/${activeCaseId}/producer-lens?track_id=${trackId}`);
  const lens = await response.json();
  const bars = lens.energy_curve
    .map((value) => `<div class="bar" style="height:${Math.max(3, value * 90)}px"></div>`)
    .join("");
  const tags = [...lens.mood_tags, ...lens.genre_tags].map((tag) => `<span class="tag">${escapeHtml(tag)}</span>`).join("");
  const notes = lens.production_notes.map((note) => `<li>${escapeHtml(note)}</li>`).join("");
  lensBox.className = "lens";
  lensBox.innerHTML = `
    <div class="lens-grid">
      <div class="metric">Track<strong>${escapeHtml(lens.track_name)}</strong></div>
      <div class="metric">BPM<strong>${lens.bpm_estimate || "unknown"}</strong></div>
      <div class="metric">Key<strong>${escapeHtml(lens.key_estimate || "unknown")}</strong></div>
      <div class="metric">Duration<strong>${Math.round(lens.duration_seconds || 0)}s</strong></div>
    </div>
    <div class="bars">${bars}</div>
    <div class="tag-list">${tags}</div>
    <ul class="evidence">${notes}</ul>
  `;
}

function escapeHtml(value) {
  return String(value)
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#039;");
}

loadCatalog().catch(() => {
  catalogCount.textContent = "Catalog not indexed";
  trackList.innerHTML = "<div class='empty'>Click Index Training Songs to build the local training set.</div>";
});
