from flask import Flask, render_template, request, jsonify
from datetime import datetime
import requests
import json
import re

app = Flask(__name__)

# ===== ПОДКЛЮЧЕНИЕ К SUPABASE =====
SUPABASE_URL = "https://clahpjysjxqeyfzyvfyc.supabase.co"
SUPABASE_KEY = "sb_publishable_JuoqX_nnQZg2LMjBLEh-yQ_hvOMfukz"

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json"
}

PARTS_OF_SPEECH = [
    'существительное', 'прилагательное', 'числительное', 'местоимение',
    'глагол', 'причастие', 'деепричастие', 'наречие', 'категория состояния',
    'предлог', 'союз', 'частица', 'междометие'
]

# ===== АВТОМАТИЧЕСКАЯ ЛЕММАТИЗАЦИЯ =====

# Исключения (слова, которые не подчиняются правилам)
EXCEPTIONS = {
    'я': 'я', 'меня': 'я', 'мне': 'я', 'мной': 'я', 'мною': 'я',
    'ты': 'ты', 'тебя': 'ты', 'тебе': 'ты', 'тобой': 'ты', 'тобою': 'ты',
    'он': 'он', 'его': 'он', 'нему': 'он', 'ним': 'он',
    'она': 'она', 'её': 'она', 'ней': 'она',
    'оно': 'оно',
    'мы': 'мы', 'нас': 'мы', 'нам': 'мы', 'нами': 'мы',
    'вы': 'вы', 'вас': 'вы', 'вам': 'вы', 'вами': 'вы',
    'они': 'они', 'их': 'они', 'ним': 'они', 'ними': 'они',
    'быть': 'быть', 'есть': 'быть', 'был': 'быть', 'была': 'быть', 'было': 'быть', 'были': 'быть',
}


def get_lemma(word):
    """Возвращает нормальную форму слова (лемму) на основе окончаний"""
    word_lower = word.lower()

    # Проверяем исключения
    if word_lower in EXCEPTIONS:
        return EXCEPTIONS[word_lower]

    # Определяем, похоже ли слово на глагол
    if word_lower.endswith('ть') or word_lower.endswith('ти'):
        return word_lower  # инфинитив

    # Обработка существительных и прилагательных
    # Удаляем окончания падежей

    # Родительный падеж: -а, -я
    if word_lower.endswith('а') and len(word_lower) > 3:
        # проверяем, не окончание ли это -ия
        if word_lower.endswith('ия'):
            return word_lower[:-2] + 'ия'
        return word_lower[:-1]

    if word_lower.endswith('я') and len(word_lower) > 3:
        if word_lower.endswith('ия'):
            return word_lower[:-2] + 'ия'
        return word_lower[:-1]

    # Дательный падеж: -у, -ю
    if word_lower.endswith('у') and len(word_lower) > 3:
        if word_lower.endswith('ию'):
            return word_lower[:-2] + 'ий'
        return word_lower[:-1]

    if word_lower.endswith('ю') and len(word_lower) > 3:
        if word_lower.endswith('ию'):
            return word_lower[:-2] + 'ий'
        return word_lower[:-1]

    # Творительный падеж: -ом, -ем, -ой, -ей
    if word_lower.endswith('ом') and len(word_lower) > 4:
        return word_lower[:-2]
    if word_lower.endswith('ем') and len(word_lower) > 4:
        return word_lower[:-2]
    if word_lower.endswith('ой') and len(word_lower) > 4:
        return word_lower[:-2]
    if word_lower.endswith('ей') and len(word_lower) > 4:
        return word_lower[:-2]

    # Предложный падеж: -е
    if word_lower.endswith('е') and len(word_lower) > 3:
        if word_lower.endswith('ие'):
            return word_lower[:-2] + 'ие'
        return word_lower[:-1]

    # Множественное число: -ы, -и, -а, -я
    if word_lower.endswith('ы') and len(word_lower) > 3:
        return word_lower[:-1]
    if word_lower.endswith('и') and len(word_lower) > 3:
        if word_lower.endswith('ии'):
            return word_lower[:-2] + 'ия'
        return word_lower[:-1]
    if word_lower.endswith('а') and len(word_lower) > 3:
        if word_lower.endswith('ия'):
            return word_lower[:-2] + 'ия'
        return word_lower[:-1]
    if word_lower.endswith('я') and len(word_lower) > 3:
        if word_lower.endswith('ия'):
            return word_lower[:-2] + 'ия'
        return word_lower[:-1]

    # Прилагательные: -ый, -ий, -ой, -ая, -ее, -ое
    if word_lower.endswith('ый') and len(word_lower) > 4:
        return word_lower[:-2]
    if word_lower.endswith('ий') and len(word_lower) > 4:
        if word_lower.endswith('ий') and word_lower not in ['милый', 'новый']:
            return word_lower[:-2] + 'ий'
        return word_lower[:-2]
    if word_lower.endswith('ой') and len(word_lower) > 4:
        return word_lower[:-2]
    if word_lower.endswith('ая') and len(word_lower) > 4:
        return word_lower[:-2] + 'ый'
    if word_lower.endswith('ее') and len(word_lower) > 4:
        return word_lower[:-2] + 'ий'
    if word_lower.endswith('ое') and len(word_lower) > 4:
        return word_lower[:-2] + 'ый'

    # Глаголы прошедшего времени: -л, -ла, -ло, -ли
    if word_lower.endswith('л') and len(word_lower) > 4:
        return word_lower[:-1] + 'ть'
    if word_lower.endswith('ла') and len(word_lower) > 5:
        return word_lower[:-2] + 'ть'
    if word_lower.endswith('ло') and len(word_lower) > 5:
        return word_lower[:-2] + 'ть'
    if word_lower.endswith('ли') and len(word_lower) > 5:
        return word_lower[:-2] + 'ть'

    # Глаголы настоящего времени
    if word_lower.endswith('ю') and len(word_lower) > 3:
        if word_lower.endswith('ую') or word_lower.endswith('яю'):
            return word_lower[:-1] + 'ть'
        return word_lower[:-1] + 'ть'

    if word_lower.endswith('ешь') and len(word_lower) > 5:
        return word_lower[:-3] + 'ть'
    if word_lower.endswith('ишь') and len(word_lower) > 5:
        return word_lower[:-3] + 'ить'
    if word_lower.endswith('ет') and len(word_lower) > 4:
        return word_lower[:-2] + 'ть'
    if word_lower.endswith('ит') and len(word_lower) > 4:
        return word_lower[:-2] + 'ить'
    if word_lower.endswith('ем') and len(word_lower) > 4:
        return word_lower[:-2] + 'ть'
    if word_lower.endswith('им') and len(word_lower) > 4:
        return word_lower[:-2] + 'ить'
    if word_lower.endswith('ете') and len(word_lower) > 5:
        return word_lower[:-3] + 'ть'
    if word_lower.endswith('ите') and len(word_lower) > 5:
        return word_lower[:-3] + 'ить'
    if word_lower.endswith('ут') and len(word_lower) > 4:
        return word_lower[:-2] + 'ть'
    if word_lower.endswith('ят') and len(word_lower) > 4:
        return word_lower[:-2] + 'ить'

    # Если ничего не подошло — возвращаем слово как есть
    return word_lower


def is_russian_word(word):
    """Проверяет, является ли слово русским"""
    for char in word:
        if 'а' <= char.lower() <= 'я' or char == 'ё':
            return True
    return False


# ===== ФУНКЦИИ РАБОТЫ С БАЗОЙ =====

def get_all_words():
    """Получить все слова из Supabase (с пагинацией)"""
    all_results = []
    page = 0
    limit = 1000

    while True:
        offset = page * limit
        url = f"{SUPABASE_URL}/rest/v1/words?select=*&limit={limit}&offset={offset}"
        response = requests.get(url, headers=HEADERS)

        if response.status_code != 200:
            print(f"Ошибка: {response.status_code} - {response.text}")
            break

        data = response.json()
        if not data:
            break

        all_results.extend(data)
        page += 1

        # Если записей меньше чем лимит — выходим
        if len(data) < limit:
            break

    print(f"📊 Загружено записей: {len(all_results)}")
    return all_results


def add_word_to_db(word, translation, part):
    url = f"{SUPABASE_URL}/rest/v1/words"
    data = {
        "word": word,
        "translation": translation,
        "part": part,
        "created_at": datetime.now().isoformat()
    }
    response = requests.post(url, json=data, headers=HEADERS)
    print(f"add_word response: {response.status_code} - {response.text}")
    return response.status_code in [200, 201]


def delete_word_from_db(word):
    url = f"{SUPABASE_URL}/rest/v1/words?word=eq.{word}"
    response = requests.delete(url, headers=HEADERS)
    return response.status_code == 204


def search_word_in_db(russian_word):
    url = f"{SUPABASE_URL}/rest/v1/words?translation=ilike.{russian_word}"
    response = requests.get(url, headers=HEADERS)
    return response.json()


def filter_words_by_part(part):
    if not part:
        return get_all_words()
    url = f"{SUPABASE_URL}/rest/v1/words?part=eq.{part}"
    response = requests.get(url, headers=HEADERS)
    return response.json()


# ===== МАРШРУТЫ =====

@app.route('/')
def index():
    return render_template('index.html', parts_of_speech=PARTS_OF_SPEECH)


@app.route('/api/words', methods=['GET'])
def get_words():
    return jsonify(get_all_words())


@app.route('/api/search', methods=['POST'])
def search_word():
    data = request.json
    russian_word = data.get('word', '').strip().lower()

    results = search_word_in_db(russian_word)

    if not results:
        lemma = get_lemma(russian_word)
        if lemma != russian_word:
            results = search_word_in_db(lemma)
            if results:
                for item in results:
                    item['note'] = f'найдено по лемме "{lemma}"'

    if results:
        return jsonify({
            'found': True,
            'results': results,
            'count': len(results)
        })
    else:
        return jsonify({
            'found': False,
            'word': russian_word,
            'message': f'Перевод для "{russian_word}" не найден'
        })


@app.route('/api/add', methods=['POST'])
def add_word():
    try:
        data = request.json
        word = data.get('word', '').strip().lower()
        translation = data.get('translation', '').strip()
        part = data.get('part', '').strip()

        if not word or not translation or not part:
            return jsonify({'success': False, 'error': 'Все поля обязательны'})

        existing = get_all_words()
        for item in existing:
            if item.get('word') == word:
                return jsonify({'success': False, 'error': f'Слово "{word}" уже существует'})

        if add_word_to_db(word, translation, part):
            return jsonify({
                'success': True,
                'message': f'Слово "{word}" добавлено!',
                'word': word,
                'translation': translation,
                'part': part
            })
        else:
            return jsonify({'success': False, 'error': 'Ошибка при добавлении в базу'})
    except Exception as e:
        print(f"Ошибка в /api/add: {str(e)}")
        return jsonify({'success': False, 'error': f'Ошибка сервера: {str(e)}'})


@app.route('/api/delete/<word>', methods=['DELETE'])
def delete_word(word):
    if delete_word_from_db(word):
        return jsonify({'success': True, 'message': f'Слово "{word}" удалено'})
    else:
        return jsonify({'success': False, 'error': 'Слово не найдено'})


@app.route('/api/filter', methods=['POST'])
def filter_words():
    data = request.json
    part = data.get('part', '')
    results = filter_words_by_part(part)
    return jsonify(results)


# ===== ПЕРЕВОДЧИК ПРЕДЛОЖЕНИЙ =====

@app.route('/api/translate', methods=['POST'])
def translate_sentence():
    try:
        data = request.json
        russian_text = data.get('text', '').strip()

        if not russian_text:
            return jsonify({'success': False, 'error': 'Введите предложение'})

        words = re.findall(r'[а-яА-ЯёЁa-zA-Z]+', russian_text)
        all_words = get_all_words()

        translations = {}
        missing_words = []

        for word in words:
            word_lower = word.lower()

            if not is_russian_word(word_lower):
                translations[word] = word
                continue

            found = False
            for item in all_words:
                if item.get('translation', '').lower() == word_lower:
                    translations[word] = item.get('word')
                    found = True
                    break

            if not found:
                lemma = get_lemma(word_lower)
                if lemma != word_lower:
                    for item in all_words:
                        if item.get('translation', '').lower() == lemma:
                            translations[word] = item.get('word')
                            found = True
                            break

            if not found:
                missing_words.append(word)

        if missing_words:
            return jsonify({
                'success': False,
                'message': 'Некоторые слова не найдены в словаре',
                'missing_words': missing_words,
                'translated_sentence': None,
                'translations': translations
            })
        else:
            translated_sentence = ' '.join([translations.get(word, word) for word in words])
            return jsonify({
                'success': True,
                'message': 'Перевод готов!',
                'translated_sentence': translated_sentence,
                'translations': translations,
                'missing_words': []
            })

    except Exception as e:
        print(f"Ошибка в /api/translate: {str(e)}")
        return jsonify({'success': False, 'error': f'Ошибка сервера: {str(e)}'})


# ===== НОВЫЙ МАРШРУТ ДЛЯ ПОИСКА В БИБЛИОТЕКЕ =====

@app.route('/api/search_library', methods=['POST'])
def search_library():
    """Поиск в библиотеке по русскому или зурганскому слову"""
    try:
        data = request.json
        query = data.get('query', '').strip().lower()

        if not query:
            return jsonify([])

        all_words = get_all_words()

        results = []
        for item in all_words:
            word = item.get('word', '').lower()
            translation = item.get('translation', '').lower()

            if query in word or query in translation:
                results.append(item)

        return jsonify(results)

    except Exception as e:
        print(f"Ошибка в /api/search_library: {str(e)}")
        return jsonify([])

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=10000)