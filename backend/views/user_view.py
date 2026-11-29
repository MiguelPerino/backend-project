def render_account(user):
    return {"user": {"id": user["id"], "name": user["name"], "login": user["login"]}}


def render_error(message, status):
    return {"error": message}, status


def render_logout():
    return {"message": "Sessão encerrada."}


def render_users(users):
    """Monta o JSON de resposta da lista de usuários."""
    return {
        "users": [
            {
                "id": user["id"],
                "name": user["name"],
                "products_count": user["products_count"],
            }
            for user in users
        ]
    }
