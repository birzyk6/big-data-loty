# US flight punctuality, 1995–2004

Big Data project 1 at Cracow University of Technology, group GL02. Aleksander Homa and Bartosz Irzyk.

[Report in Polish](docs/sprawozdanie.pdf) · [Consultation notes](docs/konsultacje.md) · [Monthly results](results/monthly_1995_2004.csv) · [Chart](results/punctuality.png)

## Read a result from Python

From the repository root run `uv sync --locked`. In Cursor select `.venv/bin/python`. For Atlas, set `ATLAS_URI` in your environment or in the local `.env` file. Environment variables take precedence. A new checkout can start with `cp .env.example .env`. Each developer needs an Atlas database user's URI for local access.

```python
from flights.mongo import open_repository

with open_repository("atlas") as flights:
    september = flights.month("2001-09")
    if september is not None:
        print(september.cancelled_pct)  # 20.24
```

The same query works with `open_repository("local")` after importing the results into Docker. The return type is `MonthlyResult | None`. Pydantic validates CSV and MongoDB records. Publication accepts a `FlightRepository` protocol, and PyMongo implements its read and upsert operations. English model attributes map to the original field names in MongoDB so existing records remain readable.

## Run MongoDB with Docker

Set `MONGO_PASSWORD` in your local `.env` before starting a fresh data volume. Generate a password with `openssl rand -hex 32`. Keep this password for the lifetime of the volume. The current project checkout is already configured.

```bash
docker compose up -d --wait
uv run flights publish local results/monthly_1995_2004.csv
uv run flights month local 2001-09
docker compose stop
```

Compose publishes port 27117 on loopback. A one-time container prepares the server certificate and exports the public CA to `.mongo-client/ca.pem`. The official MongoDB image runs `docker/mongo/init.js` on its first startup and creates the `loty` user with read/write access to the `loty` database. The data and server keys live in named volumes. Python verifies the TLS certificate and authenticates with the local password.

## Reproduce the analysis

Use Bash, uv, curl, bzip2, shasum, JDK 11 and Apache Hadoop 3.4.2 with Streaming. Allow about 12 GB of free disk space. MongoDB and an internet connection are needed for publication. Python and the prepared CSV are sufficient to redraw the chart.

```bash
export JAVA_HOME=/path/to/jdk-11
export HADOOP_HOME=/path/to/hadoop-3.4.2
uv sync --locked
uv run flights hdfs start
uv run flights download {1995..2004}
uv run flights process data/{1995..2004}.csv.bz2 --output monthly.csv
diff -u results/monthly_1995_2004.csv monthly.csv
uv run flights plot monthly.csv chart.png
uv run flights publish atlas monthly.csv
uv run flights hdfs stop
```

The downloader checks the publisher's MD5 value for each archive. The import streams decompressed CSV into HDFS and identifies the file version by its archive hash. Each job has a separate output directory. Repeating publication updates the same monthly documents. The two MongoDB collections contain monthly results and four field definitions scraped from the US Bureau of Transportation Statistics.

For a short demonstration run `uv run flights download 1987`, then `uv run examples/demo.py` with Docker MongoDB running and the reference results loaded. `uv run flights analyze data/1987.csv.bz2` independently calculates the reference values. For a measurement of a specific HDFS input set, sum the byte sizes of the matching annual files. Additional demo files contribute to the total if you measure the entire directory. HDFS uses `.state/hdfs` by default. Set `FLIGHTS_STATE` before startup to select another storage directory.

## Repository layout

| Directory | Contents |
| --- | --- |
| `src/flights/models.py` | Pydantic data contracts and the repository protocol |
| `src/flights/services/` | Analyze flights, publish results and draw charts |
| `src/flights/sources/` | Dataverse downloader, CSV loader and BTS scraper |
| `src/flights/mongo/` | TLS connection setup and MongoDB repository |
| `src/flights/hadoop/` | HDFS lifecycle and Streaming job submission |
| `src/flights/hadoop/streaming/` | CSV parser, partial-record format, monthly counters, mapper and reducer |
| `src/flights/cli.py` | Command-line entrypoint |
| `examples/` | Runnable Python demonstration |
| `docker/mongo/` | Local certificates and first-run database user |
| `tests/` | Statistical, parsing, validation and database tests |
| `results/` | Verified CSV files and chart |
| `docs/` | Polish report and consultation notes |

## Commit hooks and GitHub Actions

Install the project's hook once per checkout:

```bash
uv sync --locked
uv run --locked pre-commit install
```

On commit, Ruff fixes lint findings and formats staged Python files. Review and stage any fixes before committing again. To run the same hooks over the whole repository, use `uv run --locked pre-commit run --all-files`.

Pushes and pull requests run three jobs:

| Job | Checks |
| --- | --- |
| Validate | Lockfile freshness, hook configuration, Ruff, mypy, Compose configuration, source distribution and wheel, CLI launch from the installed wheel |
| Test | Unit tests and upserts against a disposable MongoDB service on Python 3.11 and 3.14 |
| End-to-end | Eight real Data Expo records through HDFS and Hadoop Streaming, comparison with the Python reference, PNG generation, scraping a fixed HTML table, repeated TLS publication and readback in project Compose |

For everyday local checks use `uv run pytest -m "not e2e"` and `uv run mypy src/flights`. The repository integration test uses `TEST_MONGO_URI` for a disposable server and creates a unique test database. The end-to-end test requires its own disposable project database and an active HDFS. Its explicit opt-in is `RUN_FLIGHTS_E2E=1`; it writes sample results for October and November 1987. CI provisions fresh services for each run.

The manual **Read from MongoDB Atlas** workflow reads September 2001 with the repository's `ATLAS_URI` Actions secret. When rotating credentials, update both the GitHub secret and your local configuration.

[Data Expo 2009](https://doi.org/10.7910/DVN/HG7NV7) · [BTS dictionary](https://www.transtats.bts.gov/Fields.asp?gnoyr_VQ=FGJ) · [Apache Hadoop](https://hadoop.apache.org/docs/r3.4.2/hadoop-project-dist/hadoop-common/SingleCluster.html)
