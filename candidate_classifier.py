"""Offline shadow classifier, trained only on the versioned development set.

Word and character trigram TF-IDF cosine nearest-centroid classifier. Scores
and margin are diagnostic similarities, NOT calibrated probabilities.
"""
import csv
import hashlib
import math
import re
from collections import Counter
from functools import lru_cache
from pathlib import Path
from triage import CATEGORIES

VERSION="tfidf-centroid-v2.0"
DEVELOPMENT=Path(__file__).resolve().parent/"fixtures"/"development_v2.csv"

def features(message):
    words=re.findall(r"[a-z0-9]+",message.casefold())
    counts=Counter("word:"+w for w in words)
    for word in words:
        if len(word)<3:
            continue
        padded="^"+word+"$"
        for i in range(len(padded)-2):
            counts["tri:"+padded[i:i+3]]+=1
    return counts

def unit(vector):
    norm=math.sqrt(sum(v*v for v in vector.values()))
    return {k:v/norm for k,v in vector.items()} if norm else {}

def vectorize(counts,idf):
    return unit({k:(1+math.log(v))*idf[k]*(1 if k.startswith("word:") else .35)
                 for k,v in counts.items() if k in idf})

def train(rows):
    docs=[]
    seen=set()
    for row in rows:
        message=row["message"].strip()
        category=row["expected_category"]
        if not message or message.casefold() in seen or category not in CATEGORIES:
            raise ValueError("Invalid training data")
        seen.add(message.casefold())
        docs.append((category,features(message)))
    if set(cat for cat,_ in docs)!=set(CATEGORIES):
        raise ValueError("Development data must contain all categories")
    df=Counter()
    for _,counts in docs:
        df.update(counts.keys())
    idf={k:math.log((1+len(docs))/(1+n))+1 for k,n in df.items()}
    sums={cat:Counter() for cat in CATEGORIES}
    for cat,counts in docs:
        sums[cat].update(vectorize(counts,idf))
    return idf,{cat:unit(sums[cat]) for cat in CATEGORIES}

@lru_cache(maxsize=1)
def model():
    raw=DEVELOPMENT.read_bytes()
    digest=hashlib.sha256(raw).hexdigest()
    if digest!=DEVELOPMENT.with_suffix(".sha256").read_text().strip():
        raise ValueError("Development fixture checksum mismatch")
    import io
    rows=list(csv.DictReader(io.StringIO(raw.decode("utf-8"))))
    return train(rows)

def predict(message):
    if not isinstance(message,str) or not message.strip() or len(message)>10000:
        raise ValueError("Invalid message")
    idf,centroids=model()
    vector=vectorize(features(message),idf)
    scores={cat:sum(v*centroids[cat].get(k,0.0) for k,v in vector.items()) for cat in CATEGORIES}
    ranking=sorted(CATEGORIES,key=lambda cat:scores[cat],reverse=True)
    best,second=ranking[:2]
    margin=scores[best]-scores[second]
    if scores[best]<.05:
        category="general"
        attention="low_evidence"
    else:
        category=best
        attention="close_margin" if margin<.03 else "standard_review"
    return {"category":category,"version":VERSION,"scores":{k:round(v,6) for k,v in scores.items()},
            "margin":round(margin,6),"attention":attention,"requires_review":True}

def classify(message):
    result=predict(message)
    return result["category"],result["attention"]
