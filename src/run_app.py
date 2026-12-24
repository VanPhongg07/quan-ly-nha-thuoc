import os
import subprocess
import sys
import time
import webbrowser
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_DIR = BASE_DIR / "frontend"

API_HOST = "127.0.0.1"
API_PORT = 8000
WEB_HOST = "127.0.0.1"
WEB_PORT = 5500


def get_python_executable() -> str:
    venv_python = BACKEND_DIR / "venv" / "Scripts" / "python.exe"
    if venv_python.exists():
        return str(venv_python)
    return sys.executable


def main():
    python_exe = get_python_executable()

    backend_env = os.environ.copy()
    backend_env["PYTHONPATH"] = str(BACKEND_DIR)

    print(f"[Backend] Đang khởi chạy FastAPI tại http://{API_HOST}:{API_PORT} ...")
    backend_proc = subprocess.Popen(
        [
            python_exe,
            "-m",
            "uvicorn",
            "main:app",
            "--host",
            API_HOST,
            "--port",
            str(API_PORT),
            "--reload",
        ],
        cwd=str(BACKEND_DIR),
        env=backend_env,
    )

    print(f"[Frontend] Đang khởi chạy Web Server tại http://{WEB_HOST}:{WEB_PORT} ...")
    frontend_proc = subprocess.Popen(
        [
            python_exe,
            "-m",
            "http.server",
            str(WEB_PORT),
            "--bind",
            WEB_HOST,
            "--directory",
            str(FRONTEND_DIR),
        ],
        cwd=str(FRONTEND_DIR),
    )

    time.sleep(2)
    login_url = f"http://{WEB_HOST}:{WEB_PORT}/pages/login.html"
    print(f"[Web] Mở trình duyệt tại: {login_url}")
    webbrowser.open(login_url)

    try:
        while True:
            if backend_proc.poll() is not None:
                print("[Backend] Tiến trình API đã dừng.")
                break
            if frontend_proc.poll() is not None:
                print("[Frontend] Tiến trình Web đã dừng.")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nĐang dừng hệ thống...")
    finally:
        for proc in (frontend_proc, backend_proc):
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    proc.kill()


if __name__ == "__main__":
    main()