from flask import Flask, render_template, request, jsonify
from datetime import datetime
import requests
import json
import pymorphy3

app = Flask(__name__)

# ===== ПОДКЛЮЧЕНИЕ К SUPABASE =====
SUPABASE_URL = "https://clahpjysjxqeyfzyvfyc.supabase.co"
SUPABASE_KEY = "sb_publishable_JuoqX_nnQZg2LMjBLEh-yQ_hvOMfukz"

HEADERS = {
    "apikey": SUPABASE_KEY,
    "Authorization": f"Bearer {SUPABASE_KEY}",
    "Content-Type": "application/json"
}

# ===== ИНИЦИАЛИЗАЦИЯ МОРФОЛОГИЧЕСКОГО АНАЛИЗАТОРА =====
morph = pymorphy3.MorphAnalyzer()

PARTS_OF_SPEECH = [
    'существительное', 'прилагательное', 'числительное', 'местоимение',
    'глагол', 'причастие', 'деепричастие', 'наречие', 'категория состояния',
    'предлог', 'союз', 'частица', 'междометие'
]


# ===== ФУНКЦИИ РАБОТЫ С БАЗОЙ =====

def get_all_words():
    url = f"{SUPABASE_URL}/rest/v1/words?select=*"
    response = requests.get(url, headers=HEADERS)
    if response.status_code != 200:
        print(f"Ошибка get_all_words: {response.status_code} - {response.text}")
        return []
    return response.json()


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


# ===== НОВАЯ ФУНКЦИЯ: ЛЕММАТИЗАЦИЯ =====

def get_lemma(word):
    """Возвращает нормальную форму слова (лемму)"""
    parsed = morph.parse(word)[0]
    return parsed.normal_form


def is_russian_word(word):
    """Проверяет, является ли слово русским"""
    # Простая проверка: есть ли хотя бы одна русская буква
    for char in word:
        if 'а' <= char.lower() <= 'я' or char == 'ё':
            return True
    return False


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

    # Ищем точное совпадение в базе
    results = search_word_in_db(russian_word)

    # Если не найдено — пробуем лемматизацию
    if not results:
        lemma = get_lemma(russian_word)
        if lemma != russian_word:
            results = search_word_in_db(lemma)
            # Если нашли по лемме — добавляем пометку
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


# ===== ПЕРЕВОДЧИК ПРЕДЛОЖЕНИЙ С ЛЕММАТИЗАЦИЕЙ =====

@app.route('/api/translate', methods=['POST'])
def translate_sentence():
    """Переводит предложение с русского на Зурган с учётом словоформ"""
    try:
        data = request.json
        russian_text = data.get('text', '').strip()

        if not russian_text:
            return jsonify({'success': False, 'error': 'Введите предложение'})

        # Разбиваем на слова (убираем знаки препинания)
        words = russian_text.replace('?', '').replace('!', '').replace('.', '').replace(',', '').split()

        # Получаем все слова из базы
        all_words = get_all_words()

        # Создаём словарь переводов (оригинальное слово → перевод)
        translations = {}
        # Словарь для хранения исходного слова и его леммы
        word_lemma_map = {}
        missing_words = []

        for word in words:
            word_lower = word.lower()
            # Проверяем, русское ли слово
            if not is_russian_word(word_lower):
                # Если не русское — пропускаем (это может быть слово на Зурган)
                translations[word] = word
                continue

            # Проверяем точное совпадение
            found = False
            for item in all_words:
                if item.get('translation', '').lower() == word_lower:
                    translations[word] = item.get('word')
                    word_lemma_map[word] = word_lower
                    found = True
                    break

            # Если не найдено — пробуем лемматизацию
            if not found:
                lemma = get_lemma(word_lower)
                if lemma != word_lower:
                    for item in all_words:
                        if item.get('translation', '').lower() == lemma:
                            translations[word] = item.get('word')
                            word_lemma_map[word] = lemma
                            found = True
                            break

            # Если всё ещё не найдено — добавляем в список отсутствующих
            if not found:
                missing_words.append(word)

        # Формируем результат
        if missing_words:
            # Возвращаем список отсутствующих слов
            return jsonify({
                'success': False,
                'message': 'Некоторые слова не найдены в словаре',
                'missing_words': missing_words,
                'translated_sentence': None,
                'translations': translations,
                'lemma_map': word_lemma_map
            })
        else:
            # Строим предложение на Зурган
            translated_sentence = ' '.join([translations.get(word, word) for word in words])
            return jsonify({
                'success': True,
                'message': 'Перевод готов!',
                'translated_sentence': translated_sentence,
                'translations': translations,
                'lemma_map': word_lemma_map,
                'missing_words': []
            })

    except Exception as e:
        print(f"Ошибка в /api/translate: {str(e)}")
        return jsonify({'success': False, 'error': f'Ошибка сервера: {str(e)}'})


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=10000)