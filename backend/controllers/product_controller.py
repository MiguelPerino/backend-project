from decimal import Decimal, InvalidOperation
import re

from flask import Blueprint, current_app, request, session
from psycopg import Error
from werkzeug.exceptions import RequestEntityTooLarge

from models import product_model
from views import product_view
from views.user_view import render_error

product_bp = Blueprint("products", __name__)
IMAGE_FILENAME = re.compile(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*\.[a-zA-Z0-9]+")
CENT = Decimal("0.01")


@product_bp.route("/products")
def list_products():
    """GET /products?search=<texto>

    Recebe a pesquisa, pede os dados ao model e devolve o JSON pela view.
    """
    search = request.args.get("search", "").strip()

    offers = product_model.search_offers(search)

    return product_view.render_products(offers)


def required_text(data, field, max_length):
    value = data.get(field)
    if isinstance(value, str):
        value = value.strip()
        if value and len(value) <= max_length and "\x00" not in value:
            try:
                value.encode("utf-8")
            except UnicodeEncodeError:
                return None
            return value
    return None


def parse_price(value):
    if type(value) not in (int, float, str):
        return None
    try:
        price = Decimal(str(value))
        if price.is_finite() and 0 < price <= Decimal("99999999.99"):
            rounded = price.quantize(CENT)
            if rounded == price:
                return rounded
    except InvalidOperation:
        return None
    return None


@product_bp.post("/products")
def create_product():
    seller_id = session.get("user_id")
    if seller_id is None:
        return render_error("Autenticação necessária.", 401)

    if not request.is_json:
        return render_error("Envie o produto como JSON.", 415)
    request.max_content_length = 65536
    try:
        data = request.get_json(silent=True)
    except RequestEntityTooLarge:
        return render_error("Corpo da requisição muito grande.", 413)
    if not isinstance(data, dict):
        return render_error("Corpo JSON inválido.", 400)
    if data.keys() - {"name", "description", "image", "price", "stock"}:
        return render_error("O JSON contém campos não permitidos.", 400)

    name = required_text(data, "name", 100)
    if name is None:
        return render_error("Informe um nome de até 100 caracteres.", 400)
    description = required_text(data, "description", 2000)
    if description is None:
        return render_error("Informe uma descrição de até 2000 caracteres.", 400)
    image = required_text(data, "image", 100)
    if image is None or not IMAGE_FILENAME.fullmatch(image):
        return render_error("Informe o nome do arquivo de imagem, com extensão.", 400)
    price = parse_price(data.get("price"))
    if price is None:
        return render_error("Informe um preço positivo de até 99999999.99, com até duas casas decimais.", 400)
    stock = data.get("stock")
    if type(stock) is not int or not 0 <= stock <= 2147483647:
        return render_error("Informe um estoque inteiro entre 0 e 2147483647.", 400)

    try:
        offer = product_model.create_offer(seller_id, name, description, image, price, stock)
    except Error as error:
        current_app.logger.error("Falha no banco durante cadastro de produto (%s).", type(error).__name__)
        return render_error("Cadastro indisponível.", 503)
    if offer is None:
        session.clear()
        return render_error("Autenticação necessária.", 401)
    return product_view.render_created_product(offer)
