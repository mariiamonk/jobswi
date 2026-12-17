import re
import unicodedata

import json
from pathlib import Path

# Optional query expansion for the upstream keyword API. Never a role classifier.
GROUPS = json.loads(Path(__file__).with_name('search_aliases.json').read_text(encoding='utf-8'))


def normalize(value):
    value = unicodedata.normalize('NFKC', value).casefold().replace('ё', 'е')
    return ' '.join(re.findall(r'\.net\b|[^\W_]+(?:\+\+|#)?', value))


ALIASES = {normalize(term): group for group in GROUPS for term in group}


def get_title_terms(preference):
    terms = {}
    for value in [preference.position, *(preference.positions or [])]:
        name = ' '.join(unicodedata.normalize('NFKC', value or '').replace('"', ' ').replace('\\', ' ').split())
        for term in (name, *ALIASES.get(normalize(name), ())):
            key = normalize(term)
            if key:
                terms.setdefault(key, term)
    return list(terms.values())


def title_matches(name, terms):
    title = f' {normalize(name)} '
    return any(f' {normalize(term)} ' in title for term in terms)
