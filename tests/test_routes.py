from database.db import get_db


def test_core_pages_require_profile(client):
    response = client.get("/learn/", follow_redirects=True)
    assert response.status_code == 200
    assert "请先创建或选择学习者档案" in response.get_data(as_text=True)


def test_core_pages_load(selected_client):
    for path in ["/", "/profiles", "/learn/", "/records/", "/statistics/", "/statistics/algorithm", "/questions/"]:
        response = selected_client.get(path)
        assert response.status_code == 200, path


def test_full_browser_learning_flow(selected_client):
    response = selected_client.get("/learn/numbers")
    assert response.status_code == 200
    with selected_client.session_transaction() as session:
        decision = dict(session["learning_decision"])
    with selected_client.application.app_context():
        row = get_db().execute("SELECT correct_answer FROM questions WHERE id=?", (decision["question_id"],)).fetchone()
        answer = row["correct_answer"]
    response = selected_client.post("/learn/answer", data={"answer": answer, "token": decision["token"]})
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "答对啦" in text
    assert "Q 值变化" in text


def test_refresh_and_invalid_answer_keep_the_same_question(selected_client):
    first = selected_client.get("/learn/numbers")
    with selected_client.session_transaction() as session:
        original = dict(session["learning_decision"])
    refreshed = selected_client.get("/learn/numbers")
    with selected_client.session_transaction() as session:
        after_refresh = dict(session["learning_decision"])
    assert original["question_id"] == after_refresh["question_id"]
    response = selected_client.post(
        "/learn/answer", data={"answer": "无效选项", "token": original["token"]}, follow_redirects=True
    )
    with selected_client.session_transaction() as session:
        after_invalid = dict(session["learning_decision"])
    assert response.status_code == 200
    assert original["question_id"] == after_invalid["question_id"]


def test_english_question_has_pronunciation_button(selected_client):
    response = selected_client.get("/learn/english")
    text = response.get_data(as_text=True)
    assert response.status_code == 200
    assert "基础英语" in text
    assert "听发音" in text
    assert "data-speech=" in text
    assert "js/speech.js" in text


def test_question_crud_routes(client, app):
    data = {
        "category": "numbers", "difficulty": "2", "prompt": "测试题目？",
        "options": "甲\n乙", "correct_answer": "甲", "explanation": "测试解析。",
        "speech_text": "test word",
    }
    response = client.post("/questions/new", data=data, follow_redirects=True)
    assert "题目已新增" in response.get_data(as_text=True)
    with app.app_context():
        row = get_db().execute(
            "SELECT id, speech_text FROM questions WHERE prompt='测试题目？'"
        ).fetchone()
        assert row["speech_text"] == "test word"
        question_id = row["id"]
    data["prompt"] = "修改后的题目？"
    response = client.post(f"/questions/{question_id}/edit", data=data, follow_redirects=True)
    assert "题目已更新" in response.get_data(as_text=True)
    response = client.post(f"/questions/{question_id}/delete", follow_redirects=True)
    assert "题目已删除" in response.get_data(as_text=True)


def test_admin_cannot_delete_a_bucket_below_five(client, app):
    with app.app_context():
        ids = [
            row["id"]
            for row in get_db().execute(
                "SELECT id FROM questions WHERE category='numbers' AND difficulty=1 ORDER BY id"
            ).fetchall()
        ]
    for question_id in ids[:10]:
        response = client.post(f"/questions/{question_id}/delete", follow_redirects=True)
        assert "题目已删除" in response.get_data(as_text=True)
    response = client.post(f"/questions/{ids[10]}/delete", follow_redirects=True)
    assert "至少需要保留 5 道题" in response.get_data(as_text=True)
    with app.app_context():
        remaining = get_db().execute(
            "SELECT COUNT(*) FROM questions WHERE category='numbers' AND difficulty=1"
        ).fetchone()[0]
        assert remaining == 5

