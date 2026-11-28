import { spawn } from "node:child_process";
import fs from "node:fs";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");
const apiRoot = path.resolve(root, "..");
const python = process.env.PYTHON || (fs.existsSync("/opt/anaconda3/bin/python") ? "/opt/anaconda3/bin/python" : "python3");
const apiUrl = process.env.API_URL || "http://127.0.0.1:8000/api/health";
const carbonUrl = process.env.CARBON_BASE_URL || "http://127.0.0.1:3000";
const casesPath = path.resolve(apiRoot, "data/cases.json");
const uploadsDir = path.resolve(apiRoot, "data/uploads");
const children = [];

async function main() {
  const dataSnapshot = snapshotRuntimeData();
  const api = start("api", python, ["-m", "uvicorn", "song_detective.api:app", "--host", "127.0.0.1", "--port", "8000"], apiRoot);
  const carbon = start("carbon", "npm", ["run", "dev", "--", "--hostname", "127.0.0.1", "--port", "3000"], root);

  try {
    await waitFor(apiUrl, "FastAPI");
    await waitFor(carbonUrl, "Carbon");
    await run("e2e", "npx", ["playwright", "test"], root, {
      CARBON_BASE_URL: carbonUrl,
    });
  } finally {
    await stop(carbon);
    await stop(api);
    restoreRuntimeData(dataSnapshot);
  }
}

function start(label, command, args, cwd) {
  const child = spawn(command, args, {
    cwd,
    env: process.env,
    stdio: ["ignore", "pipe", "pipe"],
  });
  children.push(child);
  child.stdout.on("data", (chunk) => process.stdout.write(prefix(label, chunk)));
  child.stderr.on("data", (chunk) => process.stderr.write(prefix(label, chunk)));
  child.on("exit", (code, signal) => {
    if (code && !child.killed) {
      process.stderr.write(`[${label}] exited with code ${code}${signal ? ` (${signal})` : ""}\n`);
    }
  });
  return child;
}

async function run(label, command, args, cwd, extraEnv = {}) {
  const child = spawn(command, args, {
    cwd,
    env: { ...process.env, ...extraEnv },
    stdio: ["ignore", "pipe", "pipe"],
  });
  child.stdout.on("data", (chunk) => process.stdout.write(prefix(label, chunk)));
  child.stderr.on("data", (chunk) => process.stderr.write(prefix(label, chunk)));
  const code = await new Promise((resolve) => child.on("exit", resolve));
  if (code !== 0) {
    throw new Error(`${label} failed with exit code ${code}`);
  }
}

async function waitFor(url, label, timeoutMs = 90_000) {
  const startTime = Date.now();
  while (Date.now() - startTime < timeoutMs) {
    try {
      const response = await fetch(url);
      if (response.ok) {
        process.stdout.write(`[ready] ${label} at ${url}\n`);
        return;
      }
    } catch {
      // Service is still starting.
    }
    await new Promise((resolve) => setTimeout(resolve, 750));
  }
  throw new Error(`${label} did not become ready at ${url}`);
}

async function stop(child) {
  if (!child || child.exitCode !== null) return;
  child.kill("SIGINT");
  await new Promise((resolve) => {
    const timer = setTimeout(() => {
      if (child.exitCode === null) child.kill("SIGTERM");
      resolve();
    }, 4_000);
    child.once("exit", () => {
      clearTimeout(timer);
      resolve();
    });
  });
}

function prefix(label, chunk) {
  return String(chunk)
    .split("\n")
    .map((line, index, lines) => {
      if (line.length === 0 && index === lines.length - 1) return "";
      return `[${label}] ${line}`;
    })
    .join("\n");
}

function snapshotRuntimeData() {
  return {
    cases: fs.existsSync(casesPath) ? fs.readFileSync(casesPath, "utf8") : null,
    uploads: new Set(fs.existsSync(uploadsDir) ? fs.readdirSync(uploadsDir) : []),
  };
}

function restoreRuntimeData(snapshot) {
  if (snapshot.cases === null) {
    fs.rmSync(casesPath, { force: true });
  } else {
    fs.mkdirSync(path.dirname(casesPath), { recursive: true });
    fs.writeFileSync(casesPath, snapshot.cases);
  }

  if (!fs.existsSync(uploadsDir)) return;
  for (const filename of fs.readdirSync(uploadsDir)) {
    if (!snapshot.uploads.has(filename)) {
      fs.rmSync(path.join(uploadsDir, filename), { force: true });
    }
  }
  process.stdout.write("[cleanup] restored cases.json and removed new upload files\n");
}

process.on("SIGINT", async () => {
  await Promise.all(children.map(stop));
  process.exit(130);
});

main().catch(async (error) => {
  console.error(error);
  await Promise.all(children.map(stop));
  process.exit(1);
});
