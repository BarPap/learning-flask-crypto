from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

app = Flask(__name__)
app.config['SECRET_KEY'] = 'sekretny-klucz-krypto'

app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///portfolio.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'  # nazwa funkcji widoku logowania (zrobimy ją później)
""" login_manager.login_view = 'login' – jeśli niezalogowany wejdzie na stronę wymagającą logowania, 
    zostanie przekierowany do URL obsługiwanego przez widok o nazwie login
     (funkcja def login(): ... w routes.py – zrobimy ją później). 
"""

from crypto_app.models import User # import dopiero po utworzeniu db i login_manager

@login_manager.user_loader
def load_user(user_id):
    """
    Flask-Login wywołuje tę funkcję, gdy musi
    zamienić ID z sesji na obiekt User.
    """
    # to jest z wersji sqlalchemy 1.4
    # return User.query.get(int(user_id))

    return db.session.get(User, int(user_id))

# Ważne: import routes musi być PO zdefiniowaniu db i app
from crypto_app import routes
