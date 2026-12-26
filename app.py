import os, json, time, socket, uuid, datetime
from flask import Flask, jsonify

app = Flask(__name__)

START = time.time()
BOOT_ID = str(uuid.uuid4())[:8]
COUNTER_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "counter.txt")

_mem = {"count": 0}

def _read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except Exception as e:
        return "n/a (%s)" % type(e).__name__

def mem_limits():
    out = {}
    out["cgroup_v2_memory_max"] = _read("/sys/fs/cgroup/memory.max")
    out["cgroup_v1_limit"] = _read("/sys/fs/cgroup/memory/memory.limit_in_bytes")
    mi = {}
    try:
        for line in open("/proc/meminfo"):
            k, v = line.split(":", 1)
            if k in ("MemTotal", "MemAvailable", "MemFree"):
                mi[k] = v.strip()
    except Exception:
        pass
    out["proc_meminfo"] = mi
    return out

def bump():
    _mem["count"] += 1
    file_count = None
    try:
        try:
            file_count = int(open(COUNTER_FILE).read().strip())
        except Exception:
            file_count = 0
        file_count += 1
        with open(COUNTER_FILE, "w") as f:
            f.write(str(file_count))
    except Exception:
        file_count = "error"
    return _mem["count"], file_count

def payload():
    mem_count, file_count = bump()
    now = datetime.datetime.now(datetime.timezone.utc)
    return {
        "ok": True,
        "time_utc": now.isoformat(timespec="seconds"),
        "time_server_local": datetime.datetime.now().isoformat(timespec="seconds"),
        "boot_id": BOOT_ID,
        "process_started_utc": datetime.datetime.fromtimestamp(START, datetime.timezone.utc).isoformat(timespec="seconds"),
        "uptime_seconds": round(time.time() - START, 1),
        "counter_memory": mem_count,
        "counter_file": file_count,
        "hostname": socket.gethostname(),
        "pid": os.getpid(),
        "python": os.sys.version.split()[0],
        "cpu_count": os.cpu_count(),
        "memory_limits": mem_limits(),
        "env_port": os.environ.get("PORT", "unset"),
        "cwd": os.getcwd(),
    }

@app.route("/")
def index():
    return jsonify(payload())

@app.route("/health")
def health():
    return jsonify({"health": "ok", "boot_id": BOOT_ID, "uptime_seconds": round(time.time() - START, 1)})

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8000"))
    app.run(host="0.0.0.0", port=port)
