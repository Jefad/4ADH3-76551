import asyncio
import os

from alembic import command as alembic_command
from alembic.config import Config as AlembicConfig
from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models import (Seat,
                       Table,
                       User)
from main import app


def seed_data(session: Session) -> None:
    """Seeds the database with initial tables and seats"""
    with session.begin():
        try:
            result = session.execute(select(Table))
            if result.scalar_one() > 0:
                return
        except Exception as e:
            print(f"Warning {str(e)}")
            pass

        # Create 10 tables
        capacities = [4, 4, 5, 5, 6, 7, 8, 8, 9, 10]

        for i in range(len(capacities)):
            table = Table(table_number=i+1, capacity=capacities[i])
            session.add(table)
            session.flush()
            for _ in range(capacities[i]):
                seat = Seat(table_id=table.id)
                session.add(seat)


@app.on_event("startup")
async def startup():
    """Initiate database and creates tables on startup"""
    project_root = "/booking_service"

    os.chdir(project_root)

    versions_dir = os.path.join("alembic", "versions")
    os.makedirs(versions_dir, exist_ok=True)

    alembic_ini_path = "alembic.ini"
    alembic_cfg = AlembicConfig(alembic_ini_path)

    if not os.listdir(versions_dir):
        print("INFO:     No migration scripts found. Generating initial migration...")
        await asyncio.to_thread(alembic_command.revision,
                                alembic_cfg,
                                message="Initial migration",
                                autogenerate=True)
        print("INFO:     Initial migration script generated.")

    print("INFO:     Running database migrations...")
    await asyncio.to_thread(alembic_command.upgrade, alembic_cfg, "head")
    print("INFO:     Migrations applied successfully.")

    from db.database import SessionLocal

    print("INFO:     Seeding initial data...")
    with SessionLocal() as session:
        seed_data(session)
        print("INFO:     Data seeding complete.")
