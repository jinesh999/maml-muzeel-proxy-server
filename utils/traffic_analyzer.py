# utils/traffic_analyzer.py
# Simple traffic recorder + spike detector

import time, threading, logging
from collections import deque

logger = logging.getLogger("traffic")

class TrafficAnalyzer:
    """
    Record timestamps of requests and detect spikes.
    - record_request(url)
    - get_rate(window_seconds=60)
    - is_spike(threshold=100)  # requests per minute
    """

    def __init__(self):
        self.requests = deque()  # store timestamps (float)
        self.lock = threading.Lock()

    def record_request(self, url: str):
        with self.lock:
            now = time.time()
            self.requests.append(now)
            # keep last 10 minutes
            cutoff = now - 600
            while self.requests and self.requests[0] < cutoff:
                self.requests.popleft()
        logger.debug("Recorded request %s", url)

    def get_rate(self, window_seconds=60):
        with self.lock:
            now = time.time()
            cutoff = now - window_seconds
            return sum(1 for t in self.requests if t >= cutoff)

    def is_spike(self, window_seconds=60, threshold=50):
        rate = self.get_rate(window_seconds)
        logger.debug("Traffic rate %d / %ds", rate, window_seconds)
        return rate >= threshold
