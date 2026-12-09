"""Thread-safe counters for request statistics."""


class Counter:
    def __init__(self):
        self._value = 0

    def increment(self, amount=1):
        current = self._value
        self._value = current + int(amount)

    @property
    def value(self):
        return self._value
