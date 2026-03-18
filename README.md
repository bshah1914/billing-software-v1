# Billing Platform

A production-grade SaaS billing platform built for Indian businesses. Manage clients, generate GST-compliant invoices, track payments, send automated reminders, and gain insights through AI-powered analytics.

## Tech Stack

| Layer        | Technology                                      |
|--------------|--------------------------------------------------|
| **Backend**  | Python 3.11, FastAPI, SQLAlchemy 2.0, Alembic    |
| **Frontend** | React 18, Tailwind CSS, React Query, Zustand     |
| **Database** | PostgreSQL 15                                    |
| **Cache**    | Redis 7                                          |
| **Tasks**    | Celery 5 with Redis broker                       |
| **PDF**      | WeasyPrint (HTML to PDF)                         |
| **Payments** | Stripe, Razorpay                                 |
| **Storage**  | AWS S3 (or S3-compatible)                        |
| **AI**       | OpenAI API                                       |
| **Infra**    | Docker, Docker Compose, Nginx                    |

## Features

- Multi-tenant company management with role-based access (owner, admin, accountant, viewer)
- Client management with GST/PAN validation
- Product and service catalog with HSN/SAC codes
- GST-compliant invoice generation (CGST, SGST, IGST)
- Professional PDF invoices via WeasyPrint
- Recurring invoice automation
- Payment tracking with Stripe and Razorpay integration
- Automated email notifications and payment reminders
- Overdue invoice detection and alerts
- Audit logging for compliance
- AI-powered analytics and insights
- Mobile-responsive React frontend

## Prerequisites

- **Docker** >= 20.10 and **Docker Compose** >= 2.0
- Or, for manual setup:
  - Python 3.11+
  - Node.js 18+
  - PostgreSQL 15+
  - Redis 7+

## Quick Start with Docker

1. **Clone the repository**

```bash
git clone <repository-url>
cd Billing
```

2. **Create environment file**

```bash
cp backend/.env.example docker/.env
```

Edit `docker/.env` and set your values (at minimum, change `SECRET_KEY`).

3. **Start all services**

```bash
cd docker
docker compose up -d --build
```

4. **Run database migrations**

```bash
docker compose exec backend alembic upgrade head
```

5. **Access the application**

| Service   | URL                        |
|-----------|----------------------------|
| Frontend  | http://localhost            |
| Backend   | http://localhost:8000       |
| API Docs  | http://localhost:8000/docs  |

6. **Stop services**

```bash
docker compose down
```

To also remove volumes (database data):

```bash
docker compose down -v
```

## Manual Setup

### Backend

```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your database, Redis, and other settings

# Run migrations
alembic upgrade head

# Start the server
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Celery Workers

```bash
cd backend

# Start worker
celery -A app.workers.celery_app worker --loglevel=info

# Start beat scheduler (in a separate terminal)
celery -A app.workers.celery_app beat --loglevel=info
```

### Frontend

```bash
cd frontend

# Install dependencies
npm install

# Start development server
npm start
```

The frontend will be available at http://localhost:3000.

## API Documentation

Once the backend is running, interactive API documentation is available at:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key API Endpoints

| Method | Endpoint                          | Description                   |
|--------|-----------------------------------|-------------------------------|
| POST   | `/api/v1/auth/signup`             | Register a new account        |
| POST   | `/api/v1/auth/login`              | Authenticate and get tokens   |
| GET    | `/api/v1/companies/me`            | Get current company profile   |
| GET    | `/api/v1/clients`                 | List clients                  |
| POST   | `/api/v1/clients`                 | Create a client               |
| GET    | `/api/v1/products`                | List products                 |
| POST   | `/api/v1/products`                | Create a product              |
| GET    | `/api/v1/invoices`                | List invoices                 |
| POST   | `/api/v1/invoices`                | Create an invoice             |
| POST   | `/api/v1/invoices/{id}/send`      | Send invoice via email        |
| GET    | `/api/v1/invoices/{id}/pdf`       | Download invoice PDF          |
| GET    | `/api/v1/payments`                | List payments                 |
| POST   | `/api/v1/payments`                | Record a payment              |
| GET    | `/api/v1/notifications`           | List notifications            |
| GET    | `/api/v1/reports/dashboard`       | Dashboard statistics          |

## Project Structure

```
Billing/
├── backend/
│   ├── alembic/                  # Database migrations
│   │   ├── versions/             # Migration files
│   │   └── env.py                # Alembic environment
│   ├── app/
│   │   ├── api/
│   │   │   └── routes/           # API route handlers
│   │   ├── core/
│   │   │   ├── config.py         # Application settings
│   │   │   ├── database.py       # Database engine & session
│   │   │   ├── dependencies.py   # FastAPI dependencies
│   │   │   └── security.py       # JWT & password hashing
│   │   ├── models/               # SQLAlchemy ORM models
│   │   ├── schemas/              # Pydantic request/response schemas
│   │   ├── services/             # Business logic layer
│   │   │   ├── ai/               # AI-powered features
│   │   │   ├── auth/             # Authentication service
│   │   │   ├── clients/          # Client management
│   │   │   ├── invoices/         # Invoice operations
│   │   │   ├── notifications/    # Notification service
│   │   │   ├── payments/         # Payment processing
│   │   │   ├── pdf/              # PDF generation
│   │   │   └── reports/          # Reporting & analytics
│   │   ├── templates/            # Jinja2 HTML templates
│   │   └── workers/              # Celery tasks
│   ├── alembic.ini               # Alembic configuration
│   ├── requirements.txt          # Python dependencies
│   └── .env.example              # Environment variable template
├── frontend/
│   ├── public/                   # Static public assets
│   ├── src/                      # React source code
│   ├── package.json              # Node.js dependencies
│   └── tailwind.config.js        # Tailwind CSS config
├── docker/
│   ├── docker-compose.yml        # Full stack orchestration
│   ├── Dockerfile.backend        # Backend container image
│   ├── Dockerfile.frontend       # Frontend container image
│   └── nginx.conf                # Nginx reverse proxy config
└── README.md
```

## Environment Variables

| Variable                   | Description                          | Default                          |
|----------------------------|--------------------------------------|----------------------------------|
| `DATABASE_URL`             | PostgreSQL connection string         | `postgresql://billing:billing123@localhost:5432/billing_db` |
| `REDIS_URL`                | Redis connection string              | `redis://localhost:6379/0`       |
| `SECRET_KEY`               | JWT signing key (change in prod!)    | `change-this-...`                |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | JWT access token lifetime         | `30`                             |
| `REFRESH_TOKEN_EXPIRE_DAYS`   | JWT refresh token lifetime        | `7`                              |
| `SMTP_HOST`                | SMTP server hostname                 | `smtp.gmail.com`                 |
| `SMTP_PORT`                | SMTP server port                     | `587`                            |
| `SMTP_USERNAME`            | SMTP authentication username         |                                  |
| `SMTP_PASSWORD`            | SMTP authentication password         |                                  |
| `S3_BUCKET_NAME`           | S3 bucket for file storage           |                                  |
| `S3_REGION`                | AWS region                           | `ap-south-1`                     |
| `OPENAI_API_KEY`           | OpenAI API key for AI features       |                                  |
| `STRIPE_SECRET_KEY`        | Stripe secret API key                |                                  |
| `RAZORPAY_KEY_ID`          | Razorpay key ID                      |                                  |
| `CELERY_BROKER_URL`        | Celery broker (Redis)                | `redis://localhost:6379/1`       |

See `backend/.env.example` for the complete list.

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/your-feature`)
3. Make your changes with tests
4. Ensure linting passes (`ruff check .`)
5. Commit with a clear message (`git commit -m "Add: your feature description"`)
6. Push to your branch (`git push origin feature/your-feature`)
7. Open a Pull Request with a description of the changes

### Code Style

- **Backend**: Follow PEP 8. Use `ruff` for linting and formatting.
- **Frontend**: Follow the existing ESLint configuration.
- **Commits**: Use conventional commit prefixes (Add, Fix, Update, Refactor, Docs, Test).

### Running Tests

```bash
# Backend
cd backend
pytest

# Frontend
cd frontend
npm test
```

## License

This project is proprietary software. All rights reserved.
