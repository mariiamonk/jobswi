import re
import unicodedata

GROUPS = (
    ('ML', 'Machine Learning', 'Машинное обучение'),
    ('DS', 'Data Scientist', 'Data Science', 'Специалист по данным'),
    ('ML Engineer', 'Machine Learning Engineer', 'ML инженер', 'Инженер машинного обучения', 'MLE'),
    ('Data Analyst', 'Аналитик данных', 'Аналитик по данным', 'DA'),
    ('Business Analyst', 'Бизнес аналитик', 'BA'),
    ('System Analyst', 'Systems Analyst', 'Системный аналитик'),
    ('Product Analyst', 'Продуктовый аналитик'),
    ('Data Engineer', 'Инженер данных', 'Дата инженер'),
    ('BI Analyst', 'BI аналитик', 'Business Intelligence Analyst'),
    ('QA', 'Тестировщик', 'Инженер по тестированию', 'Quality Assurance'),
    ('Product Manager', 'Менеджер продукта', 'Менеджер по продукту'),
    ('Project Manager', 'Менеджер проектов', 'Руководитель проекта'),
    ('DevOps', 'Девопс'),
    ('Бухгалтер', 'Accountant'),
    ('Рекрутер', 'Recruiter'),
    ('Sales Manager', 'Менеджер по продажам'),
    ('Software Engineer', 'Software Developer', 'Разработчик ПО', 'Программист'),
    *((f'{lang} Developer', f'{lang} Dev', f'{lang} разработчик',
       f'Разработчик {lang}', f'{lang} Engineer', f'Программист {lang}')
      for lang in ('Python', 'Java', 'C++', 'C#', '.NET', 'Go', 'PHP', 'Frontend', 'Backend', 'Fullstack')),
    ('JS', 'JavaScript'), ('TS', 'TypeScript'),
    ('Frontend', 'Front End', 'Фронтенд'), ('Backend', 'Back End', 'Бэкенд', 'Бекенд'),
)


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
