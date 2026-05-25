# -*- coding: utf-8 -*-
"""Extensions used by the app (db, login_manager) to avoid circular imports."""
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager

db = SQLAlchemy()
login_manager = LoginManager()
