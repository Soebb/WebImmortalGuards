"""Adaptive first-payload fragmentation."""
import random
import time


def send_fragmented(data, sock, max_fragments=300, min_fragment_size=16, delay=0.001):
    """Send data in bounded fragments without requesting impossible split points.

    Small payloads are sent as-is. Larger payloads are split into at most
    max_fragments pieces, while keeping the average piece size above the
    configured minimum where possible.
    """
    if not data:
        return
    if max_fragments < 1 or min_fragment_size < 1 or delay < 0:
        raise ValueError("Invalid fragmentation settings")

    length = len(data)
    fragment_count = min(max_fragments, max(1, length // min_fragment_size))
    if fragment_count <= 1:
        sock.sendall(data)
        return

    split_points = sorted(random.sample(range(1, length), fragment_count - 1))
    start = 0
    for end in split_points:
        sock.sendall(data[start:end])
        start = end
        if delay:
            time.sleep(delay)
    sock.sendall(data[start:])
