"""Build a local TF-IDF index, evaluate ranked search using relevance judgments, and calculate reciprocal-rank and top-k recall metrics."""
from inverted_index import Index

def base_run(data):
    index = Index(data['documents'])
    rows = []
    k = data.get('k', 3)
    for q in data['queries']:
        ranked = index.search(q['text'], k)
        relevant = set(q['relevant'])
        matches = [name for score, name, _ in ranked if score > 0]
        rank = next((i + 1 for i, name in enumerate(matches) if name in relevant), None)
        rows.append({'query': q['text'], 'results': [{'id': name, 'score': round(score, 4), 'snippet': text[:120]} for score, name, text in ranked if score > 0], 'reciprocal_rank': 1 / rank if rank else 0, 'recall': len(set(matches) & relevant) / max(1, len(relevant))})
    return {'queries': rows, 'mean_reciprocal_rank': round(sum((r['reciprocal_rank'] for r in rows)) / max(1, len(rows)), 4)}


from bm25_ranker import analyze as engineering_analysis

def run(data):
    """Execute core and independent engineering analyses on a shared scenario."""
    report = base_run(data)
    return {**report, "engineering_analysis": engineering_analysis(data)}
