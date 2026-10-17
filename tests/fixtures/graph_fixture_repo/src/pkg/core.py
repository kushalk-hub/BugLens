from .util import helper


class CoreRunner:
    def run(self, value: int) -> int:
        return helper(value)


def prime(value: int) -> int:
    runner = CoreRunner()
    return runner.run(value)
