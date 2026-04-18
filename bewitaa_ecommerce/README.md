# 🛍️ Bewitaa E-commerce API

> API RESTful para o e-commerce **Bewitaa**, desenvolvida com **Django 5** e **Django REST Framework**.

---

## 📋 Índice

1. [Visão Geral](#visão-geral)
2. [Arquitectura do Sistema](#arquitectura-do-sistema)
3. [Tecnologias Utilizadas](#tecnologias-utilizadas)
4. [Estrutura do Projecto](#estrutura-do-projecto)
5. [Instalação e Configuração](#instalação-e-configuração)
6. [Endpoints da API](#endpoints-da-api)
7. [Autenticação JWT](#autenticação-jwt)
8. [Módulos do Sistema](#módulos-do-sistema)
9. [Pagamentos](#pagamentos)
10. [Deploy com Docker](#deploy-com-docker)

---

## Visão Geral

O **Bewitaa E-commerce** é uma plataforma de comércio electrónico desenvolvida para o mercado angolano, suportando pagamentos via **Stripe** (cartão internacional) e **Multicaixa Express** (pagamento local). A API segue o padrão **REST** com autenticação via **JWT (JSON Web Token)**.

---

## Arquitectura do Sistema

```
┌─────────────────────────────────────────────────────────┐
│                    CLIENTE (Frontend)                    │
│            React / Vue / Mobile App                     │
└────────────────────────┬────────────────────────────────┘
                         │ HTTP/HTTPS
                         ▼
┌─────────────────────────────────────────────────────────┐
│                   NGINX (Proxy Reverso)                 │
│              Porta 80 / 443 (HTTPS)                     │
└────────────────────────┬────────────────────────────────┘
                         │
                         ▼
┌─────────────────────────────────────────────────────────┐
│              DJANGO + DRF (Backend API)                 │
│                   Porta 8000                            │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐  │
│  │ Accounts │ │ Products │ │  Orders  │ │Payments  │  │
│  │   App    │ │   App    │ │   App    │ │   App    │  │
│  └──────────┘ └──────────┘ └──────────┘ └──────────┘  │
│  ┌──────────┐                                          │
│  │   Cart   │                                          │
│  │   App    │                                          │
│  └──────────┘                                          │
└───────────┬──────────────────────┬─────────────────────┘
            │                      │
            ▼                      ▼
┌───────────────────┐   ┌─────────────────────┐
│   PostgreSQL 16   │   │      Redis 7         │
│  (Base de Dados)  │   │  (Cache + Celery)    │
└───────────────────┘   └─────────────────────┘
```

---

## Tecnologias Utilizadas

| Tecnologia                   | Versão  | Função                                  |
|------------------------------|---------|-----------------------------------------|
| Python                       | 3.12    | Linguagem de programação                |
| Django                       | 5.0.4   | Framework web principal                 |
| Django REST Framework (DRF)  | 3.15.1  | Construção da API RESTful               |
| djangorestframework-simplejwt | 5.3.1  | Autenticação JWT                        |
| PostgreSQL                   | 16      | Base de dados relacional                |
| Redis                        | 7       | Cache e broker de mensagens             |
| Celery                       | 5.4.0   | Tarefas assíncronas                     |
| Stripe                       | 9.5.0   | Gateway de pagamento internacional      |
| drf-spectacular              | 0.27.2  | Documentação automática OpenAPI/Swagger |
| Docker & Docker Compose      | —       | Containerização e deploy                |
| Nginx                        | Alpine  | Proxy reverso e servidor de ficheiros   |
| Gunicorn                     | 22.0.0  | Servidor WSGI para produção             |

---

## Estrutura do Projecto

```
bewitaa_ecommerce/
│
├── bewitaa/                    # Configurações do projecto Django
│   ├── settings.py             # Todas as configurações
│   ├── urls.py                 # URLs principais
│   ├── wsgi.py                 # Ponto de entrada WSGI
│   └── admin_config.py         # Configuração do admin Django
│
├── apps/
│   ├── accounts/               # App de utilizadores e autenticação
│   │   ├── models.py           # User (personalizado), Address
│   │   ├── serializers.py      # Serializers de registo/perfil
│   │   ├── views.py            # Login, Registo, Perfil, Endereços
│   │   └── urls.py             # Rotas de autenticação
│   │
│   ├── products/               # App de catálogo de produtos
│   │   ├── models.py           # Category, Product, ProductImage, Variant, Review
│   │   ├── serializers.py      # Serializers de listagem e detalhe
│   │   ├── views.py            # CRUD produtos + filtros avançados
│   │   └── urls.py             # Rotas de produtos
│   │
│   ├── cart/                   # App de carrinho de compras
│   │   ├── cart.py             # Models + Serializers + Views
│   │   └── urls.py             # Rotas do carrinho
│   │
│   ├── orders/                 # App de encomendas
│   │   ├── models.py           # Order, OrderItem, OrderStatusHistory
│   │   ├── orders.py           # Serializers + Views
│   │   └── urls.py             # Rotas de encomendas
│   │
│   └── payments/               # App de pagamentos
│       ├── payments.py         # Models + Stripe + Multicaixa + Views
│       └── urls.py             # Rotas de pagamentos
│
├── requirements.txt            # Dependências Python
├── Dockerfile                  # Imagem Docker
├── docker-compose.yml          # Orquestração de serviços
├── nginx.conf                  # Configuração Nginx
├── .env.example                # Exemplo de variáveis de ambiente
└── README.md                   # Esta documentação
```

---

## Instalação e Configuração

### Pré-requisitos
- Python 3.12+
- PostgreSQL 16+
- Redis 7+
- Docker (opcional, recomendado)

### Instalação Local

```bash
# 1. Clonar o repositório
git clone https://github.com/bewitaa/ecommerce-api.git
cd bewitaa_ecommerce

# 2. Criar ambiente virtual
python -m venv venv
source venv/bin/activate          # Linux/macOS
venv\Scripts\activate             # Windows

# 3. Instalar dependências
pip install -r requirements.txt

# 4. Configurar variáveis de ambiente
cp .env.example .env
# Editar o ficheiro .env com os seus valores

# 5. Aplicar migrações
python manage.py migrate

# 6. Popular dados iniciais
python manage.py seed_data

# 7. Iniciar servidor de desenvolvimento
python manage.py runserver
```

### Instalação com Docker (Recomendado)

```bash
# Construir e iniciar todos os serviços
docker-compose up --build

# Aplicar migrações (primeira vez)
docker-compose exec api python manage.py migrate

# Popular dados iniciais
docker-compose exec api python manage.py seed_data

# Criar superutilizador manualmente
docker-compose exec api python manage.py createsuperuser
```

---

## Endpoints da API

### Base URL
- **Desenvolvimento:** `http://localhost:8000/api/v1/`
- **Documentação Swagger:** `http://localhost:8000/api/docs/`
- **Admin Django:** `http://localhost:8000/admin/`

### Autenticação

| Método | Endpoint                   | Descrição                        | Autenticação |
|--------|----------------------------|----------------------------------|--------------|
| POST   | `/auth/login/`             | Login (retorna tokens JWT)       | ❌ Pública   |
| POST   | `/auth/register/`          | Registo de novo utilizador       | ❌ Pública   |
| POST   | `/auth/logout/`            | Logout (invalida refresh token)  | ✅ JWT        |
| POST   | `/auth/token/refresh/`     | Renovar access token             | ❌ Pública   |
| GET    | `/auth/profile/`           | Ver perfil do utilizador         | ✅ JWT        |
| PUT    | `/auth/profile/`           | Actualizar perfil                | ✅ JWT        |
| POST   | `/auth/change-password/`   | Alterar senha                    | ✅ JWT        |

### Endereços

| Método | Endpoint                       | Descrição                    | Autenticação |
|--------|-------------------------------|------------------------------|--------------|
| GET    | `/auth/addresses/`            | Listar endereços             | ✅ JWT        |
| POST   | `/auth/addresses/`            | Criar endereço               | ✅ JWT        |
| PUT    | `/auth/addresses/{id}/`       | Actualizar endereço          | ✅ JWT        |
| DELETE | `/auth/addresses/{id}/`       | Eliminar endereço            | ✅ JWT        |
| POST   | `/auth/addresses/{id}/set_default/` | Definir como padrão   | ✅ JWT        |

### Produtos

| Método | Endpoint                            | Descrição                         | Autenticação   |
|--------|-------------------------------------|-----------------------------------|----------------|
| GET    | `/products/`                        | Listar produtos (com filtros)     | ❌ Pública     |
| GET    | `/products/{slug}/`                 | Detalhe do produto                | ❌ Pública     |
| POST   | `/products/`                        | Criar produto                     | ✅ Admin       |
| PUT    | `/products/{slug}/`                 | Actualizar produto                | ✅ Admin       |
| DELETE | `/products/{slug}/`                 | Eliminar produto                  | ✅ Admin       |
| GET    | `/products/featured/`               | Produtos em destaque              | ❌ Pública     |
| GET    | `/products/on_sale/`                | Produtos em promoção              | ❌ Pública     |
| GET    | `/products/{slug}/reviews/`         | Avaliações do produto             | ❌ Pública     |
| POST   | `/products/{slug}/reviews/`         | Criar avaliação                   | ✅ JWT         |
| GET    | `/products/categories/`             | Listar categorias                 | ❌ Pública     |

**Parâmetros de filtragem de produtos:**
```
GET /api/v1/products/?category=moda-feminina&min_price=5000&max_price=50000&in_stock=true&on_sale=true&search=vestido&ordering=-price
```

### Carrinho

| Método | Endpoint                            | Descrição                    | Autenticação |
|--------|-------------------------------------|------------------------------|--------------|
| GET    | `/cart/my_cart/`                    | Ver carrinho                 | ✅ JWT        |
| POST   | `/cart/add/`                        | Adicionar item               | ✅ JWT        |
| PATCH  | `/cart/update/{item_id}/`           | Actualizar quantidade        | ✅ JWT        |
| DELETE | `/cart/remove/{item_id}/`           | Remover item                 | ✅ JWT        |
| DELETE | `/cart/clear/`                      | Esvaziar carrinho            | ✅ JWT        |

### Encomendas

| Método | Endpoint                            | Descrição                    | Autenticação |
|--------|-------------------------------------|------------------------------|--------------|
| GET    | `/orders/`                          | Listar encomendas            | ✅ JWT        |
| POST   | `/orders/`                          | Criar encomenda              | ✅ JWT        |
| GET    | `/orders/{id}/`                     | Detalhe da encomenda         | ✅ JWT        |
| POST   | `/orders/{id}/cancel/`              | Cancelar encomenda           | ✅ JWT        |
| PATCH  | `/orders/{id}/update_status/`       | Actualizar estado            | ✅ Admin      |

### Pagamentos

| Método | Endpoint                                | Descrição                         | Autenticação |
|--------|-----------------------------------------|-----------------------------------|--------------|
| POST   | `/payments/stripe/create-intent/`       | Iniciar pagamento Stripe          | ✅ JWT        |
| POST   | `/payments/stripe/webhook/`             | Webhook Stripe (uso interno)      | ❌ Stripe     |
| POST   | `/payments/multicaixa/request/`         | Iniciar pagamento Multicaixa      | ✅ JWT        |
| GET    | `/payments/history/`                    | Histórico de pagamentos           | ✅ JWT        |

---

## Autenticação JWT

O sistema usa **JSON Web Tokens (JWT)** com duplo token:

```
┌─────────────────────────────────────────────────────┐
│                  FLUXO JWT BEWITAA                  │
│                                                     │
│  1. POST /auth/login/  →  { access, refresh }       │
│                                                     │
│  2. Usar access token no header:                    │
│     Authorization: Bearer <access_token>            │
│                                                     │
│  3. Access token expira em 60 minutos               │
│                                                     │
│  4. Renovar: POST /auth/token/refresh/              │
│     { "refresh": "<refresh_token>" }                │
│     →  { "access": "<novo_access_token>" }          │
│                                                     │
│  5. Refresh token expira em 7 dias                  │
│                                                     │
│  6. Logout: POST /auth/logout/                      │
│     Invalida o refresh token (blacklist)            │
└─────────────────────────────────────────────────────┘
```

### Exemplo de Login

```bash
curl -X POST http://localhost:8000/api/v1/auth/login/ \
  -H "Content-Type: application/json" \
  -d '{"email": "admin@bewitaa.com", "password": "Bewitaa@2024"}'
```

**Resposta:**
```json
{
  "access": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "user": {
    "id": 1,
    "email": "admin@bewitaa.com",
    "full_name": "Admin Bewitaa",
    "is_staff": true
  }
}
```

---

## Módulos do Sistema

### 1. Accounts (Utilizadores)
- Modelo de utilizador personalizado com **email** como identificador
- Registo com validação de senha
- Gestão de endereços múltiplos (entrega e faturação)
- Alteração de senha segura

### 2. Products (Produtos)
- Catálogo hierárquico com **categorias e subcategorias**
- Suporte a **variantes** (tamanho, cor)
- **Imagens múltiplas** por produto
- Sistema de **avaliações** com verificação de compra
- Filtros avançados: preço, categoria, stock, promoção
- Pesquisa full-text por nome, descrição, SKU

### 3. Cart (Carrinho)
- Carrinho persistente por utilizador
- Suporte a variantes de produto
- Cálculo automático de subtotais e totais

### 4. Orders (Encomendas)
- Criação de encomenda a partir do carrinho
- **Snapshot** dos dados do produto no momento da compra
- Histórico de mudanças de estado
- Frete grátis automático acima de 10.000 AOA

### 5. Payments (Pagamentos)
- **Stripe** para pagamentos com cartão internacional
- **Multicaixa Express** para pagamento local angolano
- Webhook para confirmação automática de pagamentos
- Histórico completo de transacções

---

## Fluxo Completo de Compra

```
Utilizador                    API Bewitaa                   Serviços Externos
    │                              │                               │
    │─── POST /auth/login/ ───────>│                               │
    │<── { access_token } ─────────│                               │
    │                              │                               │
    │─── GET /products/ ──────────>│                               │
    │<── [lista de produtos] ──────│                               │
    │                              │                               │
    │─── POST /cart/add/ ─────────>│                               │
    │<── { carrinho actualizado } ─│                               │
    │                              │                               │
    │─── POST /orders/ ───────────>│                               │
    │<── { encomenda criada } ─────│                               │
    │                              │                               │
    │─ POST /payments/stripe/ ────>│                               │
    │                              │── create PaymentIntent ──────>│ Stripe
    │<── { client_secret } ────────│<─ { payment_intent } ─────────│
    │                              │                               │
    │─── [confirmar no frontend] ─>│                               │ Stripe
    │                              │<── webhook: payment.succeeded ─│
    │                              │── actualizar encomenda ───────>│ DB
    │<── encomenda CONFIRMADA ──── │                               │
```

---

## Deploy com Docker

```bash
# Produção
docker-compose up -d --build

# Ver logs
docker-compose logs -f api

# Executar comandos
docker-compose exec api python manage.py migrate
docker-compose exec api python manage.py seed_data
docker-compose exec api python manage.py createsuperuser

# Parar serviços
docker-compose down

# Parar e remover volumes (CUIDADO: apaga dados!)
docker-compose down -v
```

---

## Credenciais Padrão (após seed_data)

| Função         | Email                  | Senha         |
|----------------|------------------------|---------------|
| Administrador  | admin@bewitaa.com      | Bewitaa@2024  |

> ⚠️ **Altere sempre as credenciais em produção!**

---

## Licença

Este projecto foi desenvolvido para fins académicos — Monografia de Licenciatura.  
**Empresa:** Bewitaa | **Desenvolvido com** Django REST Framework.
