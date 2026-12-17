"""Small interpretable dictionary. No automatic claims about undeclared skills."""
import re
from app.services.job_titles import normalize

import json
from pathlib import Path

_dictionary = json.loads(Path(__file__).with_name('search_skills.json').read_text(encoding='utf-8'))
ALIASES = _dictionary['aliases']
VOCAB = set(_dictionary['terms'])
OPTIONAL = re.compile(r'желательн|плюсом|будет плюсом|преимуществ|nice to have|optional|приветств')
NEGATIVE = re.compile(r'не требу|не обязател|без знания|не нужен|не нужна|not required')
REQUIRED = re.compile(r'требован|обязател|необходим|ожидаем|must have|requirements|вы знаете')
RESET = re.compile(r'^(условия|обязанности|мы предлагаем|задачи|о компании|responsibilities)')


def canonical(s):
    key = normalize(s)
    return ALIASES.get(key, key)


def evidence(skills, text, tags):
    wanted = {canonical(s) for s in skills} - {''}
    known = VOCAB | wanted
    found = {canonical(t) for t in tags} & known
    required, optional, ignored = set(), set(), set()
    mode = None
    terms = known | set(ALIASES)
    for line in re.split(r'[\n;!?]+|(?<=\.)\s+', text):
        words = normalize(line)
        if not words:
            continue
        if RESET.search(words):
            mode = None
        kind = 'ignore' if NEGATIVE.search(words) else 'optional' if OPTIONAL.search(words) else 'required' if REQUIRED.search(words) else None
        hits = {ALIASES.get(t,t) for t in terms if f' {t} ' in f' {words} '}
        if not hits and kind in ('optional','required') and len(words) < 70:
            mode = kind
        if kind == 'ignore':
            ignored |= hits
        else:
            found |= hits
            if (kind or mode) == 'required':
                required |= hits
            elif (kind or mode) == 'optional':
                optional |= hits
    found -= ignored - required
    optional = (optional & found) - required
    overlap = found & wanted
    interest = len(overlap)/len(wanted) if wanted and found else None
    coverage = len(required & wanted)/len(required) if required and wanted else None
    value = interest
    if coverage is not None:
        value = 0.4*interest + 0.6*coverage
    return dict(value=value, interest=interest, coverage=coverage, matched=sorted(overlap),
                missing=sorted(required-wanted) if wanted else [], optional=sorted(optional))
