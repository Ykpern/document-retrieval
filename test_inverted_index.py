from inverted_index import Index
i = Index({'a': 'python python code', 'b': 'vehicle tires'})
assert i.search('python')[0][1] == 'a'
assert i.search('unseen')[0][0] == 0
print('Retrieval tests passed')
