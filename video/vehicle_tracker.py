"""Vehicle tracking placeholder.

For production/video accuracy, integrate a tracker (e.g., ByteTrack/DeepSORT)
to avoid recording the same vehicle repeatedly across frames.
"""


class SimpleDeduplicator:
    def __init__(self):
        self.seen = set()

    def is_new(self, plate_text: str) -> bool:
        key = (plate_text or "").strip().upper()
        if not key or key in self.seen:
            return False
        self.seen.add(key)
        return True
