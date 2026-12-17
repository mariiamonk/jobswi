"""Small interpretable dictionary. No automatic claims about undeclared skills."""
import re
from app.services.job_titles import normalize

ALIASES = {'exel':'excel','эксель':'excel','питон':'python','js':'javascript',
           'ts':'typescript','postgres':'postgresql','ml':'machine learning',
           'машинное обучение':'machine learning','машинного обучения':'machine learning',
           'машинным обучением':'machine learning','пандас':'pandas','sklearn':'scikit learn',
           'powerbi':'power bi','dl':'deep learning','докер':'docker'}
VOCAB = set(('python sql pandas numpy excel docker kubernetes git linux airflow kafka spark '
             'postgresql java javascript typescript scala go pytorch tensorflow redis fastapi '
             'django clickhouse tableau mysql c++ c# .net react vue figma jira bash hadoop '
             'catboost xgboost nlp opencv').split()) | {'power bi','scikit learn','machine learning','deep learning'}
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


def direction(title, preference):
    """Distinguish generic analyst matches from the requested specialty."""
    def domains(s):
        s = ' '+normalize(s)+' '
        patterns = {
            'ml':r' ml | ds | machine learning | data scien| машинн\w* обуч| нейросет| глубок\w* обуч',
            'data':r' аналитик\w* данных | data analyst | bi аналитик',
            'business':r' бизнес аналитик| business analyst',
            'finance':r' финансов\w* аналитик| financial analyst',
            'system':r' системн\w* аналитик| system[s]? analyst',
            'product':r' продуктов\w* аналитик| product analyst',
        }
        return {k for k,p in patterns.items() if re.search(p,s)}
    goals = set().union(*(domains(p) for p in (preference.position, *(preference.positions or [])) if p))
    actual = domains(title)
    if goals and actual and not goals & actual:
        return 0.72 if 'data' in actual | goals and 'ml' in actual | goals else 0.35
    return None
