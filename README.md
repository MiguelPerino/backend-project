# Loja MP Fish

Projeto simples de e-commerce de peixes, com frontend em HTML/CSS/JS, backend em Flask (Python) e banco de dados PostgreSQL, tudo orquestrado com Docker Compose.

Cada peixe pode ser vendido por vários vendedores (cada um com seu preço e estoque). Na pesquisa:

- buscar um **peixe** mostra os vendedores que vendem esse peixe;
- buscar um **vendedor** mostra os peixes que ele vende.

## Tecnologias

- **Frontend:** HTML, CSS e JavaScript puro
- **Backend:** Python 3.12, Flask, Flask-CORS e psycopg 3
- **Banco de dados:** PostgreSQL 16
- **Infraestrutura:** Docker e Docker Compose

## Arquitetura MVC

| Camada         | Onde fica                                      | O que faz                                                        |
| -------------- | ---------------------------------------------- | ---------------------------------------------------------------- |
| **Model**      | `backend/models/`                              | Conversa com o banco (consultas SQL)                             |
| **View**       | `frontend/` e `backend/views/`                 | O que o usuário vê (HTML/CSS/JS) e o formato JSON da resposta    |
| **Controller** | `backend/controllers/`                         | Recebe a requisição, pede os dados ao Model e responde pela View |

Fluxo de uma pesquisa:

```
Navegador (View) -> Controller -> Model -> Banco
                         |
                         v
                  View (JSON) -> Navegador mostra os cards
```

## Estrutura do projeto

```
.
├── backend/
│   ├── app.py                       # Cria o Flask e registra os controllers
│   ├── config.py                    # Configurações do banco
│   ├── database.py                  # Função que abre a conexão com o Postgres
│   ├── models/
│   │   ├── product_model.py         # Busca peixe + vendedor
│   │   └── user_model.py            # Lista vendedores
│   ├── controllers/
│   │   ├── product_controller.py    # Rota /products
│   │   └── user_controller.py       # Rota /users
│   ├── views/
│   │   ├── product_view.py          # Monta o JSON dos produtos
│   │   └── user_view.py             # Monta o JSON dos usuários
│   ├── requirements.txt
│   └── Dockerfile
├── database/
│   ├── init.sql                     # Tabelas e dados iniciais
│   └── migrate_legacy.sql           # Atualiza volumes com o catálogo antigo
├── frontend/
│   ├── index.html
│   ├── script.js                    # Consome a API e monta os cards
│   ├── style.css
│   └── imgs/                        # Imagens dos peixes e logo
└── docker-compose.yml
```

## Como rodar

Pré-requisito: [Docker](https://www.docker.com/) instalado.

1. Crie o arquivo local de configuração e preencha `DB_PASSWORD`. Se já houver um `.env`, edite-o. Para um volume existente, use o nome do banco, o usuário e a senha já cadastrados nesse PostgreSQL.

   ```powershell
   Copy-Item .env.example .env
   ```

2. Suba o banco e o backend:

   ```bash
   docker compose up -d --build
   ```

3. Abra o arquivo `frontend/index.html` no navegador.

A API fica disponível em `http://localhost:5000`. A porta do PostgreSQL no host é definida por `DB_PORT` e tem valor padrão `5432`.

Para parar os containers:

```bash
docker compose stop
```

## Endpoints da API

| Método | Rota                       | Descrição                                                                          |
| ------ | -------------------------- | ---------------------------------------------------------------------------------- |
| GET    | `/`                        | Verifica se a API está funcionando                                                 |
| GET    | `/products`                | Lista todas as ofertas (peixe + vendedor)                                          |
| GET    | `/products?search=<texto>` | Busca pelo nome do peixe **ou** do vendedor (ignora maiúsculas, minúsculas e acentos) |
| GET    | `/users`                   | Lista os vendedores e quantos peixes cada um vende                                 |

Exemplo de resposta de `/products?search=tilapia`:

```json
{
  "products": [
    {
      "id": 7,
      "product_id": 3,
      "name": "Tilápia",
      "description": "Filé de tilápia fresco...",
      "image": "tilapa.png",
      "price": "27.50",
      "stock": 20,
      "seller_id": 3,
      "seller": "Miguel"
    }
  ]
}
```

## Banco de dados

As tabelas são criadas automaticamente na primeira execução pelo `database/init.sql`, já com 4 vendedores e 6 peixes cadastrados.

```
users ──< user_products >── products
```

**users** (vendedores)

| Campo   | Tipo                |
| ------- | ------------------- |
| `id`    | SERIAL (PK)         |
| `name`  | VARCHAR(100)        |

**products** (catálogo de peixes)

| Campo         | Tipo         |
| ------------- | ------------ |
| `id`          | SERIAL (PK)  |
| `name`        | VARCHAR(100) |
| `description` | TEXT         |
| `image`       | VARCHAR(100) |

**user_products** (quem vende o quê, com preço e estoque de cada vendedor)

| Campo        | Tipo                    |
| ------------ | ----------------------- |
| `id`         | SERIAL (PK)             |
| `user_id`    | INTEGER (FK → users)    |
| `product_id` | INTEGER (FK → products) |
| `price`      | DECIMAL(10, 2)          |
| `stock`      | INTEGER                 |

Um peixe pode ter vários vendedores e um vendedor pode vender vários peixes (relação muitos-para-muitos). Cada par vendedor + peixe só pode aparecer uma vez.

## Atualizar um banco existente

O PostgreSQL executa `init.sql` na inicialização de um diretório de dados vazio. Se o volume veio da versão em que `products` armazenava preço e estoque, execute a migração abaixo na raiz do projeto com o serviço `db` existente em execução e o `.env` preenchido.

```powershell
& {
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    Get-Content -Raw -Encoding UTF8 database/migrate_legacy.sql |
        docker compose exec -T db sh -c 'PGCLIENTENCODING=UTF8 psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
}
```

A migração roda em uma transação. Ela mantém os IDs e dados do catálogo, preenche imagens conhecidas em campos vazios e copia preços e estoques para as ofertas do vendedor `Catálogo legado`. Uma nova execução mantém os valores de ofertas já cadastradas.

## Testar a API

```powershell
(Invoke-RestMethod http://localhost:5000/products).products
(Invoke-RestMethod 'http://localhost:5000/products?search=tilapia').products
(Invoke-RestMethod 'http://localhost:5000/products?search=miguel').products
(Invoke-RestMethod http://localhost:5000/users).users
```

Em uma instalação nova, a API lista 12 ofertas de 6 peixes e 4 vendedores. A busca por `tilapia` retorna duas ofertas. A busca por `miguel` retorna três ofertas.

## Autor

Miguel Perino | João Pedro Magri
