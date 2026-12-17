"""Local multilingual vector retrieval and open-vocabulary lexical fallback."""
import hashlib
import logging
import math
import os
import re
from collections import OrderedDict
from functools import lru_cache
from pathlib import Path
from threading import RLock

from app.services.job_titles import normalize, title_matches

MODEL_ID = 'sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2'
PATH = Path(os.getenv('JOBSWI_MODEL_PATH', '~/.cache/jobswi/minilm-v1')).expanduser()
LOG = logging.getLogger('uvicorn.error')
_lock = RLock()
_cache = OrderedDict()


@lru_cache(maxsize=1)
def model():
    if not (PATH / 'modules.json').is_file():
        LOG.warning('JobSwi lexical mode: local embedding model missing')
        return None
    try:
        import torch
        raw = os.getenv('JOBSWI_THREADS', '2')
        threads = int(raw) if raw.isdigit() and len(raw) <= 3 else 2
        torch.set_num_threads(max(1, min(threads, os.cpu_count() or 2)))
        os.environ.setdefault('TOKENIZERS_PARALLELISM', 'false')
        from sentence_transformers import SentenceTransformer
        encoder = SentenceTransformer(str(PATH), device='cpu', local_files_only=True,
                                      trust_remote_code=False)
        LOG.info('JobSwi semantic mode: %s, CPU threads=%s', MODEL_ID, torch.get_num_threads())
        return encoder
    except Exception as exc:
        LOG.warning('Embedding model unavailable (%s)', type(exc).__name__)
        return None


def vectors(texts):
    with _lock:
        try:
            encoder = model()
            if encoder is None:
                return None
            keys = [hashlib.sha256(t.encode()).digest() for t in texts]
            missing = {k:t for k,t in zip(keys,texts) if k not in _cache}
            if missing:
                output = encoder.encode(list(missing.values()), batch_size=16,
                                        normalize_embeddings=True, show_progress_bar=False)
                for k, row in zip(missing, output):
                    if not all(math.isfinite(x) for x in row):
                        raise ValueError('bad vector')
                    _cache[k] = row
            result = [_cache[k] for k in keys]
            for k in keys:
                _cache.move_to_end(k)
            while len(_cache) > 2048:
                _cache.popitem(last=False)
            return result
        except Exception as exc:
            LOG.warning('Embedding inference unavailable (%s)', type(exc).__name__)
            return None


def tokens(value):
    # Short Russian stems also match common grammatical endings.
    return {t[:6] if len(t)>6 and t.isalpha() and not t.isascii() else t
            for t in normalize(value).split() if len(t)>2 or t in ('ml','ds','qa','go','js','би')}


def parts(text):
    # Score several parts separately so the company intro cannot hide job duties.
    lines = re.split(r'[\n;]+|(?<=\.)\s+', re.sub(r'<[^>]+>', ' ', text[:12000]))
    chunks = []
    for line in lines:
        for i in range(0,len(line),300):
            fragment = line[i:i+300].strip()
            if not fragment:
                continue
            if chunks and len(chunks[-1])+len(fragment)<320:
                chunks[-1] += ' '+fragment
            else:
                chunks.append(fragment)
    if len(chunks)>5:
        return [chunks[round(i*(len(chunks)-1)/4)] for i in range(5)]
    return chunks


def document(item, detail=None):
    snippet = item.get('snippet') or {}
    text = (detail or {}).get('description') or item.get('description') or ''
    tags = (detail or {}).get('skills') or [s.get('name','') for s in item.get('key_skills') or []]
    return '\n'.join(filter(None,[snippet.get('responsibility'),snippet.get('requirement'),
                                  ', '.join(tags), text]))


def compare(pref, docs):
    """docs maps external ID to (job title, work text, full description flag)."""
    if not docs:
        return {}
    focus = (getattr(pref,'focus',None) or '').strip()
    skills = ', '.join(pref.skills or [])[:300]
    context = ' '.join(filter(None,[focus, skills]))
    roles = list(dict.fromkeys([pref.position, *(pref.positions or [])]))[:8]
    query = '. '.join(filter(None,[focus, skills, pref.position])) or pref.position
    words = tokens(context)
    texts = [query, *roles]
    indices = {}
    for key,(title,body,_) in docs.items():
        first = len(texts)
        texts.extend([title, *parts(body)])
        indices[key] = (first,len(texts))
    matrix = vectors(texts)
    results = {}
    for key,(title,body,full) in docs.items():
        start,end = indices[key]
        coverage = len(words & tokens(body))/max(1,len(words))
        literal = title_matches(title,roles)
        affinity = None
        role = None
        if matrix is not None:
            def cos(i,j):
                return max(0., min(1., math.fsum(float(a)*float(b) for a,b in zip(matrix[i],matrix[j]))))
            role = max(cos(i,start) for i in range(1,len(roles)+1))
            affinity = max((cos(0,i) for i in range(start+1,end)),default=cos(0,start))
        enough = len(body.split())>=12 or (full and len(body.split())>=6)
        relevance = None
        reject = False
        if matrix is not None:
            if context and body.strip():
                relevance = .28*role + .57*affinity + .15*min(1.,coverage*3)
                reject = bool(focus and enough and coverage==0 and affinity<.26)
            else:
                relevance = max(role, .82 if literal else 0)
        elif context and enough:
            relevance = .3 + .7*min(1., coverage*3)
        results[key] = dict(mode='minilm' if matrix is not None else 'lexical',
                            relevance=relevance, role=role, affinity=affinity,
                            overlap=coverage, reject=reject)
    return results


def apply(features, info):
    base = features['score']
    relevance = info['relevance']
    features.update(version='hybrid-3.1', semantic=info, base=base)
    if relevance is not None:
        features['score'] = round(100*relevance if base is None else .55*base + 45*relevance)
    return features['score']
