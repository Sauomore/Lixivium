"""
Lixivium launcher - single window, shows all logs
"""
import subprocess, sys, time, threading, os

ROOT = os.path.dirname(os.path.abspath(__file__))
PYTHON = "F:\\python.exe"
NPM = r"F:\node\npm.cmd"

procs = []

def stream(proc, tag, color):
    sys.stdout = open(sys.stdout.fileno(), 'w', encoding='utf-8', errors='replace', buffering=1)
    for line in proc.stdout:
        sys.stdout.write(f"\033[{color}m[{tag}]\033[0m {line}")
        sys.stdout.flush()

def main():
    print("\033[36m=== Lixivium ===\033[0m")
    print()

    # Backend
    be = subprocess.Popen(
        [PYTHON, "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"],
        cwd=os.path.join(ROOT, "backend"),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1, encoding="utf-8", errors="replace"
    )
    procs.append(be)
    threading.Thread(target=stream, args=(be, "backend", "36"), daemon=True).start()

    time.sleep(2)

    # Frontend
    fe = subprocess.Popen(
        [NPM, "run", "dev"],
        cwd=os.path.join(ROOT, "frontend"),
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
        text=True, bufsize=1, encoding="utf-8", errors="replace"
    )
    procs.append(fe)
    threading.Thread(target=stream, args=(fe, "frontend", "33"), daemon=True).start()

    print("\033[32mReady! Backend: :8000  Frontend: :3000\033[0m")
    print("\033[90mCtrl+C to stop\033[0m")
    print()

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for p in procs:
            p.terminate()
            try: p.wait(timeout=2)
            except: p.kill()
        print("\n\033[90mStopped.\033[0m")

if __name__ == "__main__":
    main()
