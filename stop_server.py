import os, signal, pathlib
root = pathlib.Path(__file__).resolve().parent
for name in [".web.pid", ".api.pid"]:
    f = root / name
    if f.exists():
        try:
            os.killpg(int(f.read_text()), signal.SIGTERM)
            print(name, "stopped")
        except Exception as e:
            print(name, e)
        f.unlink()
print("done")
