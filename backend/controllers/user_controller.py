from flask import Blueprint, request
from flask_cors import cross_origin

from models import user_model
from views import user_view

user_bp = Blueprint("users", __name__)


@user_bp.route("/users")
@cross_origin(methods=["GET"])
def list_users():
    """GET /users

    Pede os vendedores ao model e devolve o JSON pela view.
    """
    users = user_model.list_sellers()

    return user_view.render_users(users)


@user_bp.post("/register")
def register():
    request.max_content_length = 4096
    data = request.get_json(silent=True)
    if not isinstance(data, dict) or data.keys() != {"name", "login", "password"}:
        return user_view.render_error("Envie um JSON com nome (name), login e senha (password).", 400)

    name = data["name"]
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 100 or "\x00" in name:
        return user_view.render_error("Informe um nome de até 100 caracteres.", 400)
    name = name.strip()

    login = user_model.normalize_login(data["login"])
    if login is None:
        return user_view.render_error("Informe um login válido de 3 a 50 caracteres.", 400)

    password = data["password"]
    if not isinstance(password, str) or not (
        user_model.MIN_PASSWORD_LENGTH <= len(password) <= user_model.MAX_PASSWORD_LENGTH
    ):
        return user_view.render_error("Informe uma senha de 12 a 128 caracteres.", 400)

    try:
        name.encode("utf-8")
        password.encode("utf-8")
    except UnicodeEncodeError:
        return user_view.render_error("Nome ou senha contém caracteres inválidos.", 400)

    user = user_model.create_user(name, login, password)
    if user is None:
        return user_view.render_error("Esse login já está cadastrado.", 409)
    return user_view.render_account(user), 201
