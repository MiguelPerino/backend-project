# Loja MP Fish

Catálogo de peixes e ofertas por vendedor. O Flask serve a página HTML, CSS e JavaScript e a API JSON na mesma origem. Os controllers recebem as requisições, os models acessam o PostgreSQL com Psycopg e as views formatam o JSON.

## Instalação e execução

Use Docker com Compose. Na raiz do projeto, crie ou edite o arquivo local `.env`. Defina `DB_PASSWORD` e gere uma chave para `SECRET_KEY`:

```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

Copie a chave gerada para o `.env`. Use `SESSION_COOKIE_SECURE=false` para HTTP local e `true` se servir a aplicação por HTTPS. Os padrões de `DB_NAME`, `DB_USER` e `DB_PORT` são `ecommerce`, `postgres` e `5432`. Em um banco existente, mantenha o nome, o usuário e a senha configurados nele.

Em uma instalação nova, rode:

```powershell
docker compose up -d --build --wait
```

O PostgreSQL executa `database/init.sql` na primeira inicialização de um volume vazio. Em uma instalação existente, com o serviço `db` em execução e as migrações necessárias aplicadas, atualize o backend manualmente:

```powershell
docker compose up -d --build --no-deps backend
```

Esse comando pode substituir o container do backend para aplicar a imagem, que já inclui a página e as imagens da loja. O banco existente continua em uso.

## Usar e testar a loja

1. Abra [localhost:5000](http://localhost:5000/) pelo Flask. Sem sessão, a raiz redireciona para a tela de login.
2. Use **Cadastre-se** para criar uma conta. Após o sucesso, a aplicação volta à tela de login.
3. Entre com as credenciais cadastradas e recarregue a loja para conferir se a sessão é restaurada. Pesquise por peixe ou vendedor.
4. Cadastre um produto com nome, descrição, preço positivo, estoque inteiro e o nome de uma imagem em `frontend/imgs`, como `tilapa.png`. Confira o novo item na listagem.
5. Clique em **Sair** e confirme o retorno à tela de login. Sem uma sessão válida, `/loja/` e `/loja/index.html` redirecionam para o login. As APIs da loja retornam `401`.

## Rotas

| Método | Rota | Uso |
|---|---|---|
| GET | `/loja/` | Página da loja |
| GET | `/` | Redireciona para a loja ou para o login, conforme a sessão |
| GET | `/loja/login.html` | Tela pública de login |
| GET | `/loja/cadastro.html` | Tela pública de cadastro |
| GET | `/health` | Verificação da API |
| GET | `/products` | Lista ofertas e aceita `?search=` |
| GET | `/users` | Lista vendedores |
| POST | `/register` | Cria uma conta com `name`, `login` e `password` |
| POST | `/login` | Lê `login` e `password` do JSON e inicia a sessão |
| GET | `/me` | Consulta o usuário autenticado |
| POST | `/logout` | Encerra a sessão |
| POST | `/products` | Cadastra produto e oferta para o vendedor da sessão e retorna `201` |

O cadastro de conta aceita apenas `name` (1 a 100 caracteres após remover espaços nas pontas), `login` (3 a 50 caracteres após normalizar) e `password` (12 a 128 caracteres). O login começa com uma letra de `a` a `z` ou um número e pode conter também ponto, hífen e sublinhado. A API converte o login para minúsculas e remove espaços nas pontas. O cadastro retorna `201` com `{"user":{"id":...,"name":...,"login":...}}`. Repetir o mesmo login retorna `409`. Omitir um campo ou enviar um valor inválido retorna `400`. Use `POST /login` para iniciar a sessão depois do cadastro.

O cadastro de produto recebe `name`, `description`, `image`, `price` e `stock`. O backend identifica o vendedor pelo cookie de sessão e grava `products` e `user_products` na mesma transação. Os erros da API usam o formato `{"error":"mensagem"}`.

## Proteções de segurança

- **SQL Injection:** os models em `backend/models/` usam SQL fixo e enviam os valores variáveis em tuplas separadas para o Psycopg (`execute(query, params)`, com marcadores `%s`). Na busca, os sinais `%` ao redor do termo fazem parte do valor usado pelo `ILIKE`.
- **XSS:** os scripts do frontend criam os cartões com `document.createElement()` e exibem campos e mensagens com `textContent`. O controller de produtos e o JavaScript aceitam apenas nomes simples de arquivos com extensões de imagem permitidas. O Flask envia CSP, que restringe os recursos à própria origem e bloqueia scripts inline, e `X-Content-Type-Options: nosniff`, que impede o navegador de reinterpretar o tipo de arquivos de script e estilo.
- **Rate limiting:** em `backend/app.py`, cada IP (`request.remote_addr`) e endpoint tem sua própria janela de 60 segundos, iniciada na primeira requisição. O limite é de 5 para login e 5 para cadastro, 10 para criar ofertas e 60 para listar ofertas (GET e HEAD compartilham a cota). O bloqueio retorna JSON com HTTP `429` e `Retry-After` em segundos. Um lock protege os contadores entre threads, e a limpeza periódica remove janelas expiradas. Os contadores ficam em memória, são reiniciados com o processo e são adequados ao ambiente acadêmico com uma única instância. Múltiplos processos ou instâncias têm contadores independentes.

### Como demonstrar

1. Envie um login com pontuação SQL, como `teste';`, pela tela de login. A API deve responder `400`, sem iniciar uma sessão. Entre com credenciais válidas, pesquise o mesmo termo na loja e depois limpe a busca. A pesquisa deve tratar a pontuação como dado e o catálogo completo deve continuar disponível.
2. Em uma base de teste, cadastre uma oferta com `<script>alert(1)</script>` na descrição e uma imagem existente, como `tilapa.png`. Confira que o texto aparece no cartão e nenhum alerta abre. Nos cabeçalhos de resposta de `/loja/`, confira `Content-Security-Policy` e `X-Content-Type-Options`.
3. Numa instância de teste e com a cota de pesquisa livre, faça 61 consultas autenticadas seguidas e confira o `429` e o `Retry-After`. Aguarde os segundos indicados e repita a consulta para confirmar que volta a responder `200`. No PowerShell, crie a sessão com as credenciais de uma conta de teste:

   ```powershell
   $credenciais = @{ login = 'vendedor.teste'; password = 'SenhaTeste123!' } | ConvertTo-Json
   Invoke-WebRequest -Uri 'http://localhost:5000/login' -Method Post -ContentType 'application/json' -Body $credenciais -SessionVariable sessao
   1..61 | ForEach-Object {
       try {
           (Invoke-WebRequest -Uri 'http://localhost:5000/products' -WebSession $sessao).StatusCode
       } catch {
           $_.Exception.Response.StatusCode
           $_.Exception.Response.Headers
       }
   }
   ```

## Atualizar um banco existente

Aplique somente as migrações necessárias ao volume em uso, com o serviço `db` em execução. Inclua `migrate_legacy.sql` se `products` ainda guardar preço e estoque ou exigir `user_id`. A migração copia as ofertas com o vendedor original quando ele está registrado, preserva as ofertas já cadastradas e permite novas inserções pelo schema atual. Inclua `migrate_auth.sql` se `users` ainda não tiver as colunas de credenciais. Se precisar dos dois scripts, execute o legado primeiro. Mantenha os backups `backup_*.sql` apenas localmente.

```powershell
& {
    $OutputEncoding = [System.Text.UTF8Encoding]::new($false)
    $scripts = @('database/migrate_auth.sql')
    foreach ($script in $scripts) {
        Get-Content -Raw -Encoding UTF8 $script |
            docker compose exec -T db sh -c 'PGCLIENTENCODING=UTF8 psql -X -v ON_ERROR_STOP=1 -U "$POSTGRES_USER" -d "$POSTGRES_DB"'
        if ($LASTEXITCODE -ne 0) { break }
    }
}
```

## Escopo acadêmico

Os requisitos funcionais do Projeto 2 incluem API JSON com consulta, inserção e login, permissão de escrita, MVC, rotas REST, validação, mensagens de erro, segurança e uma página para consumir a API. O projeto usa a sessão nativa do Flask (Aula 6), valida dados e responde com erros HTTP (Aula 7), e adota hash de senhas, SQL parametrizado, verificação de origem nos POSTs e renderização segura (Aula 8). Upload, JWT e cache de aplicação são tópicos das aulas e não são exigidos pelo enunciado.

O enunciado cita MySQL. Esta versão mantém PostgreSQL por orientação do projeto. Confirme com o professor a aceitação do SGBD e das bibliotecas. O enunciado também exige contribuições individuais no Git e apresentação individual.

## Autores

Miguel Perino | João Pedro Magri
