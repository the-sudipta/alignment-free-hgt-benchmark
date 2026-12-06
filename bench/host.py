"""Feature: describe the computer a job runs on (processor, cores, memory, runner image)."""
import os


# The processor model from /proc/cpuinfo.
def cpu_model():
    try:
        with open("/proc/cpuinfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return "unknown"


# Total memory in GB from /proc/meminfo.
def memory_gb():
    try:
        with open("/proc/meminfo", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemTotal:"):
                    return f"{int(line.split()[1]) / 1024 / 1024:.1f}"
    except OSError:
        pass
    return "NA"


# One dict with the columns of hosts.tsv.
def describe():
    return {"cpu_model": cpu_model(), "cores": str(os.cpu_count() or "NA"), "memory_gb": memory_gb(),
            "image": f"{os.environ.get('ImageOS', 'NA')} {os.environ.get('ImageVersion', '')}".strip()}
