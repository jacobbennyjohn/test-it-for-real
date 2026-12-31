"""PLANTED BUG `slow-list`."""

import random
import time


def maybe_delay(bugs: frozenset[str]) -> None:
    if "slow-list" in bugs:
        time.sleep(random.uniform(0, 3))
