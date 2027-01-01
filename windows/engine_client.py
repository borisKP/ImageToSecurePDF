# -*- coding: utf-8 -*-
"""Small, platform-neutral client for the shared Go helper."""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path
from typing import Callable


def resolve_helper(explicit: str | None = None) -> str:
    """Resolve a bundled helper, an environment override, or a PATH entry."""
    candidates: list[str] = []
    if explicit:
        candidates.append(explicit)
    env = os.environ.get("IMGTOPDF_HELPER", "").strip()
    if env:
        candidates.append(env)
    here = Path(__file__).resolve().parent
    names = (["imgtopdf-helper.exe", "imgtopdf-helper"] if sys.platform == "win32"
             else ["imgtopdf-helper", "imgtopdf-helper.exe"])
    for name in names:
        candidates.extend((here / name, here.parent / name, here.parent / "engine" / name))
    for candidate in candidates:
        path = Path(candidate)
        if path.is_file() and (os.access(path, os.X_OK) or sys.platform == "win32"):
            return str(path)
    for name in names:
        found = shutil.which(name)
        if found:
            return found
    return str(here / names[0])


class EngineClient:
    def __init__(self, helper_path: str | None,
                 on_event: Callable[[dict], None],
                 on_done: Callable[[int, int], None] | None = None):
        self.helper_path = resolve_helper(helper_path)
        self.on_event = on_event
        self.on_done = on_done
        self.proc: subprocess.Popen[str] | None = None
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._run_counter = 0
        self._active_run = 0

    def is_running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def run(self, args: list[str], initial_input: dict | None = None) -> int:
        with self._lock:
            if self.is_running():
                raise RuntimeError("已有任务在运行")
            if not Path(self.helper_path).is_file() and not shutil.which(self.helper_path):
                raise FileNotFoundError(
                    f"找不到共享引擎：{self.helper_path}\n"
                    "请先构建 engine，或设置 IMGTOPDF_HELPER 环境变量。"
                )
            flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0
            self.proc = subprocess.Popen(
                [self.helper_path, *args], stdin=subprocess.PIPE,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding="utf-8", errors="replace", bufsize=1,
                creationflags=flags,
            )
            if initial_input is not None and self.proc.stdin is not None:
                self.proc.stdin.write(json.dumps(initial_input, ensure_ascii=False) + "\n")
                self.proc.stdin.flush()
            self._run_counter += 1
            run_id = self._run_counter
            self._active_run = run_id
            proc = self.proc
            self._thread = threading.Thread(target=self._read, args=(proc, run_id), daemon=True)
            self._thread.start()
            return run_id

    def _read(self, proc: subprocess.Popen[str], run_id: int) -> None:
        if proc is None or proc.stdout is None:
            return
        try:
            for line in proc.stdout:
                line = line.strip()
                if not line:
                    continue
                try:
                    event = json.loads(line)
                    if not isinstance(event, dict):
                        event = {"type": "log", "message": line}
                except json.JSONDecodeError:
                    event = {"type": "log", "message": line}
                event["_task_id"] = run_id
                try:
                    self.on_event(event)
                except Exception as exc:
                    self.on_event({"type": "log", "message": f"UI callback error: {exc}", "_task_id": run_id})
        finally:
            code = proc.wait()
            if self.on_done:
                self.on_done(code, run_id)

    def cancel(self) -> None:
        proc = self.proc
        if proc and proc.stdin and self.is_running():
            try:
                proc.stdin.write(json.dumps({"type": "cancel"}) + "\n")
                proc.stdin.flush()
            except (BrokenPipeError, OSError):
                pass

    def terminate(self, wait_seconds: float = 2.0) -> None:
        proc = self.proc
        if proc and self.is_running():
            try:
                proc.terminate()
                proc.wait(timeout=wait_seconds)
            except subprocess.TimeoutExpired:
                proc.kill()
                try:
                    proc.wait(timeout=1)
                except subprocess.TimeoutExpired:
                    pass
