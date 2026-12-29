import os
import pathlib
import socket
import subprocess
import sys
import time
import webbrowser

root = pathlib.Path(__file__).resolve().parent
API_PORT = 8020
WEB_PORT = 8888

URLS = [
    ("內網前端", "http://127.0.0.1:8888/taipei-house/"),
    ("外網前端", "https://dv109.pair.tw/taipei-house/"),
    ("內網API", "http://127.0.0.1/taipei-house-api/docs"),
    ("外網API", "https://dv109.pair.tw/taipei-house-api/docs"),
]


def port_open(port):
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def wait_port(port, proc, name, timeout=30):
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            print(f"{name} 啟動失敗，結束碼 {proc.returncode}，看 logs/{name}.log")
            return False
        if port_open(port):
            print(f"{name} 已啟動，埠 {port}")
            return True
        time.sleep(0.5)
    print(f"{name} 等待逾時，埠 {port} 還沒開，看 logs/{name}.log")
    return False


def start(name, cmd, cwd, env=None):
    log_dir = root / "logs"
    log_dir.mkdir(exist_ok=True)
    with open(log_dir / f"{name}.log", "ab") as log:
        proc = subprocess.Popen(
            cmd,
            cwd=cwd,
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    (root / f".{name}.pid").write_text(str(proc.pid))
    return proc


def show_urls():
    for label, url in URLS:
        print(f"{label}: {url}")
        try:
            webbrowser.open(url)
        except Exception:
            pass


def main():
    env = os.environ.copy()
    env["STREAMLIT_SERVER_RUNNING"] = "true"
    env["API_BASE_URL"] = "http://127.0.0.1:8020"

    ok = True
    if port_open(API_PORT):
        print(f"api 已在跑，埠 {API_PORT}")
    else:
        proc = start(
            "api",
            [sys.executable, "-m", "uvicorn", "app.main:app",
             "--host", "127.0.0.1", "--port", str(API_PORT),
             "--root-path", "/taipei-house-api"],
            cwd=root / "backend",
            env=env,
        )
        ok = wait_port(API_PORT, proc, "api") and ok

    if port_open(WEB_PORT):
        print(f"web 已在跑，埠 {WEB_PORT}")
    else:
        proc = start(
            "web",
            [sys.executable, "-m", "streamlit", "run",
             str(root / "frontend" / "app.py"),
             "--server.port", str(WEB_PORT),
             "--server.address", "0.0.0.0",
             "--server.headless", "true",
             "--server.baseUrlPath", "taipei-house",
             "--server.enableCORS", "false",
             "--server.enableXsrfProtection", "false"],
            cwd=root,
            env=env,
        )
        ok = wait_port(WEB_PORT, proc, "web") and ok

    if not ok:
        print("有服務沒起來，先看 logs/api.log 和 logs/web.log")
        return 1

    print("常駐開啟完成")
    show_urls()
    print("關閉: python stop_server.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())
