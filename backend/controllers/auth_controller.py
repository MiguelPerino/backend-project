import click
from flask import Blueprint, current_app, request, session
from psycopg import Error
from psycopg.errors import UniqueViolation
from werkzeug.exceptions import RequestEntityTooLarge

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


@auth_bp.errorhandler(Error)
def handle_database_error(error):
    current_app.logger.error("Falha no banco durante autenticação (%s).", type(error).__name__)
    return user_view.render_error("Autenticação indisponível.", 503)


@auth_bp.errorhandler(RequestEntityTooLarge)
def handle_large_request(error):
    return user_view.render_error("Corpo da requisição muito grande.", error.code)


@auth_bp.post("/login")
def login():
    if not request.is_json:
        return user_view.render_error("Envie as credenciais como JSON.", 415)
    request.max_content_length = 4096
    data = request.get_json(silent=True)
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
    try:
        password.encode("utf-8")
    except UnicodeEncodeError:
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


@click.command("set-credentials")
@click.argument("user_id", type=click.IntRange(min=1, max=2147483647))
@click.argument("login")
def set_credentials(user_id, login):
    """Configura as credenciais de um vendedor existente."""
    username = user_model.normalize_login(login)
    if not username:
        raise click.ClickException("Use de 3 a 50 caracteres (letras, números, ponto, hífen ou _).")

    password = click.prompt("Senha", hide_input=True, confirmation_prompt=True)
    if not user_model.MIN_PASSWORD_LENGTH <= len(password) <= user_model.MAX_PASSWORD_LENGTH:
        raise click.ClickException("Use uma senha de 12 a 128 caracteres.")

    try:
        updated = user_model.update_credentials(user_id, username, password)
    except UniqueViolation:
        raise click.ClickException("Esse login já está em uso.") from None
    except Error:
        raise click.ClickException("Falha ao configurar as credenciais no banco.") from None
    if not updated:
        raise click.ClickException("Vendedor não encontrado.")
    click.echo("Credenciais configuradas.")
