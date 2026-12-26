# Local Document Retrieval

A searchable document collection needs scoring and measurable retrieval quality, not simply a substring match. This example compares an inverted-index retrieval approach with BM25 ranking.

[![Tests](https://github.com/Ykpern/document-retrieval/actions/workflows/tests.yml/badge.svg)](https://github.com/Ykpern/document-retrieval/actions/workflows/tests.yml)

## What BM25 adds

The index tokenizes documents and produces ranked matches for queries. The evaluation uses supplied relevance labels and reciprocal rank. The BM25 ranker uses term frequency, inverse document frequency and length normalization, then calculates reciprocal rank per query.

Frequency alone can favor longer documents. BM25 introduces length normalization and frequency saturation; reciprocal rank evaluates the first relevant result, not how many matching words appear.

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

### Source paths

| Module | Responsibility | Code entry points |
| --- | --- | --- |
| [`inverted_index.py`](inverted_index.py) | Build and query the index | `tokenize`, `Index` |
| [`retrieval_evaluation.py`](retrieval_evaluation.py) | Retrieval ranking report (scenario orchestration) | `base_run`, `run` |
| [`bm25_ranker.py`](bm25_ranker.py) | Rank with BM25 and evaluate | `analyze` |

## Positional postings, phrase filtering and explainable relevance

[`BM25Index`](bm25_ranker.py) builds `term -> document -> token positions` once, so queries gather candidate documents from postings instead of rescanning every document. Phrase filtering intersects shifted positions; an optional `required_terms` list further narrows the candidates. The ranker exposes each term's frequency, document frequency, IDF and score contribution, plus a snippet centered near the first matching term.

```sh
python report_cli.py --input examples/positional-search.json --output search-report.json
```

The [four-document example](examples/positional-search.json) sets `explain: true`. The query `distributed cache` with that exact phrase returns only `c` and `a`; a query requiring `replicas` returns `a`. The index contains 20 terms with average document length 7.25 tokens. All judged relevant documents are retrieved (mean recall@3 = 1), while mean graded nDCG@3 is approximately 0.9447, reflecting the ordering of the two differently graded results.

### Reading the measures

| Metric | Interpretation |
| --- | --- |
| Precision@k | Relevant results divided by requested k |
| Recall@k | Retrieved relevant results divided by all judged relevant results |
| Average precision@k | Precision at relevant ranks, normalized by the attainable number of hits |
| nDCG@k | Discounted graded relevance divided by ideal discounted relevance |

`relevance` accepts grades from 0 to 5; supply the `relevant` IDs used by the original TF-IDF comparison too. The baseline intentionally does not apply the new phrase/required-term filters. These results demonstrate the implementation on a small local corpus, not a benchmark against a production search service.

## Ranking three tiny documents

Queries about Python testing and vehicle sensors match their labelled documents; the unmatched case contributes zero reciprocal rank. Average reciprocal rank is approximately two thirds in both evaluations.

`documents` maps IDs to text, `queries` contains `text` and relevant IDs, and `k` limits ranked results.

Input from [`examples/scenario.json`](examples/scenario.json):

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

| Measurement | Result | Report field |
| --- | --- | --- |
| Core retrieval MRR | `0.6667` | `mean_reciprocal_rank` |
| BM25 MRR on the sample | `0.6666666666666666` | `engineering_analysis.mrr` |
| BM25 rankings and reciprocal ranks | 3 items; first: `{"query": "python testing", "ranking": ["a"], "reciprocal_rank": 1.0}` | `engineering_analysis.queries` |

## Reproduce the simulation

**Runtime:** Python 3.12; no external Python packages required.

```sh
git clone https://github.com/Ykpern/document-retrieval.git
cd document-retrieval
python report_cli.py --input examples/scenario.json --output report.json
```

The report prints UTF-8 JSON; `--output` also saves it.

## Explore a different input

Add a long document that repeats a query term and compare its relative rank against a shorter relevant document.

## Model assumptions and limits

The sample corpus is small; there is no persistence, semantic embedding model or multilingual relevance benchmark.

## Algorithm verification

[`test_bm25_ranker.py`](test_bm25_ranker.py) checks the sample invariants, including:

```python
self.assertEqual(report['queries'][0]['ranking'][0], 'a')
self.assertEqual(report['queries'][2]['ranking'], [])
```

Commands in [GitHub Actions](.github/workflows/tests.yml):

```sh
python test_inverted_index.py
python test_retrieval_evaluation.py
python test_server.py
python test_bm25_ranker.py
python test_client.py
python test_batch_runner.py
python test_positional_index.py
```

<details>
<summary>Interactive replay — optional local interfaces</summary>

[`server.py`](server.py) and [`dashboard/`](dashboard/) provide the local editor:

```sh
python server.py --port 8000
```

Open <http://127.0.0.1:8000>; edit, run and export JSON.

In another terminal, run the [client](client.py) or [batch runner](batch_runner.py):

```sh
python client.py --port 8000 --input examples/scenario.json --output report.json
python batch_runner.py examples/batch.json --workers 2
```

- Read: `GET /api/info`, `GET /api/scenario`
- Execute: `POST /api/run`, `POST /api/batch` (body: `{"items": [...], "workers": 2}`). POST request bodies are limited to 256 KiB, with a five-second socket read timeout.
- Batch: ID + scenario per entry; 16 items, 4 workers maximum. Ordered results, isolated failures, successful-input SHA-256 fingerprints.

Raw HTTP request in PowerShell:

```powershell
curl.exe -s -H "Content-Type: application/json" --data-binary "@examples/scenario.json" http://127.0.0.1:8000/api/run
```

These interfaces bind to loopback for local experimentation.

</details>
