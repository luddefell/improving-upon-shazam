from __future__ import annotations

import os
import shutil
import subprocess
import sys
import time
from pathlib import Path


APP_ROOT = Path(__file__).resolve().parents[1]
FRONTEND_ROOT = APP_ROOT / "frontend-carbon"


def main() -> int:
    npm = shutil.which("npm")
    if not npm:
        print("npm is required. Install Node.js 20+ and run `make setup`.", file=sys.stderr)
        return 1
    if not (FRONTEND_ROOT / "node_modules").exists():
        print("Frontend dependencies are missing. Run `make setup` first.", file=sys.stderr)
        return 1

    api_command = [sys.executable, "-m", "uvicorn", "song_detective.api:app", "--host", "127.0.0.1", "--port", "8000"]
    if os.getenv("SONG_DETECTIVE_API_RELOAD", "0") == "1":
        api_command.append("--reload")
    commands = [
        (
            "api",
            api_command,
            APP_ROOT,
        ),
        ("web", [npm, "run", "dev", "--", "--hostname", "127.0.0.1", "--port", "3000"], FRONTEND_ROOT),
    ]
    processes: list[tuple[str, subprocess.Popen[bytes]]] = []

    try:
        for label, command, cwd in commands:
            process = subprocess.Popen(command, cwd=cwd)
            processes.append((label, process))
        print("\nSong Detective is starting:")
        print("  Portfolio UI  http://127.0.0.1:3000")
        print("  API docs      http://127.0.0.1:8000/docs")
        print("\nPress Ctrl+C to stop both services.\n")

        while True:
            for label, process in processes:
                exit_code = process.poll()
                if exit_code is not None:
                    print(f"{label} exited with code {exit_code}", file=sys.stderr)
                    return exit_code or 1
            time.sleep(0.5)
    except KeyboardInterrupt:
        return 0
    finally:
        for _, process in processes:
            if process.poll() is None:
                process.terminate()
        for _, process in processes:
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()


if __name__ == "__main__":
    raise SystemExit(main())
