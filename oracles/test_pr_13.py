import sys
import threading

from shop import stats


def test_concurrent_increments_are_not_lost():
    old = sys.getswitchinterval()
    sys.setswitchinterval(1e-6)
    try:
        counter = stats.Counter()

        def work():
            for _ in range(20000):
                counter.increment()

        threads = [threading.Thread(target=work) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
    finally:
        sys.setswitchinterval(old)
    assert counter.value == 8 * 20000
