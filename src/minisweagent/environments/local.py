import os
import platform
import shutil
import signal
import subprocess
import tempfile
from pathlib import Path
from typing import Any

from pydantic import BaseModel

from minisweagent.exceptions import Submitted
from minisweagent.utils.serialize import recursive_merge


class LocalEnvironmentConfig(BaseModel):
    cwd: str = ""
    env: dict[str, str] = {}
    timeout: int = 30


class LocalEnvironment:
    def __init__(self, *, config_class: type = LocalEnvironmentConfig, **kwargs):
        """This class executes bash commands directly on the local machine."""
        self.config = config_class(**kwargs)

    def execute(self, action: dict, cwd: str = "", *, timeout: int | None = None) -> dict[str, Any]:
        """Execute a command in the local environment and return the result as a dict."""
        command = action.get("command", "")
        cwd = cwd or self.config.cwd or os.getcwd()
        try:
            result = _run(command, cwd, os.environ | self.config.env, timeout or self.config.timeout)
            output = {"output": result.stdout, "returncode": result.returncode, "exception_info": ""}
        except Exception as e:
            raw_output = getattr(e, "output", None)
            raw_output = (
                raw_output.decode("utf-8", errors="replace") if isinstance(raw_output, bytes) else (raw_output or "")
            )
            output = {
                "output": raw_output,
                "returncode": -1,
                "exception_info": f"An error occurred while executing the command: {e}",
                "extra": {"exception_type": type(e).__name__, "exception": str(e)},
            }
        self._check_finished(output)
        return output

    def _check_finished(self, output: dict):
        """Raises Submitted if the output indicates task completion."""
        lines = output.get("output", "").lstrip().splitlines(keepends=True)
        if lines and lines[0].strip() == "COMPLETE_TASK_AND_SUBMIT_FINAL_OUTPUT" and output["returncode"] == 0:
            submission = "".join(lines[1:])
            raise Submitted(
                {
                    "role": "exit",
                    "content": submission,
                    "extra": {"exit_status": "Submitted", "submission": submission},
                }
            )

    def get_template_vars(self, **kwargs) -> dict[str, Any]:
        return recursive_merge(self.config.model_dump(), platform.uname()._asdict(), os.environ, kwargs)

    def serialize(self) -> dict:
        return {
            "info": {
                "config": {
                    "environment": self.config.model_dump(mode="json"),
                    "environment_type": f"{self.__class__.__module__}.{self.__class__.__name__}",
                }
            }
        }


def _windows_bash(env: dict[str, str]) -> str:
    """Find Git Bash, not the Windows System32 WSL launcher."""
    if override := env.get("MSWEA_BASH_PATH"):
        path = Path(override)
        if path.is_absolute() and path.is_file():
            return str(path)
        raise FileNotFoundError("MSWEA_BASH_PATH must point to an existing absolute Bash executable path.")
    if git := shutil.which("git.exe", path=env.get("PATH")):
        for parent in Path(git).parents:
            if (bash := parent / "bin" / "bash.exe").is_file():
                return str(bash)
    for key in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA"):
        if root := env.get(key):
            for relative in ("Git/bin/bash.exe", "Programs/Git/bin/bash.exe"):
                if (bash := Path(root) / relative).is_file():
                    return str(bash)
    raise FileNotFoundError(
        "Git Bash is required on Windows. Install Git for Windows or set MSWEA_BASH_PATH "
        "to the absolute path of bash.exe (not the WSL launcher)."
    )


def _kill_windows_tree(process: subprocess.Popen) -> None:
    # Killing Bash alone can leave children holding the output pipe open.
    taskkill = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32" / "taskkill.exe"
    try:
        subprocess.run(
            [str(taskkill), "/PID", str(process.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
            check=False,
        )
    except (OSError, subprocess.TimeoutExpired):
        pass
    if process.poll() is None:
        process.kill()


def _run_windows(command: str, cwd: str, env: dict[str, str], timeout: int) -> subprocess.CompletedProcess[str]:
    # A Windows pipe reader may not return partial data until every writer closes.
    # A temporary file makes already-written output available without waiting for EOF.
    with tempfile.TemporaryFile() as output:
        process = subprocess.Popen(
            [_windows_bash(env), "-c", command],
            cwd=cwd,
            env=env,
            stdout=output,
            stderr=subprocess.STDOUT,
        )
        timed_out = False
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            _kill_windows_tree(process)
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                pass  # Cleanup is best-effort; do not wait indefinitely.
        output_size = os.fstat(output.fileno()).st_size
        output.seek(0)
        stdout = output.read(output_size).decode("utf-8", errors="replace").replace("\r\n", "\n").replace("\r", "\n")
        if timed_out:
            raise subprocess.TimeoutExpired(command, timeout, output=stdout)
        return subprocess.CompletedProcess(command, process.returncode, stdout=stdout)


def _run(command: str, cwd: str, env: dict[str, str], timeout: int) -> subprocess.CompletedProcess[str]:
    """Run a command with process-tree cleanup on timeout."""
    if os.name == "nt":
        return _run_windows(command, cwd, env, timeout)
    process = subprocess.Popen(
        command,
        shell=True,
        text=True,
        cwd=cwd,
        env=env,
        encoding="utf-8",
        errors="replace",
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        start_new_session=os.name == "posix",
    )
    try:
        stdout, _ = process.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGKILL) if os.name == "posix" else process.kill()
        stdout, _ = process.communicate()
        raise subprocess.TimeoutExpired(command, timeout, output=stdout)
    return subprocess.CompletedProcess(command, process.returncode, stdout=stdout)
