import os, socket, subprocess, sys, time, pathlib, webbrowser
root = pathlib.Path(__file__).resolve().parent

URLS = [
    "http://127.0.0.1:8888/taipei-house/",
    "https://dv109.pair.tw/taipei-house/",
    "http://127.0.0.1:8020/docs",
    "https://dv109.pair.tw/taipei-house-api/docs",
]
LABELS = ["內網前端", "外網前端", "內網API", "外網API"]

def show_urls():
    for label, url in zip(LABELS, URLS):
        print(f"{label}: {url}")
        webbrowser.open(url)

def port_open(port):
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0

if port_open(8020) and port_open(8888):
    print("already running")
    show_urls()
else:
    log_dir = root / "logs"
    log_dir.mkdir(exist_ok=True)
    env = os.environ.copy()
    env["STREAMLIT_SERVER_RUNNING"] = "true"
    env.setdefault("API_BASE_URL", "http://127.0.0.1:8020")
    api_log = open(log_dir / "api.log", "ab")
    api = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", "8020", "--root-path", "/taipei-house-api"],
        cwd=root / "backend", stdout=api_log, stderr=subprocess.STDOUT, start_new_session=True)
    (root / ".api.pid").write_text(str(api.pid))
    time.sleep(3)
    web_log = open(log_dir / "web.log", "ab")
    web = subprocess.Popen(
        [sys.executable, "-m", "streamlit", "run", str(root / "frontend" / "app.py"),
         "--server.port", "8888", "--server.address", "0.0.0.0", "--server.headless", "true", "--server.baseUrlPath", "taipei-house", "--server.enableCORS", "false", "--server.enableXsrfProtection", "false"],
        env=env, stdout=web_log, stderr=subprocess.STDOUT, start_new_session=True)
    (root / ".web.pid").write_text(str(web.pid))
    print("resident started")
    time.sleep(4)
    show_urls()
    print("stop: python stop_server.py")
