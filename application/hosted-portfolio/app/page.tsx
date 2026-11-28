"use client";

import { useState } from "react";

const models = [
  {
    index: "01",
    name: "MERT-v1-95M",
    dimension: "768-D",
    sampleRate: "24 kHz",
    role: "Acoustic music understanding",
    description: "Music-specific self-supervision captures timbre, pitch, rhythm, and structure.",
    tags: ["timbre", "rhythm", "pitch", "similarity"],
  },
  {
    index: "02",
    name: "MuQ large",
    dimension: "1024-D",
    sampleRate: "24 kHz",
    role: "Robust music representations",
    description: "Mel-RVQ targets produce high-level MIR features resilient to musical variation.",
    tags: ["MIR", "structure", "robustness", "similarity"],
  },
  {
    index: "03",
    name: "CLAP HTSAT",
    dimension: "512-D",
    sampleRate: "48 kHz",
    role: "Audio-language understanding",
    description: "Contrastive pretraining connects music and natural language in one shared space.",
    tags: ["text retrieval", "mood", "genre", "instruments"],
  },
];

const profile = [
  { group: "Mood", primary: "nocturnal", primaryScore: 72, secondary: "melancholic", secondaryScore: 19 },
  { group: "Instrumentation", primary: "synthesizer", primaryScore: 66, secondary: "vocals", secondaryScore: 21 },
  { group: "Genre", primary: "electronic", primaryScore: 61, secondary: "pop", secondaryScore: 27 },
  { group: "Production", primary: "cinematic", primaryScore: 58, secondary: "dense", secondaryScore: 25 },
];

const candidates = [
  { rank: "01", artist: "Midnight Archive", title: "Afterglow", mert: 91, muq: 86, clap: 88, identity: 94, final: 92 },
  { rank: "02", artist: "Signal Garden", title: "Blue Hour", mert: 73, muq: 69, clap: 71, identity: 47, final: 66 },
  { rank: "03", artist: "North Window", title: "Low Tide", mert: 66, muq: 63, clap: 64, identity: 29, final: 55 },
];

export default function Home() {
  const [analysisVisible, setAnalysisVisible] = useState(false);

  function runDemo() {
    setAnalysisVisible(true);
    window.setTimeout(() => document.querySelector("#evidence")?.scrollIntoView({ behavior: "smooth" }), 50);
  }

  return (
    <main>
      <header className="site-header">
        <a className="brand" href="#top"><span>SD /</span> Song Detective</a>
        <nav aria-label="Site navigation">
          <a href="#models">Models</a>
          <a href="#evidence">Evidence</a>
          <a href="#architecture">Architecture</a>
        </nav>
        <span className="demo-state"><i /> Hosted portfolio demo</span>
      </header>

      <section className="hero" id="top">
        <div className="hero-copy">
          <p className="eyebrow"><span>01</span> Machine learning for music understanding</p>
          <h1>Teach machines<br /><em>to hear music.</em></h1>
          <p className="hero-lede">Song Detective combines three music foundation models to understand what a track sounds like, what it resembles, and how people describe it.</p>
          <div className="hero-actions">
            <button onClick={runDemo}>Run guided model analysis <b>→</b></button>
            <a href="#models">Explore the model stack</a>
          </div>
          <div className="hero-proof"><span>MERT acoustic structure</span><span>MuQ robust representations</span><span>CLAP audio-language retrieval</span></div>
        </div>
        <div className="signal-field" aria-label="Three-model ensemble visualization">
          <div className="signal-label"><span>MODEL ENSEMBLE / 24–48 kHz</span><b>2304-D</b></div>
          <div className="orbit">
            <span className="ring ring-one" /><span className="ring ring-two" /><span className="ring ring-three" />
            <span className="node node-mert">M</span><span className="node node-muq">Q</span><span className="node node-clap">C</span>
            <div className="orbit-core">ML</div>
          </div>
          <div className="waveform" aria-hidden="true">{[40,72,54,90,48,80,62,96,45,70,88,58,82,51,92,64,78,44,86,60].map((height, index) => <i key={index} style={{ height: `${height}%` }} />)}</div>
          <div className="signal-models"><span><b>01</b> MERT</span><span><b>02</b> MuQ</span><span><b>03</b> CLAP</span></div>
        </div>
      </section>

      <section className="metrics" aria-label="System metrics">
        <div><span>Foundation models</span><strong>3</strong><small>Attributable evidence</small></div>
        <div><span>Fused representation</span><strong>2,304D</strong><small>Equal block weighting</small></div>
        <div><span>Model strategy</span><strong>Late fusion</strong><small>Cosine similarity</small></div>
        <div><span>Product focus</span><strong>Understanding</strong><small>Identity is supporting evidence</small></div>
      </section>

      <section className="model-section" id="models">
        <div className="section-copy">
          <p className="section-label">THE ML CORE</p>
          <h2>Three models.<br />Three views of music.</h2>
          <p>Each encoder answers a different question. The system preserves every vector and score before combining them, making agreement—and disagreement—visible.</p>
          <div className="runtime-note"><i /><div><strong>Production inference ready</strong><span>Designed for a 24 GB NVIDIA GPU. This hosted page runs the interactive portfolio case without uploading audio.</span></div></div>
        </div>
        <div className="model-grid">
          {models.map((model) => (
            <article className="model-card" key={model.name}>
              <div className="model-top"><span>{model.index}</span><b>Implemented</b></div>
              <h3>{model.name}</h3><p className="model-role">{model.role}</p><p>{model.description}</p>
              <div className="model-spec"><span>{model.dimension}</span><span>{model.sampleRate}</span></div>
              <div className="tags">{model.tags.map((tag) => <span key={tag}>{tag}</span>)}</div>
            </article>
          ))}
        </div>
      </section>

      <section className={`analysis ${analysisVisible ? "is-visible" : ""}`} id="evidence">
        <div className="analysis-header">
          <div><p className="section-label">GUIDED INFERENCE</p><h2>{analysisVisible ? "The models agree on a musical identity." : "See the ensemble reason."}</h2></div>
          {!analysisVisible ? <button onClick={runDemo}>Analyze sample clip →</button> : <span className="complete"><i /> Analysis complete · 1.8s</span>}
        </div>

        {analysisVisible ? <>
          <div className="profile-board">
            <div className="profile-title"><div><span>CLAP ZERO-SHOT PROBES</span><h3>What the model hears</h3></div><b>Prompt-relative scores</b></div>
            <div className="profile-grid">{profile.map((item) => <div key={item.group}><span>{item.group}</span><p><strong>{item.primary}</strong><b>{item.primaryScore}% top signal</b></p><p><strong>{item.secondary}</strong><b>{item.secondaryScore}%</b></p></div>)}</div>
            <small>Interpretation scores are relative to the configured prompt set, not calibrated genre or mood probabilities.</small>
          </div>

          <div className="candidate-list">
            {candidates.map((candidate, index) => <article className={index === 0 ? "candidate best" : "candidate"} key={candidate.title}>
              <span className="candidate-rank">{candidate.rank}</span>
              <div className="candidate-copy"><span>{index === 0 ? "STRONGEST COMBINED EVIDENCE" : "ALTERNATE REPRESENTATION"}</span><h3>{candidate.artist} — {candidate.title}</h3>
                <div className="model-scores"><span>MERT <b>{candidate.mert}%</b></span><span>MuQ <b>{candidate.muq}%</b></span><span>CLAP <b>{candidate.clap}%</b></span><span>Identity check <b>{candidate.identity}%</b></span></div>
              </div>
              <div className="final-score"><strong>{candidate.final}%</strong><span>ensemble</span></div>
            </article>)}
          </div>
        </> : <div className="analysis-empty"><div className="mini-orbit">ML</div><p>Run the fictional, copyright-safe sample to inspect zero-shot interpretation and attributable MERT, MuQ, and CLAP evidence.</p></div>}
      </section>

      <section className="architecture" id="architecture">
        <div><p className="section-label">MODEL-FIRST ARCHITECTURE</p><h2>Understanding first.<br />Identification second.</h2><p>Foundation-model representations drive retrieval. Classical fingerprints remain a transparent identity check instead of defining the product.</p></div>
        <div className="flow">
          <article><span>01</span><strong>Encode</strong><p>Resample once for each model and retain normalized vectors.</p></article>
          <i>→</i><article><span>02</span><strong>Interpret</strong><p>Compare CLAP audio with language prompts and memory clues.</p></article>
          <i>→</i><article><span>03</span><strong>Fuse</strong><p>Combine equal-weight model blocks with attributable scores.</p></article>
          <i>→</i><article><span>04</span><strong>Verify</strong><p>Use constellation hashes only for exact recording identity.</p></article>
        </div>
      </section>

      <footer><div><strong>Song Detective</strong><span>Machine learning for music understanding</span></div><span>MERT · MuQ · CLAP · PyTorch · FastAPI · Next.js</span><a href="#top">Back to top ↑</a></footer>
    </main>
  );
}
