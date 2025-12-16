from flask import render_template
from crypto_app import app
import requests

# Definiujemy stałe konfiguracje na górze pliku - dobra praktyka
COINGECKO_URL = "https://api.coingecko.com/api/v3/simple/price"

# Lista walut, które chcemy śledzić.
# Zauważ: teraz łatwo dodać 'cardano' czy 'polkadot' dopisując je tutaj!
CRYPTO_IDS = "bitcoin,ethereum,dogecoin,tether" 

def get_crypto_data():
    """
    Funkcja pomocnicza: pobiera dane i formatuje je do czystej listy.
    Zwraca: listę słowników lub pustą listę w przypadku błędu.
    """
    params = {
        'ids': CRYPTO_IDS,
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
        
        # Iterujemy po surowych danych. 
        # crypto_id to np. 'bitcoin', values to {'pln': 123, ...}
        for crypto_id, values in raw_data.items():

            price_in_pln = values['pln']
            if price_in_pln >= 1.00:
                formatted_pln = f"{values['pln']:,.2f}"
            else:
                formatted_pln = f"{values['pln']:,.6}"

            price_in_usd = values['usd']
            if price_in_usd >= 1.00:
                formatted_usd = f"{values['usd']:,.2f}"
            else:
                formatted_usd = f"{values['usd']:,.6}"

            coin_obj = {
                'name': crypto_id.capitalize(), # np. 'Bitcoin'
                'price_pln': formatted_pln,  # Przekazujemy liczby, formatowanie zrobimy w Jinja (zobaczysz niżej dlaczego)
                'price_usd': formatted_usd,
                'change_24h': values['pln_24h_change']
            }
            clean_data.append(coin_obj)
            # {:,.2f} oznacza:
            # , -> użyj przecinka jako separatora tysięcy (1,000)
            # .2f -> pokaż dokładnie 2 miejsca po przecinku (fixed point)
            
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
