from crypto_app.models import User, PortfolioItem
from crypto_app import db 
import requests

def test_sample_user_exists(app, sample_user):
    # Pytest widzi argument 'sample_user', więc najpierw wykona funkcję z conftest.py,
    # a jej wynik (obiekt user) wstawi tutaj.
    
    with app.app_context():
        # Sprawdzamy, czy fixture faktycznie zapisał usera w bazie
        user_from_db = db.session.get(User, sample_user.id)
        assert user_from_db is not None
        assert user_from_db.email == "test@example.com"





def test_add_crypto_item(logged_in_client, app, mocker):
    # 1. Mockujemy requests.get, żeby CoinGecko nie było wołane przy redirecie na index
    # Zwracamy "pustą" odpowiedź lub cokolwiek, byle nie błąd
    mock_get = mocker.patch('crypto_app.routes.requests.get')
    mock_get.return_value.json.return_value = {} # Pusty JSON z API
    mock_get.return_value.status_code = 200

    # 2. Wysyłamy POST na /add
    resp = logged_in_client.post('/add', data={
        'crypto_id': 'bitcoin',
        'symbol': 'BTC'
    }, follow_redirects=True)

    # 3. Sprawdzamy czy wylądowaliśmy na stronie głównej (200 OK po redirecie)
    assert resp.status_code == 200
    
    # 4. Sprawdzamy czy w bazie pojawił się wpis
    with app.app_context():
        item = PortfolioItem.query.filter_by(crypto_id='bitcoin').first()
        assert item is not None
        assert item.symbol == 'BTC'

# ! NIE DZIAŁAŁO DLA KLIENTA BEZ CRYTPO
# def test_index_handles_api_failure(logged_in_client app, mocker):
    
    # # 1. Patchujemy DOKŁADNIE tam, gdzie używane (crypto_app.routes)
    # mock_get = mocker.patch('crypto_app.routes.requests.get')

    #  # 2. Ustawiamy side_effect na INSTANCJĘ wyjątku (błąd od razu)
    # mock_get.side_effect = requests.exceptions.RequestException("Bum!")

    #  # 3. Request
    # resp = logged_in_client.get('/') # Index to zazwyczaj GET, nie POST (chyba że masz inaczej?)

    #  # 4. Asercje
    # assert resp.status_code == 200
    # assert "Nie udało się pobrać danych" in resp.text

    
    
    # 1. Logowanie (musimy to zrobić ręcznie, bo fixture logged_in_client używa 'czystego' sample_user)
    #    Albo (lepiej): Użyjmy logged_in_client i dodajmy mu krypto wewnątrz testu.
    
    # Wybierzmy wariant: modyfikacja w teście dla czytelności

  
def test_index_handles_api_failure(logged_in_client, sample_user, app, mocker):
    # 1. Dodaj krypto, żeby wymusić call do API
    with app.app_context():
        # Uważaj: logged_in_client korzysta z sample_user, więc to ten sam ID
        item = PortfolioItem(crypto_id='bitcoin', symbol='BTC', user_id=sample_user.id)
        db.session.add(item)
        db.session.commit()

    # 2. Patch i side_effect
    mock_get = mocker.patch('crypto_app.routes.requests.get')
    mock_get.side_effect = requests.exceptions.RequestException("Bum!")

    resp = logged_in_client.get('/')


    assert resp.status_code == 200
    assert "Nie udało się pobrać danych" in resp.text