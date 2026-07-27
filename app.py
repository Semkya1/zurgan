from flask import Flask, render_template, request, jsonify
from datetime import datetime
import requests
import json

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

# ===== ВСТРОЕННЫЙ СЛОВАРЬ СЛОВОФОРМ =====
# Здесь можно добавить все возможные формы слов
WORD_FORMS = {
    # Местоимения
    'я': 'я', 'меня': 'я', 'мне': 'я', 'мной': 'я', 'мною': 'я',
    'ты': 'ты', 'тебя': 'ты', 'тебе': 'ты', 'тобой': 'ты', 'тобою': 'ты',
    'он': 'он', 'его': 'он', 'нему': 'он', 'ним': 'он',
    'она': 'она', 'её': 'она', 'ней': 'она',
    'оно': 'оно',
    'мы': 'мы', 'нас': 'мы', 'нам': 'мы', 'нами': 'мы',
    'вы': 'вы', 'вас': 'вы', 'вам': 'вы', 'вами': 'вы',
    'они': 'они', 'их': 'они', 'ним': 'они', 'ними': 'они',

    # Глаголы (базовые формы)
    'быть': 'быть', 'есть': 'быть', 'был': 'быть', 'была': 'быть', 'было': 'быть', 'были': 'быть',
    'идти': 'идти', 'шёл': 'идти', 'шла': 'идти', 'шло': 'идти', 'шли': 'идти', 'иду': 'идти', 'идёт': 'идти',
    'идём': 'идти', 'идёте': 'идти', 'идут': 'идти',
    'делать': 'делать', 'делаю': 'делать', 'делаешь': 'делать', 'делает': 'делать', 'делаем': 'делать',
    'делаете': 'делать', 'делают': 'делать', 'делал': 'делать', 'делала': 'делать', 'делало': 'делать',
    'делали': 'делать',
    'сказать': 'сказать', 'скажу': 'сказать', 'скажешь': 'сказать', 'скажет': 'сказать', 'скажем': 'сказать',
    'скажете': 'сказать', 'скажут': 'сказать', 'сказал': 'сказать', 'сказала': 'сказать', 'сказало': 'сказать',
    'сказали': 'сказать',
    'знать': 'знать', 'знаю': 'знать', 'знаешь': 'знать', 'знает': 'знать', 'знаем': 'знать', 'знаете': 'знать',
    'знают': 'знать', 'знал': 'знать', 'знала': 'знать', 'знало': 'знать', 'знали': 'знать',
    'хотеть': 'хотеть', 'хочу': 'хотеть', 'хочешь': 'хотеть', 'хочет': 'хотеть', 'хотим': 'хотеть', 'хотите': 'хотеть',
    'хотят': 'хотеть', 'хотел': 'хотеть', 'хотела': 'хотеть', 'хотели': 'хотеть',
    'мочь': 'мочь', 'могу': 'мочь', 'можешь': 'мочь', 'может': 'мочь', 'можем': 'мочь', 'можете': 'мочь',
    'могут': 'мочь', 'мог': 'мочь', 'могла': 'мочь', 'могло': 'мочь', 'могли': 'мочь',
    'иметь': 'иметь', 'имею': 'иметь', 'имеешь': 'иметь', 'имеет': 'иметь', 'имеем': 'иметь', 'имеете': 'иметь',
    'имеют': 'иметь', 'имел': 'иметь', 'имела': 'иметь', 'имели': 'иметь',

    # Существительные (падежи)
    'дело': 'дело', 'дела': 'дело', 'делу': 'дело', 'делом': 'дело', 'дел': 'дело', 'делах': 'дело',
    'слово': 'слово', 'слова': 'слово', 'слову': 'слово', 'словом': 'слово', 'слов': 'слово', 'словах': 'слово',
    'дом': 'дом', 'дома': 'дом', 'дому': 'дом', 'домом': 'дом', 'доме': 'дом', 'домов': 'дом', 'домами': 'дом',
    'домах': 'дом',
    'человек': 'человек', 'человека': 'человек', 'человеку': 'человек', 'человеком': 'человек', 'человеке': 'человек',
    'люди': 'человек', 'людей': 'человек', 'людям': 'человек', 'людьми': 'человек', 'людях': 'человек',
    'друг': 'друг', 'друга': 'друг', 'другу': 'друг', 'другом': 'друг', 'друге': 'друг', 'друзья': 'друг',
    'друзей': 'друг', 'друзьям': 'друг', 'друзьями': 'друг', 'друзьях': 'друг',
    'время': 'время', 'времени': 'время', 'временем': 'время', 'времена': 'время', 'времён': 'время',
    'временам': 'время', 'временами': 'время', 'временах': 'время',

    # Прилагательные
    'красивый': 'красивый', 'красивого': 'красивый', 'красивому': 'красивый', 'красивым': 'красивый',
    'красивом': 'красивый',
    'красивая': 'красивый', 'красивую': 'красивый', 'красивой': 'красивый',
    'красивое': 'красивый',
    'красивые': 'красивый', 'красивых': 'красивый', 'красивым': 'красивый', 'красивыми': 'красивый',
    'красив': 'красивый', 'красива': 'красивый', 'красиво': 'красивый', 'красивы': 'красивый',
}


def get_lemma(word):
    """Возвращает нормальную форму слова (лемму)"""
    word_lower = word.lower()
    # Проверяем в словаре словоформ
    if word_lower in WORD_FORMS:
        return WORD_FORMS[word_lower]

    # Если слово в словаре не найдено — возвращаем как есть
    return word_lower


def is_russian_word(word):
    """Проверяет, является ли слово русским"""
    for char in word:
        if 'а' <= char.lower() <= 'я' or char == 'ё':
            return True
    return False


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

        words = russian_text.replace('?', '').replace('!', '').replace('.', '').replace(',', '').split()
        all_words = get_all_words()

        translations = {}
        missing_words = []

        for word in words:
            word_lower = word.lower()

            # Проверяем, русское ли слово
            if not is_russian_word(word_lower):
                translations[word] = word
                continue

            # Ищем точное совпадение
            found = False
            for item in all_words:
                if item.get('translation', '').lower() == word_lower:
                    translations[word] = item.get('word')
                    found = True
                    break

            # Если не найдено — пробуем лемматизацию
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


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=10000)