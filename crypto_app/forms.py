from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, SubmitField
from wtforms.validators import DataRequired, Email, Length

class RegistrationForm(FlaskForm):
    # DataRequired -> pole nie może być puste
    # Email -> sprawdza czy ma @ i poprawną domenę (lepsze niż nasz if!)
    email = StringField('Email', validators=[DataRequired(), Email()])
    
    password = PasswordField('Hasło', validators=[DataRequired(), Length(min=6)])
    
    submit = SubmitField('Zarejestruj się')


class LoginForm(FlaskForm):
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Hasło', validators=[DataRequired()])
    submit = SubmitField('Zaloguj się!')


class AddCryptoForm(FlaskForm):
    crypto_id = StringField('Nazwa crypto, np. "bitcoin"', validators=[DataRequired()])
    symbol = StringField('symbol crypto, np. "BTC"', validators=[DataRequired(), Length(max=10)])
    submit = SubmitField('Dodaj do portfela')