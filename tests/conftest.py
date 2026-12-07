import asyncio

import pytest


@pytest.fixture
def run_async():
    def run(coroutine):
        return asyncio.run(coroutine)

    return run
