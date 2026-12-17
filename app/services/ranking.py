"""Deterministic ranking. All coefficients are preferences, not probabilities."""
from app.services.job_titles import normalize

LEVELS = ('noExperience', 'between1And3', 'between3And6', 'moreThan6')


def levels(target):
    if not target:
        return None
    if target not in LEVELS:
        return (target,)
    i = LEVELS.index(target)
    return LEVELS[max(0, i-1):i+2]


def experience_score(target, actual):
    if not target or not actual:
        return None
    if target == actual:
        return 1.0
    if actual not in levels(target):
        return 0.0
    return 0.7 if LEVELS.index(actual) < LEVELS.index(target) else 0.45


def title_score(name, preference):
    title = normalize(name)
    explicit = {normalize(p) for p in (preference.position, *(preference.positions or [])) if p}
    if title in explicit:
        return 1.0
    if any(f' {term} ' in f' {title} ' for term in explicit):
        return 0.94
    return 0.88  # synonym accepted by title filter


def skills_score(skills, text, tags):
    aliases = {'exel': 'excel', 'эксель': 'excel', 'питон': 'python',
               'js': 'javascript', 'ts': 'typescript', 'postgres': 'postgresql',
               'ml': 'machine learning', 'машинное обучение': 'machine learning'}
    def canonical(s):
        key = normalize(s)
        return aliases.get(key, key)
    wanted = {canonical(s) for s in skills if normalize(s)}
    if not wanted:
        return None
    words = ' ' + normalize(text) + ' '
    found = {canonical(s) for s in tags}
    for term in wanted | set(aliases):
        if f' {term} ' in words:
            found.add(canonical(term))
    return len(wanted & found) / len(wanted)


def combine(scores, priorities, title):
    order = dict.fromkeys([*(priorities or []), *scores])
    active = [key for key in order if scores.get(key) is not None]
    matched = [key for key in active if scores[key] > 0 and
               (key != 'experience' or scores[key] == 1)]
    if not active:
        return None, matched
    # Relative weights range from 2 to 1. Keep a meaningful share for the last criterion.
    weights = {k: 1 + (len(active)-i-1)/max(1, len(active)-1) for i,k in enumerate(active)}
    value = sum(scores[k]*weights[k] for k in active) / sum(weights.values())
    return round(15*title + 85*value), matched
