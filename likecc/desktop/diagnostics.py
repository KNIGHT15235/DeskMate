"""Explicit, offline frozen-build probe; never imported by normal desktop use.

Runs the real UI/controller/services with an injected fake client. A subprocess
owns the isolated home, network guard and Qt application for the entire probe.
It is engineering evidence, not manual desktop/tray/visual acceptance.
"""
from __future__ import annotations

import argparse
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import asdict
from datetime import datetime, timedelta, timezone
import importlib.resources
import json
import os
from pathlib import Path
import socket
import sys
import time

from .bootstrap import failure_summary

MARKER = "DeskMate offline bundle check v1"


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


@contextmanager
def offline_network():
    # asyncio's Windows wake-up pipe uses socketpair, which uses local TCP.
    inside_pair = ContextVar("diagnostic_socketpair", default=False)
    pair, connect, connect_ex = socket.socketpair, socket.socket.connect, socket.socket.connect_ex
    attempts = []

    def local_pair(*args, **kwargs):
        token = inside_pair.set(True)
        try:
            return pair(*args, **kwargs)
        finally:
            inside_pair.reset(token)

    def guard(original):
        def checked(sock, address):
            if inside_pair.get() and isinstance(address, tuple) and address[0] in {"127.0.0.1", "::1"}:
                return original(sock, address)
            attempts.append("blocked")
            raise RuntimeError("Network disabled by offline diagnostic")
        return checked

    socket.socketpair = local_pair
    socket.socket.connect, socket.socket.connect_ex = guard(connect), guard(connect_ex)
    try:
        yield attempts
    finally:
        socket.socketpair = pair
        socket.socket.connect, socket.socket.connect_ex = connect, connect_ex


def spin(predicate, timeout=15, *, process_events=True):
    from PySide6.QtWidgets import QApplication
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if process_events:
            QApplication.processEvents()
        if predicate():
            return
        time.sleep(.005)
    raise TimeoutError("Offline diagnostic did not reach the expected state")


def command(controller, name, **data):
    data.setdefault("workspace", controller.snapshot()["workspace"])
    token = controller.submit(name, **data)
    # Match the existing controller test helper: Qt refresh can enqueue an
    # automatic memory_view and overwrite this last-command snapshot before
    # we read it. The worker progresses independently; do not pump Qt while
    # collecting the synchronous diagnostic command's receipt.
    spin(lambda: controller.snapshot()["command"] and controller.snapshot()["command"]["id"] == token,
         process_events=False)
    require(controller.snapshot()["command"]["accepted"], f"Command rejected: {name}")


def shutdown(owner):
    owner.request_exit()
    try:
        spin(lambda: not owner.controller.is_alive)
        owner.poll()
        require(owner.controller.snapshot()["state"] == "closed", "Worker did not close cleanly")
    finally:
        owner.dispose()


def resources(root):
    import ssl
    import certifi
    import likecc
    import PySide6
    from PySide6.QtCore import QLibraryInfo
    from likecc.agents.loader import AgentLoader
    from likecc.skills.loader import SkillLoader
    from likecc.skills.directory import parse_tool_json, load_tool_implementation
    package = importlib.resources.files("likecc")
    for name in ("styles.tcss", "agents/builtins/explore.md", "agents/builtins/plan.md",
                 "agents/builtins/general-purpose.md", "agents/builtins/verification.md",
                 "skills/builtins/commit/SKILL.md", "skills/builtins/review/SKILL.md", "skills/builtins/test/SKILL.md"):
        require(bool(package.joinpath(name).read_bytes()), f"Resource missing: {name}")
    agents = AgentLoader(str(root), enable_verification=True).load_all()
    require({"Explore", "Plan", "general-purpose", "Verification"} <= agents.keys(), "Builtin Agents missing")
    skills = SkillLoader(str(root)).load_all()
    require({"commit", "review", "test", "backend-interview"} <= skills.keys(), "Builtin Skills missing")
    directory = skills["backend-interview"].source_path.parent
    require(bool(parse_tool_json(directory / "tool.json")), "Skill schema missing")
    require(callable(load_tool_implementation(directory / "references", "parse_resume")), "Dynamic Skill import failed")
    require(ssl.create_default_context(cafile=certifi.where()).get_ca_certs(), "Certificate bundle missing")
    modules = {"likecc": likecc.__file__, "PySide6": PySide6.__file__, "certifi": certifi.where()}
    if getattr(sys, "frozen", False):
        bundle = Path(sys._MEIPASS).resolve()
        require(all(Path(p).resolve().is_relative_to(bundle) for p in modules.values()), "Modules imported outside bundle")
        import ctypes
        path = ctypes.create_unicode_buffer(32768)
        ctypes.windll.kernel32.GetModuleFileNameW(ctypes.c_void_p(ctypes.pythonapi._handle), path, len(path))
        require(Path(path.value).resolve().is_relative_to(bundle), "Python DLL loaded outside bundle")
        modules["python_dll"] = path.value
        require(package.joinpath("desktop/build-info.json").is_file(), "Build identity missing")
    return {"modules": modules, "qt_plugins": QLibraryInfo.path(QLibraryInfo.LibraryPath.PluginsPath)}


def normal_frozen_entry(workspace):
    """Drive the actual CLI/picker/launch/Qt exec path in a frozen subprocess."""
    from PySide6.QtCore import QTimer
    from PySide6.QtWidgets import QApplication
    from .__main__ import main as desktop_main
    from .startup import WorkspaceDialog
    from .window import ChatWindow
    for arguments, expected in (([], "error"), (["--demo"], "idle")):
        observed = {"picked": False, "ready": False, "owner": None}
        started = time.monotonic()
        timer = QTimer()

        def advance():
            widgets = QApplication.topLevelWidgets()
            for widget in widgets:
                if isinstance(widget, WorkspaceDialog) and widget.isVisible():
                    observed["picked"] = True
                    widget.path.setText(str(workspace))
                    widget.open.click()
                elif isinstance(widget, ChatWindow) and widget.isVisible():
                    owner = getattr(widget, "lifecycle", None)
                    if owner is None or owner._disposed:
                        continue
                    observed["owner"] = owner
                    if owner.controller.snapshot()["state"] == expected:
                        observed["ready"] = True
                        owner.request_exit()
            if time.monotonic() - started > 15:
                for widget in widgets:
                    if isinstance(widget, WorkspaceDialog):
                        widget.reject()
                if observed["owner"]:
                    observed["owner"].request_exit()
                else:
                    QApplication.quit()

        old_argv = sys.argv
        sys.argv = ["DeskMate.exe", *arguments]
        timer.timeout.connect(advance)
        timer.start(25)
        try:
            code = desktop_main()
        finally:
            timer.stop()
            sys.argv = old_argv
        require(code == 0 and observed["ready"], "Normal frozen entry did not open/close successfully")
        require(arguments or observed["picked"], "Frozen entry bypassed workspace selection")
        require(not observed["owner"].controller.is_alive, "Normal entry left a worker running")


def run(root, phase):
    from PySide6.QtWidgets import QApplication, QPushButton
    from .application import DesktopApplication
    from .controller import DesktopController, DesktopOptions
    from .paths import WorkspacePreferences
    from .startup import WorkspaceDialog
    from likecc.client import LLMClient
    from likecc.config import AppConfig, ProviderConfig
    from likecc.runtime import Runtime
    from likecc.scheduling import TaskSpec
    from likecc.tools.base import TextDelta, ToolCallComplete, StreamEnd

    app = QApplication.instance() or QApplication([])
    result = {"phase": phase, "frozen": bool(getattr(sys, "frozen", False)),
              "qt_platform": app.platformName(), "checks": [], "cwd": str(Path.cwd()),
              "workspace": str(root / "workspace")}
    result.update(resources(root))
    result["checks"].append("resources_dynamic_imports_certificates")
    workspace = root / "workspace"
    prefs = WorkspacePreferences(root / "preferences")
    if phase == "create":
        dialog = WorkspaceDialog(prefs)
        dialog.path.setText(str(workspace))
        require(not workspace.exists(), "Workspace created before explicit selection")
        dialog.create.click()
        require(dialog.choice and workspace.is_dir() and prefs.recent() == str(workspace), "First-run selection failed")
        dialog.deleteLater()
        result["checks"].append("first_run_explicit_workspace")
        # Use the real config loader with the isolated, empty home.
        options = DesktopOptions(work_dir=str(workspace))
        missing = DesktopController(options)
        owner = DesktopApplication(app, missing, options, tray_probe=lambda: False, quit_callback=lambda: None)
        try:
            spin(lambda: missing.snapshot()["state"] == "error")
            owner.window.refresh()
            require("配置" in owner.window.transcript.toPlainText(), "Missing Provider guidance absent")
            owner.window.show_page("settings")
            result["checks"].append("missing_provider_guidance")
        finally:
            shutdown(owner)
        for decision in ("allow", "deny"):
            options = DesktopOptions(demo=True)
            c = DesktopController(options)
            owner = DesktopApplication(app, c, options, tray_probe=lambda: False, quit_callback=lambda: None)
            try:
                spin(lambda: c.snapshot()["state"] == "idle")
                demo = Path(c.snapshot()["workspace"])
                command(c, "send", text="offline bundle demo")
                spin(lambda: bool(c.snapshot()["pending"]))
                owner.window.refresh()
                owner.window.request_area.findChild(QPushButton, decision).click()
                spin(lambda: c.snapshot()["pending"] and c.snapshot()["pending"][0]["kind"] == "UserInputRequest")
                request = c.snapshot()["pending"][0]
                require((demo / "demo.txt").exists() == (decision == "allow"), "Demo write permission violated")
                command(c, "reply", session_id=request["session_id"], run_id=request["run_id"],
                        request_id=request["request_id"], value={"next": "完成", "note": "offline"})
                spin(lambda: c.snapshot()["state"] == "idle")
                result["checks"].append("demo_" + decision)
            finally:
                shutdown(owner)
            require(not demo.exists(), "Demo workspace not cleaned")

    clients = []
    class Client(LLMClient):
        def __init__(self):
            self.calls = 0
            self.closed = False
            clients.append(self)

        async def stream(self, conversation, **kwargs):
            self.calls += 1
            tail = conversation.history[max(i for i, m in enumerate(conversation.history)
                if m.role == "user" and m.content and not m.transient
                and not m.content.startswith("<system-reminder>")):]
            prompt = tail[0].content
            calls = {call.tool_name for m in tail for call in m.tool_uses}
            path = "outputs/denied.md" if "deny" in prompt else "outputs/bundle.md"
            if "WriteFile" not in calls:
                yield ToolCallComplete("bundle-write", "WriteFile", {"file_path": path, "content": "# Offline bundle artifact\nVerified locally.\n"})
            elif "ReadFile" not in calls:
                yield ToolCallComplete("bundle-read", "ReadFile", {"file_path": path})
            else:
                yield TextDelta("Offline check completed; consult actual tool evidence.")
                yield StreamEnd("end_turn")
                return
            yield StreamEnd("tool_use")

        async def aclose(self):
            self.closed = True

    class OfflineRuntime(Runtime):
        def __init__(self, **kwargs):
            kwargs.update(client_factory=lambda _: Client(), user_home=root / "home")
            super().__init__(**kwargs)

    now = datetime(2030, 1, 2, 9, tzinfo=timezone.utc)
    if phase == "reopen":
        now += timedelta(minutes=2)
    provider = ProviderConfig("bundle-offline", "anthropic", "http://unused.invalid", "fake", api_key="offline-placeholder", context_window=32000)
    options = DesktopOptions(work_dir=str(workspace))
    c = DesktopController(options, runtime_factory=OfflineRuntime, clock=lambda: now,
                          config_loader=lambda **_: AppConfig([provider]))
    owner = DesktopApplication(app, c, options, tray_probe=lambda: False, quit_callback=lambda: None)
    try:
        spin(lambda: c.snapshot()["state"] == "idle")
        w = owner.window
        w.refresh()
        for page in ("chat", "schedules", "memories", "notifications", "settings"):
            w.show_page(page)
            w.refresh()
            require(w.pages.currentWidget() is not None, f"Page missing: {page}")
        result["checks"].append("qt_window_five_pages")
        if phase == "create":
            for decision in ("allow", "deny"):
                w.show_page("chat")
                w.refresh()
                spin(lambda: w.send_button.isEnabled())
                w.input.setPlainText(decision + " Markdown output")
                w.send_button.click()
                spin(lambda: bool(c.snapshot()["pending"]))
                w.refresh()
                w.request_area.findChild(QPushButton, decision).click()
                spin(lambda: c.snapshot()["state"] == "idle")
                require((workspace / ("outputs/bundle.md" if decision == "allow" else "outputs/denied.md")).exists()
                        == (decision == "allow"), "Markdown write permission violated")
                if decision == "allow":
                    state = c.snapshot()
                    artifact = state["materials"]["artifacts"][0]
                    require(artifact["status"] == "verified", "No real readback evidence")
                    count = clients[-1].calls
                    command(c, "artifact_preview", path=artifact["path"])
                    require("# Offline bundle artifact" in c.snapshot()["artifact_preview"]["text"], "Preview missing")
                    require(clients[-1].calls == count, "Preview called the model")
            result["checks"].extend(["markdown_allow_deny", "artifact_readback_preview_no_model"])
            spec = TaskSpec("Offline packaging reminder", "reminder", (now + timedelta(minutes=1)).replace(tzinfo=None).isoformat(), timezone="UTC")
            command(c, "schedule_preview", spec=asdict(spec))
            command(c, "schedule_confirm", token=c.snapshot()["schedule_draft"]["token"])
            now += timedelta(minutes=2)
            command(c, "schedule_scan")
            spin(lambda: any(n["kind"] == "reminder" for n in c.snapshot()["notifications"]))
            command(c, "memory_propose", content="虚构偏好：周报先列行动项", kind="preference")
            row = c.snapshot()["memories"][0]
            command(c, "memory_confirm", memory_id=row["id"], revision=row["revision"])
            state = c.snapshot()
            expected = {"task": state["tasks"][0]["id"], "memory": state["memories"][0]["id"],
                        "session": state["session_id"], "notification": next(n["id"] for n in state["notifications"] if n["kind"] == "reminder")}
            (root / "expected.json").write_text(json.dumps(expected), encoding="utf-8")
            result["checks"].append("tasks_memories_notifications_sqlite")
        else:
            expected = json.loads((root / "expected.json").read_text(encoding="utf-8"))
            state = c.snapshot()
            require(any(t["id"] == expected["task"] for t in state["tasks"]), "Task not persisted")
            require(any(m["id"] == expected["memory"] and m["status"] == "confirmed" for m in state["memories"]), "Memory not persisted")
            require(any(n["id"] == expected["notification"] for n in state["notifications"]), "Notification not persisted")
            command(c, "resume", session_id=expected["session"])
            require(c.snapshot()["rows"], "Session not persisted")
            require((workspace / "outputs/bundle.md").read_text(encoding="utf-8").startswith("# Offline"), "Artifact not persisted")
            require(all(client.calls == 0 for client in clients), "Restart unexpectedly called model")
            require(prefs.recent() == str(workspace), "Recent workspace not persisted")
            result["checks"].append("fresh_process_reopen_state_no_model")
    finally:
        shutdown(owner)
    require(clients and all(client.closed for client in clients), "Client resource not closed")
    for path in ("schedules.sqlite3", "memories.sqlite3"):
        require((workspace / ".likecc" / path).is_file(), "SQLite written to wrong location")
    result["checks"].append("worker_client_shutdown_and_data_location")
    if phase == "create" and getattr(sys, "frozen", False):
        normal_frozen_entry(workspace)
        result["checks"].append("normal_frozen_entry_picker_demo_shutdown")
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline-check", required=True, type=Path)
    parser.add_argument("--phase", choices=("create", "reopen"), required=True)
    args = parser.parse_args(argv)
    root = args.offline_check.resolve()
    marker = root / "diagnostic-marker.txt"
    if args.phase == "create":
        require(not root.exists() or not any(root.iterdir()), "Use a new empty diagnostic directory")
        root.mkdir(parents=True, exist_ok=True)
        marker.write_text(MARKER, encoding="utf-8")
    else:
        require(marker.is_file() and marker.read_text(encoding="utf-8") == MARKER, "Not a diagnostic workspace")
    home = root / "home"
    home.mkdir(exist_ok=True)
    for name in ("HOME", "USERPROFILE"):
        os.environ[name] = str(home)
    result = {"phase": args.phase, "passed": False}
    try:
        with offline_network() as attempts:
            result.update(run(root, args.phase))
            require(not attempts, "Unexpected network attempt")
        result["passed"] = True
        return 0
    except Exception as exc:
        result["error"] = failure_summary(exc)
        return 1
    finally:
        (root / (args.phase + ".json")).write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
