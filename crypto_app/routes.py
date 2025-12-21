from flask import render_template, jsonify, redirect, url_for, request
from crypto_app import app, db 
from crypto_app.models import PortfolioItem
import requests

# Definiujemy stałe konfiguracje na górze pliku - dobra praktyka
COINGECKO_URL = "https://api.coingecko.com/api/v3/simple/price"

# Lista walut, które chcemy śledzić.
# Zauważ: teraz łatwo dodać 'cardano' czy 'polkadot' dopisując je tutaj!
# CRYPTO_IDS = "bitcoin,ethereum,dogecoin,tether" 

def get_crypto_data():

     # KROK 1: Pobierz listę z bazy danych
    # PortfolioItem.query.all() zwraca listę obiektów [Item(bitcoin), Item(cardano)...]
    # 1. Pobierz co śledzić
    portfolio_items = PortfolioItem.query.all()

        # Jeśli baza pusta, użyjmy awaryjnej listy, ale musimy ją przetworzyć tak samo jak tę z bazy!

    if not portfolio_items:
         # Awaryjnie: udajemy, że mamy obiekty, albo po prostu definiujemy stringa
        ids_string = "bitcoin,ethereum"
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

@app.route('/')
def index():
    cryptos = get_crypto_data()
    
    # Jeśli cryptos to None, ustawiamy komunikat błędu
    error = None
    if cryptos is None:
        error = "Nie udało się pobrać danych z CoinGecko. Spróbuj później."
    
    # Przekazujemy 'cryptos' (naszą czystą listę) zamiast 'data' (surowego JSONa)
    return render_template('index.html', cryptos=cryptos, error=error)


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

@app.route('/add', methods=['POST'])
def add_crypto():
    # 1. Pobierz dane z formularza
    crypto_id = request.form.get('crypto_id').lower() # np. 'Cardano' -> 'cardano'
    symbol = request.form.get('symbol').upper()    # np. 'ada' -> 'ADA'

     # 2. Sprawdź czy już nie istnieje (żeby nie było duplikatów)
    existing = PortfolioItem.query.filter_by(crypto_id=crypto_id).first()
    if existing:
               # Tu można by dodać flash message z błędem, ale na razie po prostu wróćmy
        return redirect(url_for('index'))
    
    # 3. stwórz nowy obiekt
    new_item = PortfolioItem(crypto_id=crypto_id, symbol=symbol)

    # 4. zapisz w bazie
    try:
        db.session.add(new_item)
        db.session.commit()
    except Exception as e:
        print(f"błąd bazy: {e}")
        db.session.rollback() #cofnij zmiany jeśli błąd

    return redirect(url_for('index'))


@app.route('/delete/<int:item_id>', methods=['POST'])
def delete_crypto(item_id):
      # 1. Szukamy obiektu w bazie po kluczu głównym
    item = PortfolioItem.query.get(item_id)

     # 2. Jeśli istnieje, usuń i zapisz
    if item:
        db.session.delete(item)
        db.session.commit()
    
     # 3. Zawsze wracamy na stronę główną
    return redirect(url_for('index'))