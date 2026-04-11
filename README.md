# ballstore-api

API REST central do sistema. Gerencia produtos, pedidos, estoque, financeiro e eventos. Todos os frontends (ecommerce, ERP, logística) dependem dela.

## Stack

- Python 3.9+
- Flask 3.1 + Flask-SQLAlchemy + Flask-CORS
- SQLite (arquivo em `db/ecomlogiserp.db`, criado automaticamente)

## Estrutura

```
app.py              # bootstrap do Flask e seed inicial
controllers/        # rotas (blueprints) por recurso
services/           # regras de negócio
repositories/       # acesso a dados
models/             # entidades SQLAlchemy (um arquivo por model)
db/                 # banco SQLite (não versionado)
```

## Como rodar

```bash
cd ballstore-api

# 1. Criar e ativar o venv
python3 -m venv venv
source venv/bin/activate

# 2. Instalar dependências
pip install -r requirements.txt

# 3. Subir a API (porta 5001)
python app.py
```

Se tudo deu certo, a API está em `http://localhost:5001`. Na primeira execução o banco é criado e populado com **produtos, estoque e despesas operacionais** — a lista de pedidos começa vazia.

### Popular pedidos de exemplo

Se quiser ~100 pedidos de demonstração (em vários estágios, com cenários de resolução), suba a API com a flag:

```bash
python app.py --seed-orders
```

O seed de pedidos só roda se a tabela estiver vazia. Para repopular, apague o banco antes:

```bash
rm db/ecomlogiserp.db
python app.py --seed-orders
```

## Endpoints principais

- `GET /api/products` — catálogo
- `POST /api/orders` — criar pedido
- `GET /api/orders` — listar pedidos (com filtros)
- `GET /api/stock` — situação do estoque
- `GET /api/financial` — lançamentos financeiros
- `GET /api/events` — eventos do sistema

## Resetar o banco

Apague o arquivo e rode a API novamente:

```bash
rm db/ecomlogiserp.db
python app.py
```
