"""Run once on the target machine. Runtime uses local files only."""
from app.services.semantic import PATH, MODEL_ID, compare, model
from types import SimpleNamespace


def main():
    if not (PATH/'modules.json').exists():
        from sentence_transformers import SentenceTransformer
        encoder = SentenceTransformer(MODEL_ID, device='cpu', trust_remote_code=False)
        PATH.parent.mkdir(exist_ok=True, parents=True)
        encoder.save(str(PATH))
    if model() is None:
        raise SystemExit('Модель не загружена. Проверь установку и JOBSWI_MODEL_PATH.')
    examples = [
        ('Аналитик','Строить отчёты, исследовать данные и метрики продукта',['SQL','Python'],
         'Работа с базой данных, расчёт продуктовых метрик и построение отчётов в SQL',
         'Классификация ветеринарных препаратов и кормов. Обязательно ветеринарное образование и опыт работы в аптеке.'),
        ('Продавец','Консультации покупателей магазина одежды и работа на кассе',['касса'],
         'Помогать покупателям выбирать одежду, консультировать по размерам, пробивать покупки на кассе',
         'Оптовые переговоры с застройщиками, холодные звонки и выезд на строительные объекты.')]
    for title, focus, skills, good, bad in examples:
        pref = SimpleNamespace(position=title,positions=[],focus=focus,skills=skills)
        rows = compare(pref,{'целевая':(title,good,True),'другая':(title,bad,True)})
        if rows['целевая']['mode']!='minilm':
            raise SystemExit('Ошибка вычисления эмбеддингов')
        print(title, {k:round(v['relevance'],3) for k,v in rows.items()})
        if rows['целевая']['relevance'] <= rows['другая']['relevance']:
            print('Внимание: проверь качество ранжирования для этого примера.')
    print('MiniLM готова. Перезапусти Uvicorn.')


if __name__ == '__main__':
    main()
