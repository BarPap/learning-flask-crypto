from crypto_app import db

class PortfolioItem(db.Model):

    # Dobre praktyki: Jawnie podajemy nazwę tabeli (opcjonalne, ale pomocne)
    __tablename__ = 'portfolio_item'

    id = db.Column(db.Integer, primary_key=True)
    crypto_id = db.Column(db.String(50), unique=True, nullable=False)
    symbol = db.Column(db.String(10), unique=True, nullable=False)

    def __repr__(self):
        return f'<Crypto {self.symbol}>'
    
    