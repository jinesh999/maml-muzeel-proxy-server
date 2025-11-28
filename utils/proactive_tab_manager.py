# utils/proactive_tab_manager.py
# Detect browser processes consuming memory and "suggest" close.
# NOTE: actually closing browser tabs programmatically requires
# devtools protocol or automation. Here we provide detection + optional kill.

import psutil, time, logging

logger = logging.getLogger("tabs")

BROWSER_NAMES = ("chrome.exe", "msedge.exe", "firefox.exe", "chrome", "msedge", "firefox")

class ProactiveTabManager:
    def __init__(self):
        self.last_checked = 0

    def list_heavy_browser_procs(self, mem_threshold_mb=200):
        heavy = []
        for p in psutil.process_iter(["pid","name","memory_info","create_time"]):
            try:
                name = (p.info.get("name") or "").lower()
                if any(b in name for b in BROWSER_NAMES):
                    mem_mb = p.info["memory_info"].rss / (1024*1024)
                    if mem_mb >= mem_threshold_mb:
                        heavy.append({"pid": p.info["pid"], "name": p.info["name"], "mem_mb": mem_mb})
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                continue
        return heavy

    def kill_process(self, pid: int):
        try:
            p = psutil.Process(pid)
            p.terminate()
            return True
        except Exception as e:
            logger.exception("Failed to terminate pid %s: %s", pid, e)
            return False
