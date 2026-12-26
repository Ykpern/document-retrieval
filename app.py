import re, math
from collections import Counter

def tokenize(s):
    return re.findall('\\w+', s.lower())

class Index:

    def __init__(self, docs):
        self.docs = docs
        self.freq = {k: Counter(tokenize(v)) for k, v in docs.items()}
        self.idf = {w: math.log((len(docs) + 1) / (1 + sum((w in c for c in self.freq.values())))) + 1 for w in set().union(*self.freq.values())}

    def vector(self, c):
        return {w: v * self.idf[w] for w, v in c.items() if w in self.idf}

    def search(self, q, k=3):
        a = self.vector(Counter(tokenize(q)))
        norm = lambda x: math.sqrt(sum((v * v for v in x.values())))
        rows = []
        for name, c in self.freq.items():
            b = self.vector(c)
            d = norm(a) * norm(b)
            score = sum((v * b.get(w, 0) for w, v in a.items())) / d if d else 0
            rows.append((score, name, self.docs[name]))
        return sorted(rows, reverse=True)[:k]
if __name__ == '__main__':
    print(Index({'network': 'routing packet networks', 'python': 'python test automation'}).search('python testing'))
