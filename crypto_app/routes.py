from flask import render_template, jsonify, redirect, url_for, request, flash
from crypto_app import app, db 
from crypto_app.models import PortfolioItem, User
import requests
from flask_login import login_user, current_user, login_required, logout_user
from crypto_app.forms import RegistrationForm, LoginForm, AddCryptoForm
from sqlalchemy import select

# Definiujemy stałe konfiguracje na górze pliku - dobra praktyka
COINGECKO_URL = "https://api.coingecko.com/api/v3/simple/price"

# Lista walut, które chcemy śledzić.
# Zauważ: teraz łatwo dodać 'cardano' czy 'polkadot' dopisując je tutaj!
# CRYPTO_IDS = "bitcoin,ethereum,dogecoin,tether" 

def get_crypto_data():

     # KROK 1: Pobierz listę z bazy danych
    # PortfolioItem.query.all() zwraca listę obiektów [Item(bitcoin), Item(cardano)...]
    # 1. Pobierz co śledzić
    # to jest na sqlaclchemy 1.4
    # portfolio_items = PortfolioItem.query.filter_by(user_id=current_user.id).all()
    # a to na sqlalchemy 2.0
    stmt = select(PortfolioItem).where(PortfolioItem.user_id == current_user.id)
    portfolio_items = db.session.execute(stmt).scalars().all()
    

        # Jeśli baza pusta, użyjmy awaryjnej listy, ale musimy ją przetworzyć tak samo jak tę z bazy!

    if not portfolio_items:
         # Awaryjnie: udajemy, że mamy obiekty, albo po prostu definiujemy stringa
        # ids_string = "bitcoin,ethereum"
        return []
    else:
        #normalnie: bierzemy z bazy
            
    # KROK 2: Zbuduj string dla API CoinGecko "bitcoin,cardano,polkadot"
    # Wyciągamy same ID z obiektów i łączymy przecinkiem
        ids_list = [item.crypto_id for item in portfolio_items]
        ids_string = ",".join(ids_list)


    """
    2. zapytaj coingecko
    Funkcja pomocnicza: pobiera dane i formatuje je do czystej listy.
    Zwraca: listę słowników lub pustą listę w przypadku błędu.
    """
    params = {
        'ids': ids_string,
        'vs_currencies': 'pln,usd',
        'include_24hr_change': 'true'
    }

    try:
        # TIMEOUT=5: Jeśli API nie odpowie w 5 sekund, rzuć błąd. Nie blokuj appki na zawsze.
        response = requests.get(COINGECKO_URL, params=params, timeout=5)
        response.raise_for_status() # Sprawdza kody błędów HTTP (np. 404, 500)
        raw_data = response.json()
        
        # TRANSFORMATION LAYER (Warstwa transformacji)
        # Zamieniamy trudny słownik API na łatwą listę dla HTML
        clean_data = []
        
        # Iterujemy po surowych danych z cpoingecko. 
        # crypto_id to np. 'bitcoin', values to {'pln': 123, ...}
        # for crypto_id, values in raw_data.items():

        #     price_in_pln = values['pln']
        #     if price_in_pln >= 1.00:
        #         formatted_pln = f"{values['pln']:,.2f}"
        #     else:
        #         formatted_pln = f"{values['pln']:,.6f}"

        #     price_in_usd = values['usd']
        #     if price_in_usd >= 1.00:
        #         formatted_usd = f"{values['usd']:,.2f}"
        #     else:
        #         formatted_usd = f"{values['usd']:,.6f}"

        #     coin_obj = {
        #         'name': crypto_id.capitalize(), # np. 'Bitcoin'
        #         'price_pln': formatted_pln,  # Przekazujemy liczby, formatowanie zrobimy w Jinja (zobaczysz niżej dlaczego)
        #         'price_usd': formatted_usd,
        #         'change_24h': values['pln_24h_change']
        #     }
        #     clean_data.append(coin_obj)
        #     # {:,.2f} oznacza:
        #     # , -> użyj przecinka jako separatora tysięcy (1,000)
        #     # .2f -> pokaż dokładnie 2 miejsca po przecinku (fixed point)

        for item in portfolio_items:
            cid  = item.crypto_id #np. 'bitcoin'
            if cid not in raw_data:
                continue #pomiń jeśli API nie zwróciło tej monety

            values = raw_data[cid] #dane z coingecko dla tej monety


            price_in_pln = values['pln']
            if price_in_pln >= 1.00:
                formatted_pln = f"{price_in_pln:,.2f}"
            else:
                formatted_pln = f"{price_in_pln:,.6f}"

            price_in_usd = values['usd']
            if price_in_usd >= 1.00:
                formatted_usd = f"{price_in_usd:,.2f}"
            else:
                formatted_usd = f"{price_in_usd:,.6f}"

            coin_obj = {
                'id': item.id,
                'name': cid.capitalize(), 
                'price_pln': formatted_pln,  # Przekazujemy liczby, formatowanie zrobimy w Jinja (zobaczysz niżej dlaczego)
                'price_usd': formatted_usd,
                'change_24h': values['pln_24h_change'],
                'symbol': item.symbol
            }
            clean_data.append(coin_obj)

            
        return clean_data

    except requests.exceptions.RequestException as e:
        print(f"Błąd API: {e}") # Logowanie błędu w konsoli dla programisty
        return None # Zwracamy None, aby widok wiedział, że coś poszło nie tak



@app.route('/', methods=['GET', 'POST'])
@app.route('/index',  methods=['GET', 'POST'])
@login_required
def index():
    form = AddCryptoForm()
    cryptos = get_crypto_data()
    
    # Jeśli cryptos to None, ustawiamy komunikat błędu
    error = None
    if cryptos is None:
        error = "Nie udało się pobrać danych z CoinGecko. Spróbuj później."
    
    # Przekazujemy 'cryptos' (naszą czystą listę) zamiast 'data' (surowego JSONa)
    return render_template('index.html', cryptos=cryptos, error=error, form=form)


@app.route('/api/prices')
def get_prices():
    """
    Ten adres URL nie zwraca wyglądu (HTML), tylko surowe dane.
    Przeglądarka (JS) odpyta go w tle.
    """
    cryptos = get_crypto_data()
    if cryptos is None:
        # Kod 500 oznacza błąd serwera
        return jsonify({'error': 'Błąd API'}, 500)
    
    # Zamieniamy naszą listę słowników na format JSON
    return jsonify(cryptos)


# stare add_crypto. niżej jest wersja  z flask-wtf
# @app.route('/add', methods=['POST'])
# @login_required
# def add_crypto():
#     # 1. Pobierz dane z formularza
#     crypto_id = request.form.get('crypto_id').lower() # np. 'Cardano' -> 'cardano'
#     symbol = request.form.get('symbol').upper()    # np. 'ada' -> 'ADA'

#      # 2. Sprawdź czy już nie istnieje (żeby nie było duplikatów)
#     existing = PortfolioItem.query.filter_by(crypto_id=crypto_id,user_id=current_user.id).first()
#     if existing:
#                # Tu można by dodać flash message z błędem, ale na razie po prostu wróćmy
#         return redirect(url_for('index'))
    
#     # 3. stwórz nowy obiekt
#     new_item = PortfolioItem(crypto_id=crypto_id, symbol=symbol, user_id=current_user.id)

#     # 4. zapisz w bazie
#     try:
#         db.session.add(new_item)
#         db.session.commit()
#         flash("Dodoano Crypto!", "success") 
#     except Exception as e:
#         print(f"błąd bazy: {e}")
#         db.session.rollback() #cofnij zmiany jeśli błąd

#     return redirect(url_for('index'))

@app.route('/add', methods=['POST'])
@login_required
def add_crypto():
    form = AddCryptoForm()
    if form.validate_on_submit():
        print("DEBUG: WALIDACJA OK!")
        crypto_id = form.crypto_id.data.lower()
        symbol = form.symbol.data.upper()

        existing = PortfolioItem.query.filter_by(crypto_id=crypto_id, user_id=current_user.id).first()

        if existing:
            flash('błąd formularza', 'danger')
            return redirect(url_for('index'))
        
        new_item = PortfolioItem(crypto_id=crypto_id, symbol=symbol, user_id=current_user.id)

        try:
            db.session.add(new_item)
            db.session.commit()
            flash('Dodano crypto!', 'success')
        except Exception as e:
            print(f"błąd bazy: {e}")
            db.session.rollback()

        return redirect(url_for('index'))
    else:
        print("DEBUG: Walidacja NIE PRZESZŁA!")
        print(form.errors) # Zobaczysz w konsoli, dlaczego!
        return redirect(url_for('index'))    

@app.route('/delete/<int:item_id>', methods=['POST'])
@login_required
def delete_crypto(item_id):
    # # sqlalchemy 1.6
    #   # 1. Szukamy obiektu w bazie po kluczu głównym
    # item = PortfolioItem.query.filter_by(
    #     id=item_id,
    #     user_id=current_user.id 
    # ).first()
    #sqlalchemy 2.0
    # 1. Budujemy zapytanie (SELECT * FROM portfolio_item WHERE id=... AND user_id=...)
    stmt = select(PortfolioItem).where(PortfolioItem.id == item_id, PortfolioItem.user_id == current_user.id)
    # 2. Wykonujemy i bierzemy wynik (lub None)
    item = db.session.execute(stmt).scalar_one_or_none()

     # 2. Jeśli istnieje, usuń i zapisz (1.4 i 2.0 jest takie samo)
    if item:
        db.session.delete(item)
        db.session.commit()
    
     # 3. Zawsze wracamy na stronę główną
    return redirect(url_for('index'))


# refactoring! to była funkcja register 'własna' a niżej będzie taka korzystająca z flask-wtf
# @app.route('/register', methods=['GET', 'POST'])
# def register():
#     if request.method == 'POST':
#         email = request.form.get('email')
#         password = request.form.get('password')

#         if '@' not in email:
#             flash("niepoprawny email", "warning")
#             return redirect(url_for('register'))

        
#         existing = User.query.filter_by(email=email).first()
#         if existing:
#             flash("Taki email już istnieje! Zaloguj się.", "warning") 
#             return redirect(url_for('register'))
#         else:
#             new_user = User(email=email)
#             new_user.set_password(password)
#             try:
#                 db.session.add(new_user)
#                 db.session.commit()
#             except Exception as e:
#                     print(f"błąd bazy: {e}")
#                     db.session.rollback()
#             return redirect(url_for('index'))


#     else:
#         return render_template('register.html')
    
@app.route('/register', methods=['GET', 'POST'])
def register():
    # 1. Tworzymy instancję formularza
    form = RegistrationForm()

    # 2. validate_on_submit() robi całą magię:
    #    - sprawdza czy to POST
    #    - sprawdza czy wszystkie validators (Email, Length) są spełnione
    if form.validate_on_submit():
        # Pobieramy dane z obiektu form, a nie request.form
        email = form.email.data
        password = form.password.data
        
        # --- Tu zaczyna się stara logika biznesowa ---
        #sqlalchemy 1.6
        # existing = User.query.filter_by(email=email).first()

        #sqlalchemy 2.0
        stmt = select(User).where(User.email == email)

        existing = db.session.execute(stmt).scalar_one_or_none()
        if existing:
            flash("Taki email już istnieje! Zaloguj się.", "warning")
            return redirect(url_for('register'))
        
        new_user = User(email=email)
        new_user.set_password(password)
        try:
            db.session.add(new_user)
            db.session.commit()
            flash("Konto utworzone! Zaloguj się.", "success") # Dodajmy feedback
            return redirect(url_for('login')) # Lepiej na login niż index
        except Exception as e:
            print(f"błąd bazy: {e}")
            db.session.rollback()
        # ---------------------------------------------

    # Jeśli błędne dane (np. zły email) -> formularz wyświetli błędy sam w HTML
    # Musimy przekazać obiekt form do szablonu!
    return render_template('register.html', form=form)

#   refactoring! to była funkcja register 'własna' a niżej będzie taka korzystająca z flask-wt   
# @app.route('/login', methods=['GET', 'POST'])
# def login():
#     if request.method == 'POST':
#         email = request.form.get('email')
#         password = request.form.get('password')

#         existing = User.query.filter_by(email=email).first()
#         if not existing or not existing.check_password(password):
#             flash("Błędny email lub hasło. Spróbuj ponownie.", "danger")
#             return redirect(url_for('login'))
        
#         else:
#             login_user(existing)
#             return redirect(url_for('index'))
    
#     else:
#         return render_template('login.html')

@app.route('/login', methods=['get', 'post'])
def login():
    form = LoginForm()

    if form.validate_on_submit():
        email = form.email.data
        password = form.password.data

        # existing = User.query.filter_by(email=email).first()
        stmt = select(User).where(User.email == email)
        existing = db.session.execute(stmt).scalar_one_or_none()

        if existing and existing.check_password(password):
            login_user(existing)
            return redirect(url_for('index'))         
        else:
            # Ważne: To jest błąd "biznesowy" (złe hasło), a nie walidacji pola.
            flash("błędny email lub hasło. Spróbuj ponownie.", "danger")
    
    # Jeśli walidacja nie przeszła ALBO złe hasło -> wyświetl formularz ponownie
    # (błędy walidacji pola będą w form.errors, błąd hasła w flash)
    return render_template('login.html', form=form)
    

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))