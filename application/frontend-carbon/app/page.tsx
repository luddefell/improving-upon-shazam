"use client";

import { FormEvent, useEffect, useMemo, useState } from "react";
import {
  Button,
  FileUploaderDropContainer,
  Header,
  HeaderName,
  InlineNotification,
  ProgressIndicator,
  ProgressStep,
  Tag,
  TextArea,
  TextInput,
  Tile,
} from "@carbon/react";
import { Add, Analytics, ArrowRight, CloudUpload, Search, WatsonHealthStatusResolved } from "@carbon/icons-react";

import { apiGet, apiPostForm, apiPostJson } from "../lib/api";

type CatalogStats = {
  indexed_tracks: number;
  training_track_total: number;
  unique_hashes: number;
  embedding_count: number;
  embedding_model?: string;
  semantic_embedding_count?: number;
  semantic_model?: string;
  indexed_seconds_per_track: number;
  index_size_mb: number;
  active_runtime_model?: string;
  needs_model_reindex?: boolean;
};

type ModelStatus = {
  key: string;
  name: string;
  model_id: string;
  provider: string;
  state: string;
  available: boolean;
  active: boolean;
  role: string;
  dimensions: number;
  capabilities: string[];
  reason?: string;
  license?: string;
  paper?: string;
};

type ModelRegistry = {
  focus: string;
  active_model: string;
  runtime: ModelStatus;
  models: ModelStatus[];
  ensemble: { name: string; dimensions: number; strategy: string; active_models: string[] };
  hardware_profile: { recommended: string; precision: string };
};

type MusicProfile = {
  model: string;
  method: string;
  groups: Record<string, { label: string; score: number }[]>;
  disclaimer: string;
};

type Match = {
  track_id: string;
  title: string;
  display_title?: string;
  filename: string;
  confidence: number;
  embedding_score?: number | null;
  semantic_clue_score?: number | null;
  semantic_model?: string;
  embedding_model?: string;
  mert_score?: number | null;
  muq_score?: number | null;
  clap_score?: number | null;
  evidence: string[];
};

type Suggestion = {
  track_id: string;
  display_title?: string;
  title: string;
  score: number;
  fingerprint_score?: number;
  clue_score?: number;
  embedding_score?: number | null;
  semantic_clue_score?: number | null;
  semantic_model?: string;
  evidence: string[];
};

type CaseRecord = {
  case_id: string;
  status: string;
  original_filename?: string;
  clip_fingerprints: number;
  matches: Match[];
  notes?: string[];
  clue_suggestions?: Suggestion[];
  music_understanding?: MusicProfile | null;
  model_registry?: ModelRegistry;
};

type CaseSummary = {
  case_id: string;
  created_at: string;
  status: string;
  original_filename?: string;
  top_match?: string;
  top_confidence?: number;
  clue_count: number;
};

type Lens = {
  track_id?: string;
  display_title?: string;
  track_name: string;
  bpm_estimate?: number;
  key_estimate?: string;
  duration_seconds?: number;
  energy_curve: number[];
  mood_tags: string[];
  genre_tags: string[];
  production_notes: string[];
};

type Notice = {
  kind: "info" | "success" | "warning" | "error";
  title: string;
  text: string;
};

type BusyAction = "index" | "detect" | "reference" | "clues" | "lens" | null;

const signalBars = [34, 62, 44, 82, 54, 96, 46, 72, 38, 88, 58, 100, 70, 42, 78, 50, 92, 60, 36, 74, 48, 86, 56, 68];

const guidedDemoCase: CaseRecord = {
  case_id: "guided-demo",
  status: "match_found",
  original_filename: "phone-recording-demo.wav",
  clip_fingerprints: 2847,
  matches: [
    {
      track_id: "demo-afterglow",
      title: "Afterglow",
      display_title: "Midnight Archive — Afterglow",
      filename: "Midnight Archive - Afterglow.wav",
      confidence: 0.94,
      embedding_score: 0.88,
      mert_score: 0.91,
      muq_score: 0.86,
      clap_score: 0.88,
      embedding_model: "laion/clap-htsat-unfused",
      evidence: [
        "1,126 hashes agree on one time offset.",
        "92.4% of aligned hits support the strongest timing cluster.",
        "CLAP music representation similarity is 88%.",
      ],
    },
    {
      track_id: "demo-blue-hour",
      title: "Blue Hour",
      display_title: "Signal Garden — Blue Hour",
      filename: "Signal Garden - Blue Hour.wav",
      confidence: 0.47,
      embedding_score: 0.71,
      mert_score: 0.73,
      muq_score: 0.69,
      clap_score: 0.71,
      embedding_model: "laion/clap-htsat-unfused",
      evidence: [
        "318 hashes agree on one time offset.",
        "The spectral profile is similar, but timing agreement is weak.",
      ],
    },
    {
      track_id: "demo-low-tide",
      title: "Low Tide",
      display_title: "North Window — Low Tide",
      filename: "North Window - Low Tide.wav",
      confidence: 0.29,
      embedding_score: 0.64,
      mert_score: 0.66,
      muq_score: 0.63,
      clap_score: 0.64,
      embedding_model: "laion/clap-htsat-unfused",
      evidence: [
        "The candidate shares a low-energy tonal profile.",
        "Constellation alignment stays below the identification threshold.",
      ],
    },
  ],
  music_understanding: {
    model: "laion/clap-htsat-unfused",
    method: "zero-shot audio-text similarity",
    groups: {
      mood: [{ label: "nocturnal", score: 0.72 }, { label: "melancholic", score: 0.19 }],
      instrumentation: [{ label: "synthesizer", score: 0.66 }, { label: "vocals", score: 0.21 }],
      genre: [{ label: "electronic", score: 0.61 }, { label: "pop", score: 0.27 }],
      production: [{ label: "cinematic", score: 0.58 }, { label: "dense", score: 0.25 }],
    },
    disclaimer: "Guided sample scores are relative to the prompt set.",
  },
  clue_suggestions: [
    {
      track_id: "demo-afterglow",
      title: "Afterglow",
      display_title: "Midnight Archive — Afterglow",
      score: 0.92,
      fingerprint_score: 0.94,
      clue_score: 0.84,
      embedding_score: 0.88,
      semantic_clue_score: 0.91,
      evidence: ["The remembered nocturnal mood aligns with the track profile."],
    },
    {
      track_id: "demo-blue-hour",
      title: "Blue Hour",
      display_title: "Signal Garden — Blue Hour",
      score: 0.62,
      fingerprint_score: 0.47,
      clue_score: 0.68,
      embedding_score: 0.71,
      semantic_clue_score: 0.66,
      evidence: ["Mood descriptors overlap, but timing evidence stays weak."],
    },
  ],
  notes: ["Guided sample data — use a real audio upload to exercise the live engine."],
};

const guidedDemoLens: Lens = {
  track_id: "demo-afterglow",
  display_title: "Midnight Archive — Afterglow",
  track_name: "Afterglow",
  bpm_estimate: 104,
  key_estimate: "F♯ minor",
  duration_seconds: 221,
  energy_curve: [0.18, 0.22, 0.28, 0.34, 0.49, 0.62, 0.73, 0.81, 0.68, 0.56, 0.71, 0.88, 0.93, 0.76, 0.58, 0.32],
  mood_tags: ["nocturnal", "driving", "cinematic"],
  genre_tags: ["electronic", "alt-pop"],
  production_notes: [
    "A restrained intro creates headroom for the first chorus lift.",
    "The energy crest arrives in the final third, suggesting a long-form build.",
    "Stable tonal center and a four-on-the-floor pulse support the cinematic, driving character.",
  ],
};

export default function Page() {
  const [stats, setStats] = useState<CatalogStats | null>(null);
  const [models, setModels] = useState<ModelRegistry | null>(null);
  const [clipFile, setClipFile] = useState<File | null>(null);
  const [referenceFile, setReferenceFile] = useState<File | null>(null);
  const [activeCase, setActiveCase] = useState<CaseRecord | null>(null);
  const [recentCases, setRecentCases] = useState<CaseSummary[]>([]);
  const [lens, setLens] = useState<Lens | null>(null);
  const [selectedTrackId, setSelectedTrackId] = useState<string | null>(null);
  const [notice, setNotice] = useState<Notice>({
    kind: "info",
    title: "Workbench ready",
    text: "Choose a mystery clip to start a new investigation.",
  });
  const [memory, setMemory] = useState("");
  const [mood, setMood] = useState("");
  const [era, setEra] = useState("");
  const [lyrics, setLyrics] = useState("");
  const [busyAction, setBusyAction] = useState<BusyAction>(null);

  useEffect(() => {
    Promise.all([refreshStats(), refreshModels(), refreshCases()]).catch(() =>
      setNotice({
        kind: "warning",
        title: "API offline",
        text: "Start the FastAPI service on port 8000, then refresh this page.",
      }),
    );
  }, []);

  const currentStep = useMemo(() => {
    if (lens) return 3;
    if (activeCase?.clue_suggestions?.length) return 2;
    if (activeCase) return 1;
    return 0;
  }, [activeCase, lens]);

  const catalogCoverage = stats?.training_track_total
    ? Math.round((stats.indexed_tracks / stats.training_track_total) * 100)
    : 0;
  const isGuidedDemo = activeCase?.case_id === guidedDemoCase.case_id;

  async function refreshStats() {
    const nextStats = await apiGet<CatalogStats>("/api/catalog/stats");
    setStats(nextStats);
  }

  async function refreshModels() {
    const registry = await apiGet<ModelRegistry>("/api/models");
    setModels(registry);
  }

  async function refreshCases() {
    const data = await apiGet<{ cases: CaseSummary[] }>("/api/cases");
    setRecentCases(data.cases);
  }

  async function indexCatalog() {
    setBusyAction("index");
    setNotice({ kind: "info", title: "Embedding the catalog", text: "Encoding each track in the active music-model space, then generating identity hashes." });
    try {
      await apiPostJson("/api/catalog/index", {});
      await refreshStats();
      setNotice({ kind: "success", title: "Model index ready", text: "The local catalog now carries learned music representations and identity fingerprints." });
    } catch (error) {
      setNotice({ kind: "error", title: "Indexing failed", text: errorMessage(error) });
    } finally {
      setBusyAction(null);
    }
  }

  async function uploadReference(event: FormEvent) {
    event.preventDefault();
    if (!referenceFile) return;
    const form = new FormData();
    form.append("file", referenceFile);
    setBusyAction("reference");
    try {
      await apiPostForm("/api/catalog/tracks", form);
      await refreshStats();
      setReferenceFile(null);
      setNotice({ kind: "success", title: "Reference added", text: "The track is now available to the matching engine." });
    } catch (error) {
      setNotice({ kind: "error", title: "Upload failed", text: errorMessage(error) });
    } finally {
      setBusyAction(null);
    }
  }

  async function runDetection(event: FormEvent) {
    event.preventDefault();
    if (!clipFile) return;
    const form = new FormData();
    form.append("file", clipFile);
    setBusyAction("detect");
    setLens(null);
    setSelectedTrackId(null);
    setNotice({ kind: "info", title: "Understanding the music", text: "Encoding the clip with CLAP, comparing learned representations, and checking recording identity." });
    try {
      const record = await apiPostForm<CaseRecord>("/api/cases", form);
      setActiveCase(record);
      setNotice({
        kind: record.status === "match_found" ? "success" : "warning",
        title: record.status === "match_found" ? "Evidence collected" : "More evidence needed",
        text: `${record.clip_fingerprints.toLocaleString()} clip fingerprints extracted.`,
      });
      await refreshCases();
    } catch (error) {
      setNotice({ kind: "error", title: "Detection failed", text: errorMessage(error) });
    } finally {
      setBusyAction(null);
    }
  }

  async function saveClues(event: FormEvent) {
    event.preventDefault();
    if (!activeCase || !hasClueInput(memory, mood, era, lyrics)) return;
    setBusyAction("clues");
    try {
      const record = await apiPostJson<CaseRecord>(`/api/cases/${activeCase.case_id}/clues`, {
        memory,
        mood,
        era,
        lyrics,
      });
      setActiveCase(record);
      setMemory("");
      setMood("");
      setEra("");
      setLyrics("");
      setNotice({ kind: "success", title: "Clues saved", text: "Clues saved and current candidates reranked." });
      await refreshCases();
    } catch (error) {
      setNotice({ kind: "error", title: "Clue search failed", text: errorMessage(error) });
    } finally {
      setBusyAction(null);
    }
  }

  async function loadCase(caseId: string) {
    setBusyAction("detect");
    try {
      const record = await apiGet<CaseRecord>(`/api/cases/${caseId}`);
      setActiveCase(record);
      setLens(null);
      setSelectedTrackId(null);
      setNotice({ kind: "info", title: "Case reopened", text: "The saved evidence and clue history are back on the board." });
    } catch (error) {
      setNotice({ kind: "error", title: "Could not open case", text: errorMessage(error) });
    } finally {
      setBusyAction(null);
    }
  }

  async function openLens(trackId: string) {
    if (!activeCase) return;
    if (activeCase.case_id === guidedDemoCase.case_id && trackId === guidedDemoLens.track_id) {
      setLens(guidedDemoLens);
      setSelectedTrackId(trackId);
      setNotice({ kind: "success", title: "Guided Producer Lens", text: "Sample production features loaded. Upload audio to run the live analyzer." });
      window.setTimeout(() => document.querySelector("#lens")?.scrollIntoView({ behavior: "smooth", block: "start" }), 0);
      return;
    }
    setBusyAction("lens");
    try {
      const nextLens = await apiGet<Lens>(`/api/cases/${activeCase.case_id}/producer-lens?track_id=${trackId}`);
      setLens(nextLens);
      setSelectedTrackId(trackId);
      setNotice({ kind: "success", title: "Producer Lens ready", text: "Tempo, tonality, energy, and production signals have been extracted." });
      window.setTimeout(() => document.querySelector("#lens")?.scrollIntoView({ behavior: "smooth", block: "start" }), 0);
    } catch (error) {
      setNotice({ kind: "error", title: "Lens analysis failed", text: errorMessage(error) });
    } finally {
      setBusyAction(null);
    }
  }

  function loadGuidedDemo() {
    setActiveCase(guidedDemoCase);
    setLens(null);
    setSelectedTrackId(null);
    setNotice({ kind: "info", title: "Guided sample loaded", text: "This recruiter-safe case demonstrates the evidence workflow without uploading audio." });
    window.setTimeout(() => document.querySelector("#evidence")?.scrollIntoView({ behavior: "smooth", block: "start" }), 0);
  }

  return (
    <div className="app-shell">
      <Header aria-label="Song Detective">
        <HeaderName href="#top" prefix="SD /">
          Song Detective
        </HeaderName>
        <nav className="header-nav" aria-label="Product sections">
          <a href="#models">Models</a>
          <a href="#detect">Detect</a>
          <a href="#evidence">Evidence</a>
          <a href="#lens">Producer Lens</a>
        </nav>
        <div className="engine-status">
          <span aria-hidden="true" /> Local engine online
        </div>
      </Header>

      <main id="top">
        <section className="hero content-frame">
          <div className="hero-copy">
            <div className="eyebrow"><span>01</span> Machine learning for music understanding</div>
            <h1>Teach machines<br /><em>to hear music.</em></h1>
            <p>
              Song Detective uses foundation audio models to map sound and language into the same learned space—revealing what a track feels like, how it is built, and what it resembles.
            </p>
            <div className="hero-actions">
              <Button href="#detect" renderIcon={ArrowRight}>Start an investigation</Button>
              <button className="text-action" type="button" onClick={loadGuidedDemo}>Explore sample case</button>
              <button className="text-action" type="button" onClick={indexCatalog} disabled={busyAction !== null}>
                {busyAction === "index" ? "Indexing…" : "Refresh local index"}
              </button>
            </div>
            <div className="hero-proof" aria-label="Project highlights">
              <span>MERT acoustic understanding</span>
              <span>MuQ music representations</span>
              <span>CLAP audio-language retrieval</span>
            </div>
          </div>

          <div className="signal-panel" aria-label="Audio analysis pipeline visualization">
            <div className="signal-topline">
              <span>MODEL ENSEMBLE / 24–48 kHz</span>
              <span className="signal-time">00:18.000</span>
            </div>
            <div className="signal-orbit">
              <div className="orbit-ring orbit-ring-large" />
              <div className="orbit-ring orbit-ring-small" />
              <div className="orbit-core"><Search size={28} /></div>
              <span className="signal-node node-one" />
              <span className="signal-node node-two" />
              <span className="signal-node node-three" />
            </div>
            <div className="waveform" aria-hidden="true">
              {signalBars.map((height, index) => <i key={`${height}-${index}`} style={{ height: `${height}%` }} />)}
            </div>
            <div className="pipeline-labels">
              <span><b>01</b> MERT</span>
              <span><b>02</b> MuQ</span>
              <span><b>03</b> CLAP</span>
            </div>
          </div>
        </section>

        <section className="system-strip">
          <div className="content-frame metrics-strip">
            <Metric label="Indexed tracks" value={stats ? stats.indexed_tracks.toLocaleString() : "—"} detail={stats ? `${catalogCoverage}% catalog coverage` : "Connecting"} />
            <Metric label="Foundation stack" value={models?.ensemble.active_models.length ? `${models.ensemble.active_models.length} models` : "Baseline"} detail={models?.ensemble.strategy || "Connecting"} />
            <Metric label="Learned vectors" value={stats ? String(stats.embedding_count) : "—"} detail={stats?.embedding_model || "Waiting for model"} />
            <Metric label="Representation size" value={models ? `${models.ensemble.dimensions}D` : "—"} detail="Late-fusion music space" />
          </div>
        </section>

        <section id="models" className="model-lab content-frame">
          <div className="model-lab-intro">
            <span className="section-kicker">THE ML CORE</span>
            <h2>Three models. Three views of music.</h2>
            <p>MERT learns acoustic and musical structure. MuQ learns robust music representations from Mel-RVQ targets. CLAP connects sound to language. Their evidence is fused without hiding which model contributed what.</p>
            <div className="runtime-callout">
              <span className={`runtime-dot ${models?.ensemble.active_models.length ? "active" : ""}`} aria-hidden="true" />
              <div>
                <strong>{models?.ensemble.active_models.length ? `${models.ensemble.active_models.length}/3 pretrained adapters ready` : "Lightweight development fallback active"}</strong>
                <p>{models?.hardware_profile.recommended || "Checking the model runtime…"}</p>
              </div>
            </div>
          </div>
          <div className="model-grid">
            {(models?.models || []).map((model, index) => (
              <article className={`model-card ${model.active ? "active-model" : ""}`} key={model.model_id}>
                <div className="model-card-top"><span>0{index + 1}</span><Tag type={model.active ? "green" : index === 0 ? "purple" : "cool-gray"}>{model.state}</Tag></div>
                <h3>{model.name}</h3>
                <p>{model.role}</p>
                <div className="model-spec"><span>{model.dimensions} dimensions</span><span>{model.license}</span></div>
                <div className="capability-list">{model.capabilities.slice(0, 4).map((capability) => <span key={capability}>{capability}</span>)}</div>
              </article>
            ))}
          </div>
        </section>

        <div className="content-frame workbench">
          <section className="workflow-ribbon" aria-label="Investigation progress">
            <div>
              <span className="section-kicker">CASE WORKFLOW</span>
              <strong>{activeCase ? `Case ${shortId(activeCase.case_id)}` : "New investigation"}</strong>
            </div>
            <ProgressIndicator currentIndex={currentStep} spaceEqually>
              <ProgressStep label="Catalog" secondaryLabel="Ready" />
              <ProgressStep label="Match" secondaryLabel={activeCase ? "Analyzed" : "Waiting"} />
              <ProgressStep label="Clues" secondaryLabel={activeCase?.clue_suggestions?.length ? "Ranked" : "Optional"} />
              <ProgressStep label="Lens" secondaryLabel={lens ? "Complete" : "Select track"} />
            </ProgressIndicator>
          </section>

          <InlineNotification
            className="status-notice"
            kind={notice.kind}
            lowContrast
            title={notice.title}
            subtitle={notice.text}
            hideCloseButton
          />

          <section id="detect" className="workspace-section">
            <div className="section-intro">
              <div>
                <span className="section-kicker">01 / INPUT</span>
                <h2>Audio case board</h2>
              </div>
              <p>Upload a short recording or full track. Audio stays on this machine and is matched only against the local catalog.</p>
            </div>

            <div className="intake-grid">
              <Tile className="upload-card primary-upload">
                <div className="card-topline">
                  <div className="card-index">A</div>
                  <Tag type={tagType(activeCase?.status)}>{formatStatus(activeCase?.status || "awaiting clip")}</Tag>
                </div>
                <h3>Mystery recording</h3>
                <p>Best results come from a clear 8–20 second excerpt.</p>
                <form onSubmit={runDetection}>
                  <FileUploaderDropContainer
                    accept={["audio/*", ".mp3", ".wav", ".m4a", ".flac"]}
                    labelText={clipFile ? clipFile.name : "Drop an audio clue here"}
                    multiple={false}
                    name="clip"
                    onAddFiles={(_event: unknown, data: { addedFiles?: File[] }) => setClipFile(data.addedFiles?.[0] || null)}
                  />
                  <div className="upload-meta"><span>MP3 · WAV · M4A · FLAC</span><span>Max 50 MB</span></div>
                  <Button type="submit" renderIcon={WatsonHealthStatusResolved} disabled={!clipFile || busyAction !== null}>
                    {busyAction === "detect" ? "Analyzing signal…" : "Run detection"}
                  </Button>
                </form>
              </Tile>

              <Tile className="upload-card reference-upload">
                <div className="card-topline">
                  <div className="card-index">B</div>
                  <Tag type="cyan">Reference catalog</Tag>
                </div>
                <h3>Teach the engine</h3>
                <p>Add a known track. Its learned music representation and identity fingerprint become searchable immediately.</p>
                <form onSubmit={uploadReference}>
                  <FileUploaderDropContainer
                    accept={["audio/*", ".mp3", ".wav", ".m4a", ".flac"]}
                    labelText={referenceFile ? referenceFile.name : "Add a reference track"}
                    multiple={false}
                    name="reference"
                    onAddFiles={(_event: unknown, data: { addedFiles?: File[] }) => setReferenceFile(data.addedFiles?.[0] || null)}
                  />
                  <div className="catalog-readout">
                    <span><b>{stats?.indexed_tracks || 0}</b> searchable</span>
                    <span><b>{stats?.indexed_seconds_per_track || 0}s</b> per index window</span>
                  </div>
                  <Button kind="secondary" type="submit" renderIcon={CloudUpload} disabled={!referenceFile || busyAction !== null}>
                    {busyAction === "reference" ? "Adding reference…" : "Upload reference"}
                  </Button>
                </form>
              </Tile>

              <aside className="history-card">
                <div className="card-topline">
                  <span className="section-kicker">RECENT CASES</span>
                  <span>{recentCases.length.toString().padStart(2, "0")}</span>
                </div>
                <div className="case-list">
                  {recentCases.length ? recentCases.slice(0, 5).map((item) => (
                    <button className="case-link" type="button" key={item.case_id} onClick={() => loadCase(item.case_id)} disabled={busyAction !== null}>
                      <span className={`case-status-dot ${item.status}`} aria-hidden="true" />
                      <span className="case-copy">
                        <strong>{item.top_match || "Unresolved case"}</strong>
                        <small>{formatDate(item.created_at)} · {formatConfidence(item.top_confidence)} confidence</small>
                      </span>
                      <ArrowRight size={16} />
                    </button>
                  )) : <div className="empty-compact">Your investigations will appear here.</div>}
                </div>
              </aside>
            </div>
          </section>

          <section id="evidence" className="workspace-section evidence-section">
            <div className="section-intro">
              <div>
                <span className="section-kicker">02 / EVIDENCE</span>
                <h2>Ranked candidates</h2>
              </div>
              <div className="evidence-summary">
                <span>{activeCase ? activeCase.matches.length : 0} candidates</span>
                <span>{activeCase?.clip_fingerprints?.toLocaleString() || 0} query hashes</span>
              </div>
            </div>

            {activeCase ? <CaseStateNotice record={activeCase} /> : null}

            {activeCase?.music_understanding ? <MusicUnderstanding profile={activeCase.music_understanding} /> : null}

            <div className="candidate-list">
              {activeCase?.matches.length ? activeCase.matches.map((match, index) => (
                <article className={`candidate ${index === 0 ? "top-candidate" : ""} ${selectedTrackId === match.track_id ? "selected-candidate" : ""}`} key={match.track_id}>
                  <div className="candidate-rank">{String(index + 1).padStart(2, "0")}</div>
                  <div className="candidate-main">
                    <div className="candidate-heading">
                      <div>
                        {index === 0 ? <span className="match-label">Strongest combined evidence</span> : null}
                        <h3>{match.display_title || match.title}</h3>
                        <span className="filename">{match.filename}</span>
                      </div>
                      <div className="confidence-score">
                        <strong>{formatPercent(match.confidence)}</strong>
                        <span>confidence</span>
                      </div>
                    </div>
                    <div className="score-grid">
                      <ScoreBar label={`${formatPercent(match.embedding_score)} model similarity`} value={match.embedding_score} tone="purple" />
                      <ScoreBar label={`${formatPercent(match.confidence)} identity check`} value={match.confidence} tone="blue" />
                    </div>
                    <div className="model-score-row" aria-label="Per-model evidence">
                      <Tag type="cyan">MERT {formatPercent(match.mert_score)}</Tag>
                      <Tag type="teal">MuQ {formatPercent(match.muq_score)}</Tag>
                      <Tag type="purple">CLAP {formatPercent(match.clap_score)}</Tag>
                    </div>
                    <details className="evidence-details" open={index === 0}>
                      <summary>Why this candidate ranked here</summary>
                      <ul>
                        {match.evidence.map((line) => <li key={line}>{line}</li>)}
                      </ul>
                    </details>
                  </div>
                  <Button kind={index === 0 ? "primary" : "tertiary"} renderIcon={Analytics} onClick={() => openLens(match.track_id)} disabled={busyAction !== null || (activeCase.case_id === guidedDemoCase.case_id && match.track_id !== guidedDemoLens.track_id)}>
                    {busyAction === "lens" && selectedTrackId === match.track_id ? "Analyzing…" : "Open Producer Lens"}
                  </Button>
                </article>
              )) : (
                <div className="empty-state">
                  <div className="empty-signal" aria-hidden="true"><Search size={28} /></div>
                  <span className="section-kicker">NO EVIDENCE YET</span>
                  <h3>{activeCase ? "No catalog match cleared the signal floor" : "Every investigation starts with a sound"}</h3>
                  <p>{activeCase ? "Add remembered clues below or upload the missing reference track." : "Upload a clip above to see ranked matches and the evidence behind them."}</p>
                </div>
              )}
            </div>
          </section>

          <section className="workspace-section clue-section">
            <div className="section-intro">
              <div>
                <span className="section-kicker">03 / HUMAN CONTEXT</span>
                <h2>Search what the waveform missed</h2>
              </div>
              <p>CLAP places natural-language memories and audio inside one shared embedding space, enabling retrieval even when exact recording evidence is weak.</p>
            </div>

            <div className="clue-grid">
              <Tile className="clue-form-card">
                <div className="card-topline"><Tag type="purple">Audio-language retrieval</Tag><span>{isGuidedDemo ? "Guided case · read only" : "Optional"}</span></div>
                <form onSubmit={saveClues}>
                  <TextArea id="memory" labelText="What do you remember?" placeholder="A slow build, female vocal, heard in a trailer…" value={memory} disabled={isGuidedDemo} onChange={(event) => setMemory(event.target.value)} />
                  <div className="field-pair">
                    <TextInput id="mood" labelText="Mood or setting" placeholder="dramatic, late night" value={mood} disabled={isGuidedDemo} onChange={(event) => setMood(event.target.value)} />
                    <TextInput id="era" labelText="Era or context" placeholder="early 2010s" value={era} disabled={isGuidedDemo} onChange={(event) => setEra(event.target.value)} />
                  </div>
                  <TextInput id="lyrics" labelText="Lyric fragment" placeholder="even a few uncertain words help" value={lyrics} disabled={isGuidedDemo} onChange={(event) => setLyrics(event.target.value)} />
                  <Button type="submit" renderIcon={Add} disabled={!activeCase || isGuidedDemo || !hasClueInput(memory, mood, era, lyrics) || busyAction !== null}>
                    {isGuidedDemo ? "Upload audio to add clues" : busyAction === "clues" ? "Reranking…" : "Save clues"}
                  </Button>
                </form>
              </Tile>

              <div className="suggestion-board">
                <div className="card-topline">
                  <div><span className="section-kicker">CLUE RERANK</span><h3>Semantic suggestions</h3></div>
                  <Tag type={models?.models.find((model) => model.key === "clap")?.active ? "green" : "cool-gray"}>CLAP {models?.models.find((model) => model.key === "clap")?.state || "checking"}</Tag>
                </div>
                <div className="clue-suggestions">
                  {(activeCase?.clue_suggestions || []).length ? (activeCase?.clue_suggestions || []).slice(0, 4).map((item, index) => (
                    <Tile className="suggestion-card" key={item.track_id}>
                      <div className="suggestion-rank">{String(index + 1).padStart(2, "0")}</div>
                      <div>
                        <strong>{item.display_title || item.title}</strong>
                        <div className="score-tags">
                          <Tag type="green">{formatPercent(item.score)} final</Tag>
                          <Tag type="cyan">{formatPercent(item.embedding_score)} embedding</Tag>
                          <Tag type="purple">{formatPercent(item.semantic_clue_score)} semantic</Tag>
                        </div>
                      </div>
                    </Tile>
                  )) : (
                    <div className="empty-suggestions">
                      <span>MEMORY → VECTOR → CANDIDATE</span>
                      <p>Save a clue set to search beyond exact audio agreement.</p>
                    </div>
                  )}
                </div>
              </div>
            </div>
          </section>

          <section id="lens" className="workspace-section lens-section">
            <div className="section-intro light-intro">
              <div>
                <span className="section-kicker">04 / CREATOR VIEW</span>
                <h2>Producer Lens</h2>
              </div>
              <p>Move from “what is it?” to “how is it built?” with explainable production features extracted from the selected reference.</p>
            </div>

            {lens ? (
              <div className="lens-board">
                <div className="lens-title">
                  <span>NOW ANALYZING</span>
                  <h3>{lens.display_title || lens.track_name}</h3>
                </div>
                <div className="lens-metrics">
                  <Metric label="BPM" value={String(lens.bpm_estimate || "—")} detail="Tempo estimate" />
                  <Metric label="Key" value={lens.key_estimate || "—"} detail="Tonal center" />
                  <Metric label="Duration" value={formatDuration(lens.duration_seconds)} detail="Reference length" />
                </div>
                <div className="energy-panel">
                  <div className="energy-heading"><span>ENERGY PROFILE</span><span>16 SEGMENTS</span></div>
                  <div className="bars" aria-label="Track energy curve">
                    {lens.energy_curve.map((value, index) => <div className="bar" key={index} style={{ height: `${Math.max(4, value * 100)}%` }}><span>{index + 1}</span></div>)}
                  </div>
                </div>
                <div className="lens-notes">
                  <div>
                    <span className="mini-label">SONIC TAGS</span>
                    <div className="tag-row">{[...lens.mood_tags, ...lens.genre_tags].map((tag) => <Tag key={tag} type="teal">{tag}</Tag>)}</div>
                  </div>
                  <div>
                    <span className="mini-label">PRODUCTION NOTES</span>
                    <ul>{lens.production_notes.map((note) => <li key={note}>{note}</li>)}</ul>
                  </div>
                </div>
              </div>
            ) : (
              <div className="lens-empty">
                <div className="lens-disc" aria-hidden="true"><span /></div>
                <div>
                  <span className="section-kicker">LENS STANDBY</span>
                  <h3>Select a candidate to inspect its musical DNA.</h3>
                  <p>Tempo, key, energy contour, mood, genre signals, and production notes will appear here.</p>
                </div>
              </div>
            )}
          </section>

          <section className="architecture-section">
            <div className="architecture-copy">
              <span className="section-kicker">MODEL-FIRST ARCHITECTURE</span>
              <h2>Understanding first. Identification second.</h2>
              <p>Foundation-model representations drive similarity and language retrieval. Classical DSP remains a transparent supporting signal for exact recording identity.</p>
            </div>
            <div className="architecture-flow" aria-label="System architecture">
              <ArchitectureNode number="01" title="MERT" copy="Music-specific self-supervision exposes acoustic, tonal, and rhythmic structure." accent />
              <ArrowRight size={20} className="flow-arrow" />
              <ArchitectureNode number="02" title="MuQ" copy="Mel-RVQ pretraining adds robust high-level representations for similarity and MIR." />
              <ArrowRight size={20} className="flow-arrow" />
              <ArchitectureNode number="03" title="CLAP" copy="Contrastive audio-language learning powers text retrieval and zero-shot probes." />
              <ArrowRight size={20} className="flow-arrow" />
              <ArchitectureNode number="04" title="Evidence fusion" copy="Per-model cosine scores lead; fingerprints remain a supporting identity check." />
            </div>
          </section>
        </div>

        <footer>
          <div className="content-frame footer-inner">
            <div><strong>Song Detective</strong><span>Machine learning for music understanding</span></div>
            <span>MERT · MuQ · CLAP · PyTorch · FastAPI · Next.js</span>
            <a href="#top">Back to top ↑</a>
          </div>
        </footer>
      </main>
    </div>
  );
}

function Metric({ label, value, detail }: { label: string; value: string; detail?: string }) {
  return <div className="metric"><span>{label}</span><strong>{value}</strong>{detail ? <small>{detail}</small> : null}</div>;
}

function ScoreBar({ label, value, tone }: { label: string; value?: number | null; tone: "blue" | "purple" }) {
  const width = value == null ? 0 : Math.max(2, Math.min(100, value * 100));
  return (
    <div className={`score-bar ${tone}`}>
      <div><span>{label}</span><span>{value == null ? "pending" : "active"}</span></div>
      <i><b style={{ width: `${width}%` }} /></i>
    </div>
  );
}

function CaseStateNotice({ record }: { record: CaseRecord }) {
  const state = {
    match_found: { title: "Match found", copy: "Fingerprint alignment and model evidence clear the identification threshold." },
    uncertain_match: { title: "Uncertain match", copy: "The catalog returned candidates below the match threshold. Add clues or inspect the evidence." },
    no_match: { title: "No confident match", copy: "No catalog candidate produced enough aligned evidence. Try human clues or add a reference." },
  }[record.status] || { title: "Case status", copy: "Review the current evidence and continue the investigation." };

  return (
    <Tile className={`state-summary ${record.status}`}>
      <div><span className="state-icon" aria-hidden="true">{record.status === "match_found" ? "✓" : "!"}</span><div><strong>{state.title}</strong><p>{state.copy}</p></div></div>
      {record.notes?.length ? <ul>{record.notes.map((note) => <li key={note}>{note}</li>)}</ul> : null}
    </Tile>
  );
}

function ArchitectureNode({ number, title, copy, accent = false }: { number: string; title: string; copy: string; accent?: boolean }) {
  return <div className={`architecture-node ${accent ? "accent" : ""}`}><span>{number}</span><strong>{title}</strong><p>{copy}</p></div>;
}

function MusicUnderstanding({ profile }: { profile: MusicProfile }) {
  return (
    <section className="understanding-board" aria-label="What the model hears">
      <div className="understanding-heading">
        <div><span className="section-kicker">ZERO-SHOT INFERENCE</span><h3>What the model hears</h3></div>
        <Tag type="purple">{profile.model.split("/").at(-1)}</Tag>
      </div>
      <div className="understanding-groups">
        {Object.entries(profile.groups).map(([group, values]) => (
          <div className="understanding-group" key={group}>
            <span>{group}</span>
            {values.map((value, index) => <div key={value.label}><strong>{value.label}</strong><small>{formatPercent(value.score)}{index === 0 ? " top signal" : ""}</small></div>)}
          </div>
        ))}
      </div>
      <p>{profile.disclaimer}</p>
    </section>
  );
}

function formatStatus(status: string) {
  return status.replaceAll("_", " ");
}

function formatConfidence(value?: number) {
  return value == null ? "no" : `${Math.round(value * 100)}%`;
}

function formatPercent(value?: number | null) {
  return value == null ? "n/a" : `${Math.round(value * 100)}%`;
}

function formatDate(value: string) {
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Saved case";
  return new Intl.DateTimeFormat("en", { month: "short", day: "numeric" }).format(date);
}

function formatDuration(value?: number) {
  if (!value) return "—";
  const minutes = Math.floor(value / 60);
  const seconds = Math.round(value % 60).toString().padStart(2, "0");
  return `${minutes}:${seconds}`;
}

function shortId(value: string) {
  if (value === guidedDemoCase.case_id) return "GUIDED";
  return value.slice(0, 8).toUpperCase();
}

function hasClueInput(...values: string[]) {
  return values.some((value) => value.trim().length > 0);
}

function errorMessage(error: unknown) {
  if (error instanceof Error) return error.message.replace(/^Error:\s*/, "");
  return "Something unexpected happened. Please try again.";
}

function tagType(status?: string) {
  if (status === "match_found") return "green";
  if (status === "no_match") return "red";
  if (status === "uncertain_match") return "warm-gray";
  return "gray";
}
