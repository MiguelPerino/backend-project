def serialize_offer(offer):
    return {
        "id": offer["id"],
        "product_id": offer["product_id"],
        "name": offer["name"],
        "description": offer["description"],
        "image": offer["image"],
        "price": str(offer["price"]),
        "stock": offer["stock"],
        "seller_id": offer["seller_id"],
        "seller": offer["seller"],
    }


def render_products(offers):
    """Monta o JSON de resposta da lista de produtos."""
    return {"products": [serialize_offer(offer) for offer in offers]}


def render_created_product(offer):
    return {"product": serialize_offer(offer)}, 201
