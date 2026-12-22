import re
import wave
from pathlib import Path

from database.db import get_db
from database.models import create_user
from services.learning_service import prepare_question, submit_answer, pending_reviews


def test_studio_assets(selected_client):
    assert '英语乐园' in selected_client.get('/learn/english/studio').text
    root = Path(__file__).parents[1] / 'static'
    words = re.findall(r'[a-z]+(?=[一-龥])', (root / 'js/studio.js').read_text(encoding='utf8'))
    assert len(words) == 80
    for word in set(words):
        with wave.open(str(root / 'audio' / (word + '.wav'))) as clip:
            assert clip.getnframes() > clip.getframerate() / 5
            assert len(set(clip.readframes(clip.getnframes()))) > 50


def test_review_is_personal_and_does_not_train(app, selected_client, user_id):
    with app.app_context():
        q, d = prepare_question(user_id, 'english')
        wrong = next(x for x in q['options'] if x != q['correct_answer'])
        result = submit_answer(user_id, d, wrong)
        assert not pending_reviews(create_user('第二位'))
        before = list(map(tuple, get_db().execute('SELECT * FROM q_values')))
    path = '/learn/review?subject=english'
    assert q['prompt'] in selected_client.get(path).text
    for answer in [wrong, q['correct_answer']]:
        assert selected_client.post(path, data={'attempt':result['record_id'], 'answer':answer}).status_code == 200
        with app.app_context():
            assert len(pending_reviews(user_id)) == int(answer == wrong)
            assert list(map(tuple, get_db().execute('SELECT * FROM q_values'))) == before
            assert get_db().execute('SELECT COUNT(*) FROM learning_records').fetchone()[0] == 1


def test_refresh_and_stale_form(selected_client):
    page = selected_client.get('/learn/english').text
    assert selected_client.get('/learn/english').text == page
    with selected_client.session_transaction() as sess:
        token = sess['learning_decision']['token']
    selected_client.get('/learn/numbers')
    assert selected_client.post('/learn/answer', data={'token': token,'answer':'1'}).status_code == 302
    with selected_client.session_transaction() as sess:
        assert sess['learning_decision']['category'] == 'numbers'
