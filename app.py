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


def delete_word_from_db(id):
    """Удаляет конкретную запись по id"""
    url = f"{SUPABASE_URL}/rest/v1/words?id=eq.{id}"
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

        # Проверяем, есть ли уже такая пара (слово + перевод)
        existing = get_all_words()
        for item in existing:
            if item.get('word') == word and item.get('translation') == translation:
                return jsonify(
                    {'success': False, 'error': f'Перевод "{translation}" для слова "{word}" уже существует'})

        if add_word_to_db(word, translation, part):
            return jsonify({
                'success': True,
                'message': f'Слово "{word}" → "{translation}" добавлено!',
                'word': word,
                'translation': translation,
                'part': part
            })
        else:
            return jsonify({'success': False, 'error': 'Ошибка при добавлении в базу'})
    except Exception as e:
        print(f"Ошибка в /api/add: {str(e)}")
        return jsonify({'success': False, 'error': f'Ошибка сервера: {str(e)}'})


@app.route('/api/delete/<int:id>', methods=['DELETE'])
def delete_word(id):
    """Удаляет конкретную запись по id"""
    if delete_word_from_db(id):
        return jsonify({'success': True, 'message': f'Запись удалена'})
    else:
        return jsonify({'success': False, 'error': 'Запись не найдена'})


@app.route('/api/filter', methods=['POST'])
def filter_words():
    data = request.json
    part = data.get('part', '')
    results = filter_words_by_part(part)
    return jsonify(results)


# ===== ПОИСК В БИБЛИОТЕКЕ =====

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

        # Создаём словарь для быстрого поиска
        translation_dict = {}
        for item in all_words:
            translation_dict[item.get('translation', '').lower()] = item.get('word')

        translations = {}
        missing_words = []

        for word in words:
            word_lower = word.lower()

            # Проверяем, есть ли слово в словаре
            if word_lower in translation_dict:
                translations[word] = translation_dict[word_lower]
            else:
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


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=10000)