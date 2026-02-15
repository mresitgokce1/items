# ComDigital Case - FastAPI Backend API

Production-ready RESTful API built with **FastAPI**, **PostgreSQL**, and **Redis**.

## Technology Stack

- **Language:** Python 3.11
- **Framework:** FastAPI
- **Database:** PostgreSQL 15
- **Cache:** Redis 7
- **Authentication:** JWT (python-jose)
- **ORM:** SQLAlchemy (async)
- **Migrations:** Alembic
- **Testing:** pytest + pytest-asyncio
- **Containerization:** Docker + Docker Compose
- **Logging:** structlog (structured JSON)

## Prerequisites

- Docker & Docker Compose
- Python 3.10+ (for local development only)

## Quick Start

```bash
# Clone the repository
git clone https://github.com/mresitgokce1/items.git
cd comdigital-case

# Copy environment file
cp .env.example .env.dev

# Build and run all services
docker-compose up --build
```

The API will be available at `http://localhost:8000`.

## Database Migrations

```bash
# Run migrations
docker-compose exec app alembic upgrade head

# Create a new migration
docker-compose exec app alembic revision --autogenerate -m "description"
```

## Running Tests

```bash
# Run all tests with coverage
docker-compose exec app pytest --cov=app --cov-report=html --cov-report=term

# Run only unit tests
docker-compose exec app pytest tests/unit/

# Run only integration tests
docker-compose exec app pytest tests/integration/
```

## API Endpoints

| Method | Endpoint | Auth Required | Description |
|--------|----------|:---:|-------------|
| POST | `/api/users/register` | No | Register a new user |
| POST | `/api/users/login` | No | Login and get tokens |
| POST | `/api/users/refresh` | No | Refresh access token |
| GET | `/api/users/profile` | Yes | Get user profile |
| PUT | `/api/users/profile` | Yes | Update user profile |
| GET | `/api/items` | Yes | List items (paginated, filterable) |
| POST | `/api/items` | Yes | Create a new item |
| GET | `/api/items/{id}` | Yes | Get item by ID |
| PUT | `/api/items/{id}` | Yes | Update item (own only) |
| DELETE | `/api/items/{id}` | Yes | Delete item (own only) |
| GET | `/api/items/analytics/category-density` | Yes | Category distribution analytics |
| GET | `/health` | No | Health check |

## Example Requests

### Register
```bash
curl -X POST http://localhost:8000/api/users/register \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123!",
    "first_name": "John",
    "last_name": "Doe"
  }'
```

### Login
```bash
curl -X POST http://localhost:8000/api/users/login \
  -H "Content-Type: application/json" \
  -d '{
    "email": "user@example.com",
    "password": "SecurePass123!"
  }'
```

### Create Item (authenticated)
```bash
curl -X POST http://localhost:8000/api/items \
  -H "Content-Type: application/json" \
  -H "Authorization: Bearer <access_token>" \
  -d '{
    "name": "Laptop",
    "category": "electronics",
    "status": "active"
  }'
```

### List Items with Filtering
```bash
curl -X GET "http://localhost:8000/api/items?page=1&per_page=10&category=electronics&sort_by=name&sort_order=asc" \
  -H "Authorization: Bearer <access_token>"
```

### Category Analytics
```bash
curl -X GET http://localhost:8000/api/items/analytics/category-density \
  -H "Authorization: Bearer <access_token>"
```

## API Documentation

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

## Project Structure

```
├── app/
│   ├── auth/           # (reserved)
│   ├── core/           # Config, security, dependencies
│   ├── database/       # DB connection, Redis, base models
│   ├── items/          # Items CRUD + analytics
│   ├── middleware/      # Logging, rate limiting
│   ├── users/          # User management + auth
│   └── main.py         # FastAPI app entry point
├── tests/
│   ├── unit/           # Unit tests
│   └── integration/    # Integration tests
├── alembic/            # Database migrations
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

## Architecture

The project follows the **Router → Service → Repository** pattern:

- **Router:** HTTP layer, request/response handling
- **Service:** Business logic, validation, orchestration
- **Repository:** Data access layer, database queries

## Environment Variables

See `.env.example` for all available configuration options.

## Security Features

- JWT-based authentication with refresh tokens
- Password hashing with bcrypt
- Redis-based rate limiting (5/min login, 100/min general)
- Input validation via Pydantic
- SQL injection prevention via SQLAlchemy ORM
- CORS middleware
- Security headers
- Non-root Docker user
