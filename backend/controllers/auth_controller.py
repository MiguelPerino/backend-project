from flask import Blueprint, current_app, request, session

from models import user_model
from views import user_view


auth_bp = Blueprint("auth", __name__)


@auth_bp.before_request
def require_session_key():
    if not current_app.secret_key:
        return user_view.render_error("Autenticação indisponível.", 503)


@auth_bp.after_request
def disable_cache(response):
    response.cache_control.no_store = True
    return response


@auth_bp.post("/login")
def login():
    request.max_content_length = 4096
    data = request.get_json()
    if not isinstance(data, dict):
        return user_view.render_error("Corpo JSON inválido.", 400)

    username = user_model.normalize_login(data.get("login"))
    password = data.get("password")
    if (
        not username
        or not isinstance(password, str)
        or not 1 <= len(password) <= user_model.MAX_PASSWORD_LENGTH
    ):
        return user_view.render_error("Informe login e senha válidos.", 400)

    user = user_model.authenticate(username, password)
    if user is None:
        return user_view.render_error("Login ou senha inválidos.", 401)

    session.clear()
    session.permanent = True
    session["user_id"] = user["id"]
    return user_view.render_account(user)

@auth_bp.post("/logout")
def logout():
    session.clear()
    return user_view.render_logout()


@auth_bp.get("/me")
def current_user():
    user_id = session.get("user_id")
    if user_id is not None:
        user = user_model.find_account(user_id)
        if user is not None:
            return user_view.render_account(user)
        session.clear()
    return user_view.render_error("Autenticação necessária.", 401)
