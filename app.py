from flask import (
    Flask,
    current_app,
    has_app_context,
    has_request_context,
    request,
    session,
)
from flask_babel import Babel, get_locale

from config import Config
from models import init_app as init_db
from routes import main_bp

babel = Babel()


def select_locale():
    if has_app_context():
        default_locale = current_app.config.get("BABEL_DEFAULT_LOCALE", "en")
        supported_locales = current_app.config.get("BABEL_SUPPORTED_LOCALES", ["en"])
    else:
        default_locale = Config.BABEL_DEFAULT_LOCALE
        supported_locales = Config.BABEL_SUPPORTED_LOCALES

    if not has_request_context():
        return default_locale

    session_locale = session.get("lang")
    if session_locale in supported_locales:
        return session_locale

    browser_locale = request.accept_languages.best_match(supported_locales)
    if browser_locale:
        return browser_locale

    return default_locale


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)

    if test_config:
        app.config.update(test_config)

    babel.init_app(app, locale_selector=select_locale)

    @app.context_processor
    def inject_locale_data():
        locale = str(get_locale())
        return {
            "current_lang": (
                locale
                if locale in app.config["BABEL_SUPPORTED_LOCALES"]
                else app.config["BABEL_DEFAULT_LOCALE"]
            ),
            "supported_languages": {"en": "English", "te": "Telugu"},
        }

    init_db(app)
    app.register_blueprint(main_bp)
    return app


app = create_app()


if __name__ == "__main__":
    # Supports local run and `gunicorn app:app` on platforms like Render.
    app.run()
