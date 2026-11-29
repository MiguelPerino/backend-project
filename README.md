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

1. Crie ou edite o arquivo local `.env` e preencha `DB_PASSWORD`. Para um volume existente, use o nome do banco, o usuário e a senha já cadastrados nesse PostgreSQL. Os padrões para `DB_NAME`, `DB_USER` e `DB_PORT` são `ecommerce`, `postgres` e `5432`.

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
| POST   | `/products`                | Cadastra um produto e uma oferta para o vendedor da sessão                          |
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

## Autenticação

Gere uma chave com o comando abaixo e salve o valor como `SECRET_KEY` no `.env`. Mantenha a mesma chave entre reinicializações. Em um ambiente HTTPS, defina `SESSION_COOKIE_SECURE=true`. Para testar em `http://localhost:5000`, deixe essa opção desativada.

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Para um banco existente, aplique a migração manualmente com o serviço `db` em execução. Se o volume ainda usa o schema com preço e estoque em `products`, aplique primeiro a migração da seção anterior. Em uma instalação nova, `init.sql` já cria as colunas de autenticação.

```powershell
& {
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    Get-Content -Raw -Encoding UTF8 database/migrate_auth.sql |
        docker compose exec -T db sh -c 'PGCLIENTENCODING=UTF8 psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
}
```

Quando quiser atualizar o backend, rode o primeiro comando abaixo com o banco já em execução. Ele pode substituir o container do backend. Consulte os vendedores, escolha o ID desejado e configure o login. O comando pede a senha e a confirmação de forma interativa. A senha deve ter de 12 a 128 caracteres.

```powershell
docker compose up -d --build --no-deps backend
(Invoke-RestMethod 'http://localhost:5000/users').users
docker compose exec backend flask --app app set-credentials 1 joao.pedro
```

Use o mesmo login e a mesma senha no teste. `-SessionVariable` captura o cookie enviado no login e `-WebSession` o reaproveita nas chamadas seguintes.

```powershell
$api = 'http://localhost:5000'
$senha = Read-Host 'Senha do vendedor' -AsSecureString
$credenciais = @{
    login = 'joao.pedro'
    password = [System.Net.NetworkCredential]::new('', $senha).Password
} | ConvertTo-Json -Compress
Invoke-RestMethod "$api/login" -Method Post -ContentType 'application/json; charset=utf-8' `
    -Body ([System.Text.Encoding]::UTF8.GetBytes($credenciais)) -SessionVariable sessao
Remove-Variable senha, credenciais
Invoke-RestMethod "$api/me" -WebSession $sessao
Invoke-RestMethod "$api/logout" -Method Post -WebSession $sessao
Invoke-RestMethod "$api/me" -WebSession $sessao
```

O login e a primeira consulta a `/me` retornam `200` com o ID, o nome e o login do vendedor. O logout retorna `200` e a consulta seguinte a `/me` retorna `401`. O cookie de sessão é assinado pelo Flask e expira após uma hora.

O CORS permite consultas públicas de outras origens, incluindo a página aberta como arquivo local. As rotas de sessão e cadastro ficam na origem da API. Em requisições POST, o servidor rejeita um cabeçalho `Origin` que indique outra origem. Os exemplos de terminal funcionam sem esse cabeçalho.

| Status | Condição |
| ------ | -------- |
| `400` | JSON inválido ou campos fora do formato esperado |
| `401` | Credenciais inválidas ou consulta sem sessão autenticada |
| `403` | Requisição POST originada de outro site ou outra porta |
| `413` | Corpo do login acima de 4 KiB |
| `415` | Tipo de conteúdo do login diferente de JSON |
| `503` | Chave de sessão ausente ou banco indisponível |

## Cadastrar um produto

O cadastro exige sessão autenticada e os campos `name`, `description`, `image`, `price` e `stock`. Use até 100 caracteres no nome e até 2000 na descrição. A imagem é uma referência por nome de arquivo com extensão, como `tilapa.png`. Envie preço positivo com até duas casas decimais e estoque inteiro a partir de zero. A API obtém o vendedor pelo cookie da sessão e rejeita campos extras, incluindo `seller_id` e `user_id`.

No PowerShell, rode o exemplo abaixo com o backend em execução. A variável `$sessao` é obtida no login da seção anterior. Se você já chamou `/logout`, autentique-se novamente.

```powershell
$api = 'http://localhost:5000'
$produto = @{
    name = 'Tilapia para teste'
    description = 'File de tilapia fresco'
    image = 'tilapa.png'
    price = '29.90'
    stock = 12
} | ConvertTo-Json -Compress

# Sem cookie. Esperado 401 com erro em JSON.
$produto | curl.exe -i -H 'Content-Type: application/json' --data-binary '@-' "$api/products"

# Com o cookie do login. Esperado 201 com os dados em product.
Invoke-WebRequest -UseBasicParsing "$api/products" -Method Post `
    -ContentType 'application/json' -Body $produto -WebSession $sessao |
    Select-Object StatusCode, Content

# A consulta continua pública e inclui a nova oferta.
(Invoke-RestMethod "$api/products?search=Tilapia%20para%20teste").products
```

Campos inválidos retornam `400`. Um corpo acima de 64 KiB retorna `413` e um tipo de conteúdo diferente de JSON retorna `415`. O banco indisponível resulta em `503`, e falhas internas resultam em `500`. A transação evita que apenas uma das duas tabelas seja atualizada.

## Autor

Miguel Perino | João Pedro Magri
