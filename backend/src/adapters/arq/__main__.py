import asyncio
from typing import Any, cast

from arq.worker import run_worker

from adapters.arq.main import WorkerSettings


def main() -> None:
    asyncio.run(run_worker(cast(Any, WorkerSettings)).async_run())


if __name__ == "__main__":
    main()
