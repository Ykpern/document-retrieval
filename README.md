# Local Document Retrieval

[![Tests](https://github.com/Ykpern/document-retrieval/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/document-retrieval/actions/workflows/tests.yml)

A searchable document collection needs scoring and measurable retrieval quality, not simply a substring match. This example compares an inverted-index retrieval approach with BM25 ranking.

## How it works

The index tokenizes documents and produces ranked matches for queries. The evaluation uses supplied relevance labels and reciprocal rank. The BM25 ranker uses term frequency, inverse document frequency and length normalization, then calculates reciprocal rank per query.

### BM25 ranking and reciprocal rank

The BM25 analysis scores one query against the tokenized corpus, keeps positive candidates and evaluates the first relevant rank.

```mermaid
flowchart TD
    A["Document corpus"] --> B["Token counts and average document length"]
    Q["Query and relevance IDs"] --> C["Unique query terms"]
    B --> P["Select document and initialize score"]
    P --> D["Examine next query term"]
    C --> P
    D --> E{"Term occurs in document?"}
    E -->|No| F["Skip term contribution"]
    E -->|Yes| G["Calculate IDF and length-normalized term score"]
    G --> H["Add score"]
    F --> I{"Terms remain?"}
    H --> I
    I -->|Yes| D
    I -->|No| J{"Document score positive?"}
    J -->|Yes| K["Retain candidate"]
    J -->|No| L["Discard candidate"]
    K --> U{"More documents?"}
    L --> U
    U -->|Yes| P
    U -->|No| M["Sort pooled candidates and keep top k"]
    M --> N["Find first relevant rank or zero"]
    N --> O["Mean reciprocal rank across queries"]
```

## Getting started

**Requirements:** Python 3.12 (CI version). The repository has no third-party package installation step.

```sh
git clone https://github.com/Ykpern/document-retrieval.git
cd document-retrieval
```

Run the complete example without starting a server:

```sh
python report_cli.py --input examples/scenario.json --output report.json
```

For the interactive workbench, start the local service:

```sh
python server.py --port 8000
```

Visit <http://127.0.0.1:8000>. The page loads a sample scenario, lets you edit its JSON, sends it to the local workflow and displays the returned report. Use the export feature to save a JSON result.

## Input and sample results

`documents` maps IDs to text, `queries` contains `text` and relevant IDs, and `k` limits ranked results.

| Field | Shape in the fixture |
| --- | --- |
| `documents` | object (3 keys) |
| `queries` | array (3 items; object) |
| `k` | integer |

The shipped input in `examples/scenario.json` is reproduced below.

```json
{
  "documents": {
    "a": "python code testing",
    "b": "vehicle sensor data",
    "c": "cloud deployment"
  },
  "queries": [
    {
      "text": "python testing",
      "relevant": [
        "a"
      ]
    },
    {
      "text": "vehicle sensor",
      "relevant": [
        "b"
      ]
    },
    {
      "text": "unknown",
      "relevant": []
    }
  ],
  "k": 2
}
```

### What to look for in the report

The values below come from an actual local run of the shipped fixture. Arrays and long objects are summarized where necessary; the full command output contains every field. Timings, random IDs or platform-dependent measurements can vary.

| Result field | Meaning | Sample result |
| --- | --- | --- |
| `mean_reciprocal_rank` | Core retrieval MRR | `0.6667` |
| `engineering_analysis.mrr` | BM25 MRR on the sample | `0.6666666666666666` |
| `engineering_analysis.queries` | BM25 rankings and reciprocal ranks | 3 items; first: `{"query": "python testing", "ranking": ["a"], "reciprocal_rank": 1.0}` |

The `engineering_analysis` section comes from `bm25_ranker.py`. It uses the assumptions described in the implementation notes above.

### Experiment

Add a long document that repeats a query term and compare its relative rank against a shorter relevant document.

## Repository map

| File or directory | Responsibility |
| --- | --- |
| [`inverted_index.py`](inverted_index.py) | Build and query the index. |
| [`retrieval_evaluation.py`](retrieval_evaluation.py) | Parse the current scenario and assemble the primary and independent reports. |
| [`bm25_ranker.py`](bm25_ranker.py) | Rank with BM25 and evaluate. |
| [`examples/scenario.json`](examples/scenario.json) | Reproducible input used by the report and tests. |
| `report_cli.py` | Offline JSON entry point, validation and optional atomic report output. |
| `server.py` | Loopback HTTP API and static workbench assets. |
| `client.py` | Local HTTP client with JSON responses and structured errors. |
| `batch_runner.py` / `examples/batch.json` | Bounded concurrent execution and its runnable input. |
| `dashboard/` | HTML, CSS and JavaScript for the scenario editor and report view. |
| `test_*` | Standalone core tests plus scenario, analysis and integration verification. |
| `.github/workflows/tests.yml` | CI commands for the repository. |

## Local API and batch execution

The service listens on loopback; it is for development rather than public deployment. While the server is running, the Python client can execute the same scenario through HTTP:

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
```

| Method | Endpoint | Behavior |
| --- | --- | --- |
| `GET` | `/api/info` | Project title and request-size metadata. |
| `GET` | `/api/scenario` | Complete sample scenario. |
| `POST` | `/api/run` | Accept one JSON scenario and return its report. |
| `POST` | `/api/batch` | Accept `{ "items": [...], "workers": 2 }` and return ordered per-scenario results. |

Example of an equivalent request in PowerShell (with the server running):

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

Run several scenarios locally without HTTP:

```sh
python batch_runner.py examples/batch.json --workers 2
```

Each batch entry includes a unique ID and a scenario object. The batch runner accepts up to sixteen scenarios and four workers, preserves input order, isolates invalid entries and includes a SHA-256 fingerprint of each successful input. No report is written unless an output path is explicitly requested.

## Tests

The scenario and `bm25_ranker.py` tests check sample-specific behavior, the merged report and preservation of the input. Server and client tests make real loopback HTTP requests; the batch tests cover bounded execution, order and failure isolation.

A regression check from [`test_bm25_ranker.py`](test_bm25_ranker.py) pins the following sample expectations (excerpt):

```python
self.assertEqual(report['queries'][0]['ranking'][0], 'a')
self.assertEqual(report['queries'][2]['ranking'], [])
```

Run the same standalone test scripts configured in GitHub Actions:

```sh
python test_inverted_index.py
python test_retrieval_evaluation.py
python test_server.py
python test_bm25_ranker.py
python test_client.py
python test_batch_runner.py
```

## Scope and trade-offs

The sample corpus is small; there is no persistence, semantic embedding model or multilingual relevance benchmark.
