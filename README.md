# US flight punctuality, 1995–2004

Monthly delays and cancellations for 57.5 million US flights, processed with HDFS and Hadoop Streaming. Big Data project 1, Cracow University of Technology · GL02 · Aleksander Homa and Bartosz Irzyk.

[Consultation slides (PPTX)](docs/konsultacje.pptx) · [Slides (PDF)](docs/konsultacje.pdf) · [Report (PDF)](docs/sprawozdanie.pdf) · [Monthly results (CSV)](results/monthly_1995_2004.csv) · [Charts](results/) · [Dataset](https://doi.org/10.7910/DVN/HG7NV7)

## Run the analysis

```bash
uv run benchmark
```

**First run:** install uv, curl, JDK 11 and Hadoop 3.4.2 with Streaming. Copy `.env.example` to `.env` and set `JAVA_HOME` and `HADOOP_HOME`. Allow about 12 GB of disk space and internet access.

The benchmark downloads the data, starts HDFS as needed, checks all 120 months against the reference CSV and writes the CSV and charts to `.state/benchmark/`.

## Optional MongoDB publication

- **Atlas:** set `ATLAS_URI` in `.env`, then run `uv run benchmark --publish atlas`.
- **Local:** set `MONGO_PASSWORD` before the first startup, run `docker compose up -d --wait`, then `uv run benchmark --publish local`.

Read a saved month with `uv run flights month atlas 2001-09` (or use `local`).

## Development

Install the commit hooks with `uv run pre-commit install`. Run the local tests with `uv run pytest -m "not e2e"`. [GitHub Actions](.github/workflows/ci.yml) also tests the full Hadoop and MongoDB flow.
