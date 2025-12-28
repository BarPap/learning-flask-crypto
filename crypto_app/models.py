from crypto_app import db
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from sqlalchemy.orm import Mapped, mapped_column # <-- NOWOŚĆ
from sqlalchemy import String, Integer, ForeignKey # <-- Importujemy typy SQL explicite

class PortfolioItem(db.Model):
    __tablename__ = 'portfolio_item'

    # Mapped[int] mówi Pythonowi: "to będzie liczba całkowita"
    # primary_key=True mówi bazie: "to jest klucz główny"
    id: Mapped[int] = mapped_column(primary_key=True)
    crypto_id:Mapped[str] = mapped_column(String(50))
    symbol: Mapped[str] = mapped_column(String(10))

    # Klucz obcy. Zauważ, że nie musimy pisać 'nullable=False', 
    # bo Mapped[int] (bez Optional) oznacza, że musi być wartość.
    user_id: Mapped[int] = mapped_column(ForeignKey('user.id'))    

    def __repr__(self):
        return f'<Crypto {self.symbol}>'
    
    __table_args__ = (
        db.UniqueConstraint('user_id', 'crypto_id', name='unique_user_crypto'),
    )

class User(db.Model, UserMixin):

    __tablename__ = 'user'

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(100), unique=True)
    password_hash: Mapped[str] = mapped_column(String(255))

    def set_password(self, password):
        # 'password' to zwykły tekst od użytkownika
        # zapisujemy HASH w atrybucie obiektu
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        # porównujemy tekst podany przy logowaniu
        # z hashem zapisanym w self.password_hash
        return check_password_hash(self.password_hash, password)

    def __repr__(self):
        return f'<{self.email}>'

# wszystko to było na SQLAlchemy 1.4. Działa ale jest nowszy, lepszy sposób na pisanie sql
# from crypto_app import db
# from flask_login import UserMixin
# from werkzeug.security import generate_password_hash, check_password_hash

# class PortfolioItem(db.Model):

#     # Dobre praktyki: Jawnie podajemy nazwę tabeli (opcjonalne, ale pomocne)
#     __tablename__ = 'portfolio_item'

#     id = db.Column(db.Integer, primary_key=True)
#     crypto_id = db.Column(db.String(50), nullable=False)
#     symbol = db.Column(db.String(10), nullable=False)
#     user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)


#     def __repr__(self):
#         return f'<Crypto {self.symbol}>'
    
#     __table_args__ = (
#         db.UniqueConstraint('user_id', 'crypto_id', name='unique_user_crypto'),
#     )
    
# class User(db.Model, UserMixin):

#     __tablename__ = 'user'

#     id = db.Column(db.Integer, primary_key=True)
#     email = db.Column(db.String(100), unique=True, nullable=False)
#     password_hash = db.Column(db.String(255), nullable=False)

#     def set_password(self, password):
#         # 'password' to zwykły tekst od użytkownika
#         # zapisujemy HASH w atrybucie obiektu
#         self.password_hash = generate_password_hash(password)
    
#     def check_password(self, password):
#         # porównujemy tekst podany przy logowaniu
#         # z hashem zapisanym w self.password_hash
#         return check_password_hash(self.password_hash, password)

#     def __repr__(self):
#         return f'<{self.email}>'