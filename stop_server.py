import os
import pathlib
import signal
import socket
import time

root = pathlib.Path(__file__).resolve().parent
SERVICES = [("web", 8888, "streamlit"), ("api", 8020, "uvicorn")]


def port_open(port):
    with socket.socket() as sock:
        sock.settimeout(0.5)
        return sock.connect_ex(("127.0.0.1", port)) == 0


def is_our_process(pid, keyword):
    try:
        cmdline = pathlib.Path(f"/proc/{pid}/cmdline").read_bytes().decode(errors="ignore")
    except OSError:
        return False
    return keyword in cmdline


def stop(name, port, keyword):
    pid_file = root / f".{name}.pid"
    if not pid_file.exists():
        print(f"{name} 沒有 pid 檔，略過")
        return
    try:
        pid = int(pid_file.read_text().strip())
    except ValueError:
        print(f"{name} pid 檔內容不正確，刪除")
        pid_file.unlink()
        return

    if not is_our_process(pid, keyword):
        print(f"{name} pid {pid} 已不在或不是本服務，清除 pid 檔")
        pid_file.unlink()
        return

    try:
        os.killpg(pid, signal.SIGTERM)
    except ProcessLookupError:
        pid_file.unlink()
        print(f"{name} 已停止")
        return

    deadline = time.time() + 10
    while time.time() < deadline and port_open(port):
        time.sleep(0.5)
    if port_open(port):
        try:
            os.killpg(pid, signal.SIGKILL)
            print(f"{name} 逾時未停，強制結束")
        except ProcessLookupError:
            pass
    pid_file.unlink(missing_ok=True)
    print(f"{name} 已停止")


def main():
    for name, port, keyword in SERVICES:
        stop(name, port, keyword)
    print("關閉完成")


if __name__ == "__main__":
    main()
