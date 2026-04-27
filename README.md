# PlayToPay – Minimal Payout Engine

## Overview

A simplified payout system for Indian freelancers receiving international payments.
Focus: **ledger integrity, idempotency, concurrency safety, and retry mechanisms**.

---

## Tech Stack

* Backend: Django + DRF
* Database: PostgreSQL
* Worker: Celery
* Frontend: React + Tailwind

---

## Setup Instructions

### Backend

```bash
cd backend
python -m venv venv
venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py runserver
```

### Run Worker

```bash
celery -A config worker --pool=solo --loglevel=info
```

---

## Seed Data

```bash
python seed.py
```

---

## Features

* Ledger-based accounting (no floats)
* Idempotent payout API
* Concurrency-safe balance handling
* Background payout processing
* Retry with exponential backoff
* Real-time dashboard

---

## API Endpoints

* POST `/api/v1/payouts`
* GET `/api/v1/balance/{merchant_id}`
* GET `/api/v1/payouts/{merchant_id}`
