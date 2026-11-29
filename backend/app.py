from flask import Flask, request, send_from_directory
from flask_cors import cross_origin
from psycopg import OperationalError
from werkzeug.exceptions import HTTPException

import config
from controllers.auth_controller import auth_bp, set_credentials
from controllers.product_controller import product_bp
from controllers.user_controller import user_bp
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

@app.before_request
def check_post_origin():
    # Clientes de terminal não enviam Origin. Navegadores só podem fazer POST da mesma origem.
    origin = request.headers.get("Origin")
    if request.method == "POST" and request.endpoint and origin is not None:
        if origin != request.host_url.rstrip("/"):
            return render_error("Origem da requisição não permitida.", 403)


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
app.cli.add_command(set_credentials)


@app.route("/")
@cross_origin(methods=["GET"])
def home():
    return {"message": "funcionando"}


@app.get("/loja/")
def store():
    return send_from_directory(app.static_folder, "index.html")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
