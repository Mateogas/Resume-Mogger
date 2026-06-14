import time

from app.ratelimit import SlidingWindowLimiter


def test_allows_up_to_limit_then_blocks():
    lim = SlidingWindowLimiter(limit=3, window=60)
    assert lim.check("ip1") is None
    assert lim.check("ip1") is None
    assert lim.check("ip1") is None
    blocked = lim.check("ip1")
    assert blocked is not None and blocked > 0  # 4th hit blocked, returns retry-after


def test_separate_keys_independent():
    lim = SlidingWindowLimiter(limit=1, window=60)
    assert lim.check("a") is None
    assert lim.check("b") is None  # different key, own budget
    assert lim.check("a") is not None


def test_window_slides():
    lim = SlidingWindowLimiter(limit=1, window=0.2)
    assert lim.check("ip") is None
    assert lim.check("ip") is not None  # blocked
    time.sleep(0.25)
    assert lim.check("ip") is None  # window passed, allowed again


def test_zero_limit_disables():
    lim = SlidingWindowLimiter(limit=0, window=60)
    for _ in range(100):
        assert lim.check("ip") is None
