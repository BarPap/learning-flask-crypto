from flask import Flask

app = Flask(__name__)
app.config['SECRET_KEY'] = 'sekretny-klucz-krypto'

from crypto_app import routes
