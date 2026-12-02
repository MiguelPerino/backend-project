from math import ceil
from threading import Lock
from time import monotonic

from flask import Flask, g, make_response, redirect, request, send_from_directory, session, url_for
from flask_cors import cross_origin
from psycopg import OperationalError
from werkzeug.exceptions import HTTPException

import config
from controllers.auth_controller import auth_bp
from controllers.product_controller import product_bp
from controllers.user_controller import user_bp
from models.user_model import find_account
from views.user_view import render_error

app = Flask(__name__, static_folder="../frontend", static_url_path="/loja")
app.config.update(
    SECRET_KEY=config.SECRET_KEY,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
    SESSION_COOKIE_SECURE=config.SESSION_COOKIE_SECURE,
    PERMANENT_SESSION_LIFETIME=3600,
    SESSION_REFRESH_EACH_REQUEST=False,
)

RATE_LIMITS = {
    "auth.login": 5,
    "users.register": 5,
    "products.create_product": 10,
    "products.list_products": 60,
}
RATE_WINDOW = 60
rate_windows = {}
rate_lock = Lock()
next_rate_cleanup = 0
PRIVATE_API_ENDPOINTS = {"products.list_products", "products.create_product", "users.list_users"}
PUBLIC_FILES = {"login.html", "cadastro.html", "auth.js", "style.css", "imgs/logo.png", "imgs/rio.avif"}


@app.before_request
def check_post_origin():
    origin = request.headers.get("Origin")
    if request.method == "POST" and origin and origin != request.host_url.rstrip("/"):
        return render_error("Origem da requisição não permitida.", 403)


@app.before_request
def limit_requests():
    global next_rate_cleanup
    limit = RATE_LIMITS.get(request.endpoint)
    if limit is None or request.method == "OPTIONS":
        return

    key = (request.remote_addr, request.endpoint)
    with rate_lock:
        now = monotonic()
        if now >= next_rate_cleanup:
            expired = [key for key, (expires, _) in rate_windows.items() if expires <= now]
            for expired_key in expired:
                del rate_windows[expired_key]
            next_rate_cleanup = now + RATE_WINDOW

        expires, count = rate_windows.get(key, (now + RATE_WINDOW, 0))
        if expires <= now:
            expires, count = now + RATE_WINDOW, 0
        if count < limit:
            rate_windows[key] = (expires, count + 1)
            return
        retry_after = ceil(expires - now)

    response = make_response(render_error("Limite de requisições excedido. Tente novamente em instantes.", 429))
    response.headers["Retry-After"] = str(retry_after)
    response.cache_control.no_store = True
    return response


@app.before_request
def require_store_session():
    is_store_page = request.endpoint in {"home", "store"} or (
        request.endpoint == "static" and request.view_args["filename"] not in PUBLIC_FILES
    )
    if not is_store_page and request.endpoint not in PRIVATE_API_ENDPOINTS:
        return

    g.private_store = True
    user_id = session.get("user_id")
    if user_id is not None and find_account(user_id) is not None:
        return

    session.clear()
    if is_store_page:
        return redirect(url_for("static", filename="login.html"))
    return render_error("Autenticação necessária.", 401)


@app.after_request
def add_security_headers(response):
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; object-src 'none'; base-uri 'none'; "
        "frame-ancestors 'none'; form-action 'self'"
    )
    response.headers["X-Content-Type-Options"] = "nosniff"
    if g.get("private_store"):
        response.cache_control.no_store = True
    return response


@app.errorhandler(HTTPException)
def render_http_error(error):
    messages = {
        400: "Requisição inválida ou JSON malformado.",
        404: "Rota não encontrada.",
        405: "Método não permitido.",
        413: "Corpo da requisição muito grande.",
        415: "Envie o corpo como JSON.",
        500: "Erro interno do servidor.",
    }
    response = error.get_response()
    response.set_data(app.json.dumps({"error": messages.get(error.code, error.description)}))
    response.mimetype = "application/json"
    return response


@app.errorhandler(OperationalError)
def database_unavailable(error):
    app.logger.error("Banco de dados indisponível (%s).", type(error).__name__)
    return render_error("Banco de dados indisponível.", 503)

# Registra as rotas de cada controller
app.register_blueprint(product_bp)
app.register_blueprint(user_bp)
app.register_blueprint(auth_bp)


@app.get("/")
def home():
    return redirect(url_for("store"))


@app.get("/health")
@cross_origin(methods=["GET"])
def health():
    return {"message": "funcionando"}


@app.get("/loja/")
def store():
    return send_from_directory(app.static_folder, "index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
