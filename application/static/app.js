const indexButton = document.querySelector("#indexButton");
const catalogCount = document.querySelector("#catalogCount");
const trackList = document.querySelector("#trackList");
const catalogForm = document.querySelector("#catalogForm");
const catalogStatus = document.querySelector("#catalogStatus");
const catalogStats = document.querySelector("#catalogStats");
const caseForm = document.querySelector("#caseForm");
const statusBox = document.querySelector("#status");
const resultsBox = document.querySelector("#results");
const caseState = document.querySelector("#caseState");
const lensBox = document.querySelector("#lens");
const clueForm = document.querySelector("#clueForm");
const clueState = document.querySelector("#clueState");
const clueStatus = document.querySelector("#clueStatus");
const caseHistory = document.querySelector("#caseHistory");

let activeCaseId = null;

async function loadCatalog() {
  const response = await fetch("/api/catalog/tracks");
  const data = await response.json();
  catalogCount.textContent = `${data.count} indexed tracks`;
  trackList.innerHTML = data.tracks
    .slice(0, 24)
    .map((track) => {
      const duration = track.duration_seconds ? `${Math.round(track.duration_seconds)}s` : "duration unknown";
      const source = track.source || "downloaded";
      return `<div class="track-row"><strong>${escapeHtml(track.display_title || track.title)}</strong><span>${source} · ${duration} · ${track.fingerprints} hashes</span></div>`;
    })
    .join("");
  await loadCatalogStats();
}

async function loadCatalogStats() {
  const response = await fetch("/api/catalog/stats");
  if (!response.ok) return;
  const stats = await response.json();
  catalogStats.innerHTML = `
    <div class="mini-metric"><span>Indexed</span><strong>${stats.indexed_tracks}/${stats.training_track_total}</strong></div>
    <div class="mini-metric"><span>Hashes</span><strong>${stats.unique_hashes.toLocaleString()}</strong></div>
    <div class="mini-metric"><span>Embeddings</span><strong>${stats.embedding_count} ${escapeHtml(stats.embedding_model || "")}</strong></div>
    <div class="mini-metric"><span>Window</span><strong>${stats.indexed_seconds_per_track}s</strong></div>
    <div class="mini-metric"><span>Index</span><strong>${stats.index_size_mb} MB</strong></div>
  `;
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

catalogForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const form = new FormData(catalogForm);
  catalogStatus.textContent = "Uploading reference track and refreshing the index.";
  const response = await fetch("/api/catalog/tracks", { method: "POST", body: form });
  if (!response.ok) {
    const error = await response.json();
    catalogStatus.textContent = error.detail || "Upload failed.";
    return;
  }
  const data = await response.json();
  catalogStatus.textContent = `${data.message} ${data.catalog.track_count} tracks indexed.`;
  catalogForm.reset();
  await loadCatalog();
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
  caseState.textContent = formatStatus(data.status);
  clueState.textContent = "Case ready";
  statusBox.textContent = `Extracted ${data.clip_fingerprints} clip fingerprints.`;
  renderResults(data.matches, data.status);
  renderCaseNotes(data.notes || []);
  await loadCases();
});

clueForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  if (!activeCaseId) {
    clueStatus.textContent = "Run detection before saving clues.";
    return;
  }
  const payload = Object.fromEntries(new FormData(clueForm).entries());
  const response = await fetch(`/api/cases/${activeCaseId}/clues`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  if (!response.ok) {
    clueStatus.textContent = "Could not save clues for this case.";
    return;
  }
  const data = await response.json();
  clueStatus.textContent = `${data.message} ${data.clues.length} clue set saved.`;
  clueForm.reset();
  renderResults(data.matches, data.status);
  renderCaseNotes(data.notes || []);
  renderClueSuggestions(data.clue_suggestions || []);
  await loadCases();
});

function renderResults(matches, status = "uncertain_match") {
  if (!matches.length) {
    resultsBox.className = "results empty";
    resultsBox.innerHTML = `
      <article class="result-card state-card no-match">
        <strong>No catalog match</strong>
        <p class="meta">No candidate collected enough aligned hashes. Save clues or upload the missing reference track.</p>
      </article>
    `;
    return;
  }
  resultsBox.className = "results";
  resultsBox.innerHTML = renderStateCard(status) + matches
    .map((match, index) => {
      const evidence = match.evidence.map((line) => `<li>${escapeHtml(line)}</li>`).join("");
      return `
        <article class="result-card">
          <div class="result-title">
            <div>
              <strong>${index + 1}. ${escapeHtml(match.display_title || match.title)}</strong>
              <div class="meta">${escapeHtml(match.filename)}</div>
            </div>
            <span class="score-stack">
              <span class="confidence">${formatPercent(match.confidence)} fingerprint</span>
              <span class="meta">${formatPercent(match.embedding_score)} embedding</span>
            </span>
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

function renderStateCard(status) {
  const state = {
    match_found: {
      title: "Match found",
      copy: "Fingerprint evidence is strong enough to treat the top candidate as identified.",
      className: "match-found",
    },
    uncertain_match: {
      title: "Uncertain match",
      copy: "There are candidates, but the evidence is below the match-found threshold. Add clues to investigate.",
      className: "uncertain-match",
    },
    no_match: {
      title: "No confident match",
      copy: "The catalog did not produce a strong candidate. Upload a reference track or save remembered clues.",
      className: "no-match",
    },
  }[status] || {
    title: "Case status",
    copy: "Review the evidence and continue the investigation.",
    className: "uncertain-match",
  };
  return `<article class="result-card state-card ${state.className}"><strong>${state.title}</strong><p class="meta">${state.copy}</p></article>`;
}

function renderCaseNotes(notes) {
  if (!notes.length) return;
  const noteList = notes.map((note) => `<li>${escapeHtml(note)}</li>`).join("");
  resultsBox.insertAdjacentHTML("beforeend", `<article class="result-card"><strong>Case Notes</strong><ul class="evidence">${noteList}</ul></article>`);
}

function renderClueSuggestions(suggestions) {
  if (!suggestions.length) return;
  const cards = suggestions
    .map((item, index) => {
      const evidence = item.evidence.map((line) => `<li>${escapeHtml(line)}</li>`).join("");
      return `
        <div class="suggestion-row">
          <div>
            <strong>${index + 1}. ${escapeHtml(item.display_title || item.title || "Unknown candidate")}</strong>
            <ul class="evidence">${evidence}</ul>
          </div>
          <span class="score-stack">
            <span class="confidence">${formatPercent(item.score)} final</span>
            <span class="meta">${formatPercent(item.embedding_score)} embedding</span>
          </span>
        </div>
      `;
    })
    .join("");
  resultsBox.insertAdjacentHTML("beforeend", `<article class="result-card"><strong>Clue Suggestions</strong>${cards}</article>`);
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
      <div class="metric">Track<strong>${escapeHtml(lens.display_title || lens.track_name)}</strong></div>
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

async function loadCases() {
  const response = await fetch("/api/cases");
  if (!response.ok) return;
  const data = await response.json();
  if (!data.cases.length) {
    caseHistory.className = "track-list empty";
    caseHistory.textContent = "No saved cases yet.";
    return;
  }
  caseHistory.className = "track-list";
  caseHistory.innerHTML = data.cases
    .map((item) => {
      const confidence = item.top_confidence == null ? "no match" : `${Math.round(item.top_confidence * 100)}%`;
      return `
        <button class="history-row" data-case-id="${item.case_id}">
          <strong>${escapeHtml(item.top_match || "Unresolved case")}</strong>
          <span>${escapeHtml(item.status)} · ${confidence} · ${item.clue_count} clue sets</span>
        </button>
      `;
    })
    .join("");
  caseHistory.querySelectorAll("button[data-case-id]").forEach((button) => {
    button.addEventListener("click", () => loadCase(button.dataset.caseId));
  });
}

async function loadCase(caseId) {
  const response = await fetch(`/api/cases/${caseId}`);
  if (!response.ok) return;
  const data = await response.json();
  activeCaseId = data.case_id;
  caseState.textContent = formatStatus(data.status);
  clueState.textContent = `${data.clues.length} clue sets`;
  statusBox.textContent = `Loaded saved case from ${new Date(data.created_at).toLocaleString()}.`;
  renderResults(data.matches, data.status);
  renderCaseNotes(data.notes || []);
  renderClueSuggestions(data.clue_suggestions || []);
}

function formatStatus(status) {
  return String(status || "unknown").replaceAll("_", " ");
}

function formatPercent(value) {
  return value == null ? "n/a" : `${Math.round(Number(value) * 100)}%`;
}

loadCatalog().catch(() => {
  catalogCount.textContent = "Catalog not indexed";
  trackList.innerHTML = "<div class='empty'>Click Index Training Songs to build the local training set.</div>";
});
loadCases().catch(() => {});
