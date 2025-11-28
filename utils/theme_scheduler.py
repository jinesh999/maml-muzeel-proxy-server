# utils/theme_scheduler.py
# Returns a theme name depending on hour (demo)

import datetime

class ThemeScheduler:
    """
    Simple daily theme scheduler:
      - morning (6-12): light
      - afternoon (12-18): warm
      - evening (18-22): dark
      - night (22-6): midnight
    """

    def current_theme(self, now=None):
        if now is None:
            now = datetime.datetime.now()
        h = now.hour
        if 6 <= h < 12:
            return "light"
        if 12 <= h < 18:
            return "warm"
        if 18 <= h < 22:
            return "dark"
        return "midnight"
