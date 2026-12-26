"""Positional inverted index, explainable BM25 and graded retrieval evaluation."""
import math
import re
from collections import defaultdict
from inverted_index import tokenize


class BM25Index:
    def __init__(self, documents, k1=1.5, b=0.75):
        if not math.isfinite(k1) or k1<=0 or not math.isfinite(b) or not 0<=b<=1:
            raise ValueError('Invalid BM25 parameters')
        self.documents=dict(documents); self.k1=k1; self.b=b
        self.postings=defaultdict(dict); self.lengths={}
        for name,text in self.documents.items():
            if not isinstance(name,str) or not isinstance(text,str): raise ValueError('Text documents required')
            words=tokenize(text); self.lengths[name]=len(words)
            positions=defaultdict(list)
            for i,word in enumerate(words): positions[word].append(i)
            for word,offsets in positions.items(): self.postings[word][name]=tuple(offsets)
        self.average_length=sum(self.lengths.values())/max(1,len(self.lengths))

    def phrase_matches(self,phrase):
        words=tokenize(phrase)
        if not words: return set(self.documents)
        candidates=set(self.postings.get(words[0],{}))
        for word in words[1:]: candidates.intersection_update(self.postings.get(word,{}))
        result=set()
        for name in candidates:
            starts=set(self.postings[words[0]][name])
            for offset,word in enumerate(words[1:],1):
                starts.intersection_update(position-offset for position in self.postings[word][name])
            if starts: result.add(name)
        return result

    def snippet(self,name,terms):
        original=self.documents[name]
        first=next((m.start() for m in re.finditer(r'\w+',original) if m.group().lower() in terms),0)
        start=max(0,first-40)
        return {'text':original[start:start+120],'offset':start}

    def search(self,query,k=3,phrase='',required_terms=()):
        if type(k) is not int or not 1<=k<=1000: raise ValueError('Invalid top-k')
        if not isinstance(query,str) or not isinstance(phrase,str) or not isinstance(required_terms,(list,tuple)) or any(not isinstance(term,str) for term in required_terms):
            raise ValueError('Query, phrase and required terms must be text')
        terms=sorted(set(tokenize(query)))
        required=set(word for term in required_terms for word in tokenize(term))
        candidates=set()
        for term in terms:candidates.update(self.postings.get(term,{}))
        if phrase:candidates.intersection_update(self.phrase_matches(phrase))
        for term in required:candidates.intersection_update(self.postings.get(term,{}))
        rows=[]
        for name in candidates:
            length=self.lengths[name]; contributions=[]
            for term in terms:
                posting=self.postings.get(term,{})
                freq=len(posting.get(name,()))
                if not freq:continue
                df=len(posting); idf=math.log(1+(len(self.documents)-df+.5)/(df+.5))
                norm=1-self.b+self.b*length/max(self.average_length,1)
                value=idf*freq*(self.k1+1)/(freq+self.k1*norm)
                contributions.append({'term':term,'frequency':freq,'document_frequency':df,'idf':idf,'contribution':value})
            score=sum(x['contribution'] for x in contributions)
            if score>0:
                rows.append({'id':name,'score':score,'length':length,'terms':contributions,'snippet':self.snippet(name,set(terms))})
        return sorted(rows,key=lambda x:(-x['score'],x['id']))[:k]


def retrieval_metrics(ranking,relevance,k):
    if type(k) is not int or k<=0: raise ValueError('Invalid top-k')
    if not isinstance(relevance,dict) or any(type(v) not in (int,float) or not math.isfinite(v) or not 0<=v<=5 for v in relevance.values()):
        raise ValueError('Relevance grades must be numeric from 0 to 5')
    relevant={name for name,grade in relevance.items() if grade>0}
    hits=0; precision_sum=0; rr=0; dcg=0
    for position,name in enumerate(ranking[:k],1):
        grade=relevance.get(name,0)
        dcg+=(2**grade-1)/math.log2(position+1)
        if grade>0:
            hits+=1; precision_sum+=hits/position
            if not rr:rr=1/position
    ideal=sum((2**grade-1)/math.log2(i+1) for i,grade in enumerate(sorted(relevance.values(),reverse=True)[:k],1))
    return {'precision_at_k':hits/k,'recall_at_k':hits/len(relevant) if relevant else 0,
            'reciprocal_rank':rr,'average_precision_at_k':precision_sum/min(len(relevant),k) if relevant else 0,
            'ndcg_at_k':dcg/ideal if ideal else 0}


def analyze(data):
    index=BM25Index(data['documents']); k=data.get('k',3)
    results=[]; explained=[]
    for query in data['queries']:
        rows=index.search(query['text'],k,query.get('phrase',''),query.get('required_terms',[]))
        ranking=[row['id'] for row in rows]
        grades=query['relevance'] if 'relevance' in query else {name:1 for name in query['relevant']}
        metrics=retrieval_metrics(ranking,grades,k)
        results.append({'query':query['text'],'ranking':ranking,'reciprocal_rank':metrics['reciprocal_rank']})
        if data.get('explain'):
            explained.append({'query':query['text'],'phrase':query.get('phrase',''),'required_terms':query.get('required_terms',[]),
                              'matches':rows,'metrics':metrics})
    report={'queries':results,'mrr':sum(r['reciprocal_rank'] for r in results)/max(1,len(results))}
    if data.get('explain'):
        report['search_details']=explained
        report['mean_metrics']={key:sum(row['metrics'][key] for row in explained)/max(1,len(explained))
                                for key in ('precision_at_k','recall_at_k','reciprocal_rank','average_precision_at_k','ndcg_at_k')}
        report['index_stats']={'documents':len(index.documents),'terms':len(index.postings),'average_length':index.average_length}
    return report
