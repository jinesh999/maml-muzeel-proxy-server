# utils/system_monitor.py
# Uses psutil to provide CPU and memory stats

import psutil, time

class SystemMonitor:
    def __init__(self):
        pass

    def snapshot(self):
        "Return a dict with basic system stats."
        cpu = psutil.cpu_percent(interval=0.1)
        vm = psutil.virtual_memory()
        swap = psutil.swap_memory()
        return {
            "cpu_percent": cpu,
            "ram_total": vm.total,
            "ram_used": vm.used,
            "ram_free": vm.available,
            "ram_percent": vm.percent,
            "swap_total": swap.total,
            "swap_used": swap.used,
            "timestamp": time.time()
        }
