import uvicorn

from virtual_card_auto_lock.api import create_app

app = create_app()


def run() -> None:
    uvicorn.run(
        "virtual_card_auto_lock.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    run()
