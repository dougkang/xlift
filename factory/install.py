"""Install a user LaunchAgent. No admin rights, tokens in plists or inbound ports."""
import os
from pathlib import Path
import plistlib
import shutil
import subprocess
import sys
import tempfile

from worker import CODEX, STATE

LABEL = "com.dougkang.xlift-factory"
TARGET = Path.home() / "Library/LaunchAgents" / (LABEL + ".plist")
HERE = Path(__file__).resolve().parent
DOMAIN = f"gui/{os.getuid()}"


def config():
    paths = [str(Path.home() / ".local/bin"), "/opt/homebrew/bin", "/usr/local/bin",
             "/usr/bin", "/bin", "/usr/sbin", "/sbin"]
    return dict(Label=LABEL, ProgramArguments=[sys.executable, "-B", str(STATE / "worker.py")],
                EnvironmentVariables={"PATH": ":".join(paths), "GIT_TERMINAL_PROMPT": "0"},
                RunAtLoad=True, StartInterval=120, ProcessType="Background",
                StandardOutPath=str(STATE / "worker.log"), StandardErrorPath=str(STATE / "errors.log"))


def install():
    if sys.platform != "darwin":
        raise SystemExit("Run on Cooking George (macOS).")
    os.umask(0o077)
    settings = config()
    if sys.argv[1:] == ["--check"]:
        with tempfile.NamedTemporaryFile() as f:
            f.write(plistlib.dumps(settings))
            f.flush()
            subprocess.run(["plutil", "-lint", f.name], check=True)
        return
    if sys.argv[1:] == ["--remove"]:
        subprocess.run(["launchctl", "bootout", DOMAIN + "/" + LABEL], check=False)
        TARGET.unlink(missing_ok=True)
        print("Stopped. Local logs and job history retained.")
        return
    if sys.argv[1:]:
        raise SystemExit("Use install.py [--check | --remove]")
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    TARGET.parent.mkdir(parents=True, exist_ok=True)
    env = {**os.environ, **settings["EnvironmentVariables"]}
    subprocess.run([CODEX, "login", "status"], env=env, check=True)
    subprocess.run([sys.executable, "-B", HERE / "worker.py", "--setup"], env=env, check=True)
    for name in ("worker.py", "pilot.py"):
        shutil.copyfile(HERE / name, STATE / (name + ".new"))
        (STATE / (name + ".new")).replace(STATE / name)
    temp = TARGET.with_suffix(".new")
    temp.write_bytes(plistlib.dumps(settings))
    temp.replace(TARGET)
    service = DOMAIN + "/" + LABEL
    if subprocess.run(["launchctl", "print", service], capture_output=True).returncode == 0:
        subprocess.run(["launchctl", "bootout", service], check=True)
    subprocess.run(["launchctl", "bootstrap", DOMAIN, TARGET], check=True)
    subprocess.run(["launchctl", "print", service], check=True, stdout=subprocess.DEVNULL)
    print("Cooking George factory installed. Logs and job history:", STATE)


if __name__ == "__main__":
    install()
