Restaurant Booking System
This project implements a RESTful API for a restaurant booking system using FastAPI, PostgreSQL, SQLAlchemy (async), and Alembic. The system is containerized using Docker and Docker Compose.

Features
Book tables based on the number of individuals.

Cancel existing reservations.

Authentication for booking and cancellation actions.

Price calculation based on seats or full table booking.

Handles odd-numbered booking requests by allocating the next even number of seats.

Prerequisites
Docker

Docker Compose

Project Structure
A high-level overview of the project structure:

.
├── alembic/
├── db/
├── main/
├── pg_config/
├── routers/
├── security/
├── tests/
├── .env
├── alembic.ini
├── requirements.txt
├── docker-compose.yml
└── Dockerfile

Setup and Running the Project
Clone the repository:

git clone <repository-url>
cd <repository-name>

Create a .env file:
Create a .env file in the root directory and add your environment variables.
See .env.example file.

Run security/keygen.py file to get public_key.pem and private_key.pem files

Build and run the containers:

docker compose up --build

This command will build the Docker images and start the FastAPI application and the PostgreSQL database containers.

Database Migrations:
Database migrations are run automatically every time the application starts. 
The startup script ensures the database schema is always up-to-date. There is no need to run any manual commands.

Access the API documentation:
The API is now running. You can access the interactive OpenAPI (Swagger) documentation at:
http://localhost:8000/docs

Access the Postman:
https://www.postman.com/jefad97/workspace/bookingservice

Running Tests
To run the tests, execute the following command while the containers are running:

docker compose exec booking_service pytest

This will run the test suite defined in the tests/ directory against the application.