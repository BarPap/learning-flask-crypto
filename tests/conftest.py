import pytest
from crypto_app import app as flask_app, db
from crypto_app.models import User, PortfolioItem

@pytest.fixture()
def app():
    flask_app.config.update(
        TESTING=True,
        SQLALCHEMY_DATABASE_URI="sqlite:///:memory:",
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SECRET_KEY="test-secret",
        WTF_CSRF_ENABLED=False  # <--- TA LINIA WYŁĄCZA CSRF W TESTACH
    )

    with flask_app.app_context():
        db.create_all()
        yield flask_app
        db.session.remove()
        db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


@pytest.fixture()
def sample_user(app):
    """
    Tworzy użytkownika w bazie i go zwraca.
    Dzięki temu w teście nie musimy pisać 'new_user = ...; db.add...'.
    """
    with app.app_context():
        user = User(email="test@example.com")
        user.set_password("password")
        db.session.add(user)
        db.session.commit()
        
          # FIX: Pobieramy ID do zmiennej lokalnej, żeby wymusić załadowanie
        # i zwracamy "odłączony" obiekt, który ma już dane w pamięci Pythona.
        # Ale najbezpieczniej dla testów będzie, jak po prostu zwrócimy samego usera,
        # A w teście będziemy uważać.
        
        # Kluczowe: db.session.refresh(user) sprawia, że obiekt jest w pełni załadowany
        db.session.refresh(user) 
        
        # Trik: Odłączamy go od sesji ręcznie, żeby SQLAlchemy nie próbowało go
        # "lazy loadować" później, tylko traktowało jak zwykłą klasę Pythona z danymi.
        db.session.expunge(user) 
        
        return user
    

@pytest.fixture()
def logged_in_client(client, sample_user):
    """
    Loguje użytkownika sample_user i zwraca klienta,
    który ma już 'ciasteczko' sesyjne.
    """
    # 1. Logujemy się "jak człowiek" przez formularz
    client.post('/login', data={
        'email': 'test@example.com', # To dane z sample_user
        'password': 'password'
    }, follow_redirects=True)
    
    # 2. Zwracamy tego samego klienta, ale on już "pamięta" sesję
    return client

@pytest.fixture()
def user_with_crypto(sample_user):
    """
    Dodaje jedną walutę do portfela użytkownika,
    żeby get_crypto_data() miało co robić (i zawołało API).
    """
    from crypto_app import db #import wewnątrz żeby uniknąć cykli
    item = PortfolioItem(crypto_id='bitcoin', symbol='BTC', user_id=sample_user.id)
    db.session.add(item)
    db.session.commit()
    return sample_user