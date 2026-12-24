import os
import shutil
import socket
import subprocess
import sys
import threading
import time
from pathlib import Path

import uvicorn


def bundled_path(relative_path: str) -> Path:
    base_path = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parents[1]))
    return base_path / relative_path


def user_data_dir() -> Path:
    configured_dir = os.getenv("GMAO_DATA_DIR")
    if configured_dir:
        data_dir = Path(configured_dir)
        data_dir.mkdir(parents=True, exist_ok=True)
        return data_dir

    base = os.getenv("LOCALAPPDATA") or os.getenv("APPDATA") or str(Path.home())
    data_dir = Path(base) / "EMDS World"
    try:
        data_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        data_dir = Path.cwd() / "EMDS World Data"
        data_dir.mkdir(parents=True, exist_ok=True)
    return data_dir


def wait_for_server(host: str, port: int, timeout_seconds: int = 25) -> bool:
    deadline = time.time() + timeout_seconds
    while time.time() < deadline:
        try:
            with socket.create_connection((host, port), timeout=1):
                return True
        except OSError:
            time.sleep(0.5)
    return False


def find_free_port(host: str, preferred_port: int) -> int:
    for port in [preferred_port, 8010, 8011, 8012, 8013, 8014, 8015, 8020, 8030]:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as test_socket:
            test_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                test_socket.bind((host, port))
                return port
            except OSError:
                continue

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as test_socket:
        test_socket.bind((host, 0))
        return int(test_socket.getsockname()[1])


def browser_command() -> list[str] | None:
    candidates = [
        shutil.which("msedge"),
        shutil.which("chrome"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return [candidate]
    return None


def open_app_window(url: str, data_dir: Path) -> None:
    command = browser_command()
    if command:
        profile_dir = data_dir / "browser-profile"
        profile_dir.mkdir(parents=True, exist_ok=True)
        subprocess.Popen(
            command + [
                f"--app={url}",
                f"--user-data-dir={profile_dir}",
                "--no-first-run",
                "--disable-default-apps",
            ],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return

    os.startfile(url)


def main() -> None:
    host = "127.0.0.1"
    port = find_free_port(host, int(os.getenv("GMAO_DESKTOP_PORT", "8000")))
    data_dir = user_data_dir()
    frontend_dist = bundled_path("frontend/dist")

    os.environ.setdefault("GMAO_DATA_DIR", str(data_dir))
    os.environ.setdefault("DATABASE_URL", f"sqlite:///{(data_dir / 'gmao.db').as_posix()}")
    os.environ.setdefault("GMAO_UPLOAD_DIR", str(data_dir / "uploads"))
    os.environ["GMAO_SERVE_FRONTEND"] = "1"
    if frontend_dist.exists():
        os.environ["GMAO_FRONTEND_DIST"] = str(frontend_dist)

    from app.main import app

    server_thread = threading.Thread(
        target=uvicorn.run,
        kwargs={
            "app": app,
            "host": host,
            "port": port,
            "log_level": "warning",
        },
        daemon=True,
    )
    server_thread.start()

    url = f"http://{host}:{port}"
    if wait_for_server(host, port):
        if os.getenv("GMAO_NO_BROWSER") != "1":
            open_app_window(url, data_dir)
        print(f"EMDS World is running: {url}")
    else:
        print("EMDS World could not start.")

    try:
        while server_thread.is_alive():
            time.sleep(1)
    except KeyboardInterrupt:
        print("Stopping EMDS World...")


if __name__ == "__main__":
    main()
