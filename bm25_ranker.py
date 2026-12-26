"""Length-normalized BM25 ranking and reciprocal rank scoring."""

import math
from collections import Counter
from inverted_index import tokenize

def analyze(data):
    docs={name:Counter(tokenize(text)) for name,text in data["documents"].items()}
    avg=sum(sum(x.values()) for x in docs.values())/max(1,len(docs))
    results=[]
    for query in data["queries"]:
        terms=set(tokenize(query["text"]))
        scored=[]
        for name,counts in docs.items():
            length=sum(counts.values())
            score=0.0
            for term in terms:
                freq=counts[term]
                if not freq: continue
                df=sum(term in d for d in docs.values())
                idf=math.log(1+(len(docs)-df+.5)/(df+.5))
                score+=idf*freq*2.5/(freq+1.5*(.25+.75*length/max(avg,1)))
            if score>0: scored.append((score,name))
        ranking=[name for score,name in sorted(scored,key=lambda x:(-x[0],x[1]))[:data["k"]]]
        rr=next((1/i for i,name in enumerate(ranking,1) if name in query["relevant"]),0)
        results.append({"query":query["text"],"ranking":ranking,"reciprocal_rank":rr})
    return {"queries":results,"mrr":sum(r["reciprocal_rank"] for r in results)/max(1,len(results))}
