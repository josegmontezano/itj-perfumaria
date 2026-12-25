"""ITJ Perfumaria. A Vercel entrega arquivos de public/ pela CDN."""

from flask import Flask

from itj.admin import admin
from itj.core import IS_VERCEL, configure
from itj.shop import shop

app = Flask(__name__, static_folder=None if IS_VERCEL else "public", static_url_path="")
configure(app)
app.register_blueprint(shop)
app.register_blueprint(admin)
