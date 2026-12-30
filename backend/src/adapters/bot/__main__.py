import asyncio

from adapters.bot import run_polling


def main() -> None:
    asyncio.run(run_polling())


if __name__ == "__main__":
    main()
