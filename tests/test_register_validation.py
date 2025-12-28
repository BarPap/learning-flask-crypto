from crypto_app.models import User



def test_register_rejects_invalid_email(client, app):
    resp = client.post(
        "/register",
        data={'email': 'user3', 'password': 'password'},
        follow_redirects=False,
    )
     # 1. Został na stronie (nie przekierował)
    assert resp.status_code == 200

    # 2. Nie zapisał w bazie
    with app.app_context():
        assert User.query.filter_by(email='user3').first() is None

    # 3. Wyświetlił błąd walidacji (NOWOŚĆ)
    # Flask-WTF domyślnie rzuca "Invalid email address." dla walidatora Email()
    # Uwaga: Musisz sprawdzić resp.text (HTML)
    assert "Invalid email address" in resp.text

def test_register_success_valid_email(client, app):
    resp = client.post(
        '/register',
        data={'email': 'test_user_1@example.com', 'password': 'password'},
        follow_redirects=False,
    )
    assert resp.status_code == 302

    with app.app_context():
        assert User.query.filter_by(email='test_user_1@example.com').first() is not None