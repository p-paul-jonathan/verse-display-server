"""The start scripts, run in a copy of the project with an awkward folder name."""
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import sysconfig
import urllib.request

import pytest

from helpers import ROOT, free_ports, is_listening, wait_until

pytestmark = pytest.mark.launcher

WINDOWS = os.name == "nt"
LAUNCHERS = ["init.bat", "init.exe", "init.ps1"] if WINDOWS else ["init.sh", "init.command", "init.desktop"]
MAIN = LAUNCHERS[0]


def desktop_command(path):
    """Read Exec as a desktop does: unescape it, then fill in the file's location."""
    line = re.search(r"^Exec=(.*)$", path.read_text(encoding="utf-8"), re.M)[1]
    return ["sh", "-c", line.replace("\\\\", "\\").replace("%k", shlex.quote(str(path)))]


def command(path):
    if path.suffix == ".desktop":
        return desktop_command(path)
    if path.suffix == ".ps1":
        return ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(path)]
    return [str(path)]


class Project:
    def __init__(self, folder):
        self.folder = folder
        self.log_path = folder.parent / "launcher.log"
        self.marker = folder / "venv" / "installed-requirements.txt"
        self.port, self.websocket_port = free_ports(2)
        self.process = None

    def add_venv(self):
        """Make a venv that borrows the packages of the one running the tests."""
        venv = self.folder / "venv"
        subprocess.run([sys.executable, "-m", "venv", "--without-pip", str(venv)], check=True)
        packages = venv / "Lib" / "site-packages" if WINDOWS else next(venv.glob("lib/python*/site-packages"))
        (packages / "borrowed.pth").write_text(sysconfig.get_path("purelib"), encoding="utf-8")

    def start(self, launcher, **environment):
        with open(self.log_path, "wb") as log:
            self.process = subprocess.Popen(
                command(self.folder / launcher),
                # Start elsewhere, as a file manager may.
                cwd=self.folder.parent,
                env={**os.environ, "PORT": str(self.port), "WEBSOCKET_PORT": str(self.websocket_port),
                     "PIP_NO_INDEX": "1", "PYTHONIOENCODING": "utf-8", **environment},
                stdin=subprocess.DEVNULL, stdout=log, stderr=log, start_new_session=not WINDOWS,
            )

    def wait_for_app(self):
        def ready():
            assert self.process.poll() is None, self.log()
            return is_listening(self.port) and is_listening(self.websocket_port)
        wait_until(ready, self.log, timeout=60)
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}/", timeout=10) as response:
            assert response.status == 200

    def log(self):
        return self.log_path.read_text(encoding="utf-8", errors="replace")

    def stop(self):
        if not self.process:
            return
        if WINDOWS:
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(self.process.pid)], capture_output=True)
        else:
            try:
                os.killpg(self.process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        self.process.wait()


@pytest.fixture
def project(tmp_path):
    folder = tmp_path / "My Verse App (1)"
    shutil.copytree(ROOT, folder, ignore=shutil.ignore_patterns(
        ".*", "venv*", "tmp", "tests", "screenshots", "__pycache__", "node_modules"))
    project = Project(folder)
    yield project
    project.stop()


@pytest.mark.parametrize("launcher", LAUNCHERS)
def test_starts_the_app_without_installing_again(project, launcher):
    project.add_venv()
    shutil.copy(project.folder / "requirements.txt", project.marker)
    project.start(launcher)
    project.wait_for_app()
    assert "Installing dependencies" not in project.log()
    assert f"http://localhost:{project.port}" in project.log()
    assert (project.folder / "tmp").is_dir()


@pytest.mark.parametrize("installed", [None, "Flask==0.1\n"])
def test_installs_when_the_requirements_changed(project, installed):
    project.add_venv()
    if installed:
        project.marker.write_text(installed)
    project.start(MAIN)
    project.wait_for_app()
    assert "Installing dependencies" in project.log()
    assert project.marker.read_bytes() == (project.folder / "requirements.txt").read_bytes()


def test_a_failed_install_is_tried_again_next_time(project):
    project.add_venv()
    (project.folder / "requirements.txt").write_text("no-such-package-for-verse-display==1\n")
    project.start(MAIN)
    assert project.process.wait(timeout=60) == 1
    assert not project.marker.exists()
    assert not is_listening(project.port)


def test_explains_how_to_get_python(project, tmp_path):
    if WINDOWS:
        path = os.path.join(os.environ["SystemRoot"], "System32")
    else:
        # A folder with what the script needs, and a Python that is too old.
        tools = tmp_path / "tools"
        tools.mkdir()
        for name in ("bash", "dirname"):
            (tools / name).symlink_to(shutil.which(name))
        (tools / "python3").write_text("#!/bin/sh\nexit 1\n")
        (tools / "python3").chmod(0o755)
        path = str(tools)
    project.start(MAIN, PATH=path)
    assert project.process.wait(timeout=60) == 1
    assert "Python 3.10 or newer is required" in project.log()
    assert "https://www.python.org/downloads/" in project.log()


@pytest.mark.skipif(WINDOWS, reason="Ctrl+C cannot be sent to another window on Windows")
def test_ctrl_c_stops_the_server(project):
    project.add_venv()
    shutil.copy(project.folder / "requirements.txt", project.marker)
    project.start(MAIN)
    project.wait_for_app()
    os.killpg(project.process.pid, signal.SIGINT)
    project.process.wait(timeout=20)
    wait_until(lambda: not is_listening(project.port), project.log)
    assert "because of the error" not in project.log()


@pytest.mark.skipif(WINDOWS, reason="Windows has no executable bit")
@pytest.mark.parametrize("name", [*LAUNCHERS, "test_suite.sh"])
def test_scripts_are_executable(name):
    assert os.access(ROOT / name, os.X_OK)


@pytest.mark.parametrize("name", ["init.sh", "init.command", "init.desktop", "test_suite.sh"])
def test_unix_line_endings(name):
    assert b"\r" not in (ROOT / name).read_bytes()


@pytest.mark.parametrize("name", ["init.bat", "test_suite.bat"])
def test_windows_line_endings(name):
    batch = (ROOT / name).read_bytes()
    assert batch.count(b"\n") == batch.count(b"\r\n")
    assert batch.isascii()
