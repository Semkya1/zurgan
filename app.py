from flask import Flask, render_template, request, jsonify
import json
import os
from datetime import datetime

app = Flask(__name__)

# Путь к файлу с данными
DATA_FILE = 'dictionary.json'

# Части речи для выпадающего списка
PARTS_OF_SPEECH = [
    'существительное',
    'глагол',
    'прилагательное',
    'наречие',
    'местоимение',
    'предлог',
    'союз',
    'междометие'
]


# ===== ФУНКЦИИ РАБОТЫ С ДАННЫМИ =====

def load_data():
    """Загружает словарь из JSON-файла"""
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {}  # { 'слово_на_зурган': {'translation': 'перевод', 'part': 'часть речи'} }


def save_data(data):
    """Сохраняет словарь в JSON-файл"""
    with open(DATA_FILE, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


# ===== МАРШРУТЫ =====

@app.route('/')
def index():
    """Главная страница"""
    return render_template('index.html', parts_of_speech=PARTS_OF_SPEECH)


@app.route('/api/words', methods=['GET'])
def get_words():
    """Возвращает все слова"""
    data = load_data()
    words_list = [
        {'word': word, 'translation': info['translation'], 'part': info['part']}
        for word, info in data.items()
    ]
    return jsonify(words_list)


@app.route('/api/search', methods=['POST'])
def search_word():
    """Ищет слово по РУССКОМУ ПЕРЕВОДУ"""
    data = load_data()
    russian_word = request.json.get('word', '').strip().lower()

    # Ищем слово, у которого translation совпадает с русским запросом
    found_words = []
    for zurgan_word, info in data.items():
        if info['translation'].lower() == russian_word:
            found_words.append({
                'zurgan': zurgan_word,
                'translation': info['translation'],
                'part': info['part']
            })

    if found_words:
        return jsonify({
            'found': True,
            'results': found_words,
            'count': len(found_words)
        })
    else:
        return jsonify({
            'found': False,
            'word': russian_word,
            'message': f'Перевод для "{russian_word}" не найден. Хотите добавить его?'
        })


@app.route('/api/add', methods=['POST'])
def add_word():
    """Добавляет новое слово"""
    data = load_data()
    word = request.json.get('word', '').strip().lower()
    translation = request.json.get('translation', '').strip()
    part = request.json.get('part', '').strip()

    if not word or not translation or not part:
        return jsonify({'success': False, 'error': 'Все поля обязательны'})

    if word in data:
        return jsonify({'success': False, 'error': f'Слово "{word}" уже существует в словаре'})

    data[word] = {
        'translation': translation,
        'part': part,
        'added_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    }
    save_data(data)

    return jsonify({
        'success': True,
        'message': f'Слово "{word}" успешно добавлено!',
        'word': word,
        'translation': translation,
        'part': part
    })


@app.route('/api/delete/<word>', methods=['DELETE'])
def delete_word(word):
    """Удаляет слово из словаря"""
    data = load_data()
    word = word.strip().lower()

    if word not in data:
        return jsonify({'success': False, 'error': f'Слово "{word}" не найдено'})

    del data[word]
    save_data(data)

    return jsonify({
        'success': True,
        'message': f'Слово "{word}" удалено'
    })


@app.route('/api/filter', methods=['POST'])
def filter_words():
    """Фильтрует слова по части речи"""
    data = load_data()
    part_filter = request.json.get('part', '').strip()

    if not part_filter:
        words_list = [
            {'word': word, 'translation': info['translation'], 'part': info['part']}
            for word, info in data.items()
        ]
    else:
        words_list = [
            {'word': word, 'translation': info['translation'], 'part': info['part']}
            for word, info in data.items()
            if info['part'] == part_filter
        ]

    return jsonify(words_list)


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)