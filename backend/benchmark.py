"""Run from the backend directory with the project virtual environment."""

import logging
from pathlib import Path
from statistics import median
from tempfile import TemporaryDirectory
from time import perf_counter

import yaml
from app.detection.engine import run
from app.main import create_app
from app.services.catalog import template
from app.services.synthetic import Generator, generate
from fastapi.testclient import TestClient

logging.getLogger("sigmaforge").disabled = True


def sample(fn):
    fn()
    times = []
    for _ in range(5):
        start = perf_counter()
        fn()
        times.append((perf_counter() - start) * 1000)
    return round(median(times), 2)


with TemporaryDirectory() as tmp:
    start = perf_counter()
    with TestClient(
        create_app(Path(tmp) / "bench.db"), base_url="http://localhost"
    ) as client:
        print("fresh startup", round((perf_counter() - start) * 1000, 2))
        for path in ["health", "rules", "datasets", "runs"]:
            url = "/api/v1/" + path
            assert client.get(url).status_code == 200
            print(path, sample(lambda url=url: client.get(url)))
        for n in [100, 500, 1000]:
            for key in ["powershell", "brute", "spray"]:
                params = Generator(
                    scenario=key,
                    quantity=n,
                    seed=42,
                    suspicious=100 if key != "powershell" else 30,
                )
                data = generate(params)
                text = yaml.safe_dump_all(template(key))
                print(
                    n,
                    key,
                    sample(lambda params=params: generate(params)),
                    sample(lambda text=text, data=data: run(text, data)),
                    run(text, data)["matched"],
                )
