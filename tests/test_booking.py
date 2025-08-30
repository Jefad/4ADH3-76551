import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import (AsyncSession,
                                    async_sessionmaker,
                                    create_async_engine)

from db.database import get_async_db
from db.models import (Base,
                       Reservation,
                       Table,
                       User)
from main import app
from security.jwt_operations import access_security
from security.password_operations import get_password_hash

# Use an in-memory SQLite database for testing
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestingSessionLocal = async_sessionmaker(autocommit=False,
                                         autoflush=False,
                                         bind=engine,
                                         expire_on_commit=False,
                                         class_=AsyncSession)


@pytest.fixture(scope="function")
async def setup_test_environment():
    async with engine.connect() as conn:
        transaction = await conn.begin()

        await conn.run_sync(Base.metadata.create_all)

        TestSessionMaker = async_sessionmaker(autocommit=False, autoflush=False, bind=conn, class_=AsyncSession)

        async def override_get_db_test():
            async with TestSessionMaker() as session:
                yield session

        app.dependency_overrides[get_async_db] = override_get_db_test

        async with TestSessionMaker() as session:
            from routers.booking.booking_utils import seed_data
            await seed_data(session)

            test_user = User(id=1,
                             phone_number="1234567890",
                             hashed_password=get_password_hash("testpassword"))
            session.add(test_user)
            await session.flush()

        yield

        await transaction.rollback()

    app.dependency_overrides.clear()


@pytest.fixture(scope="function")
def auth_headers():
    """Fixture to create authentication headers for the default test user."""
    token_subject = {"id": 1, "phone_number": "1234567890"}
    token = access_security.create_access_token(subject=token_subject)
    return {"Authorization": f"Bearer {token}"}


@pytest.mark.asyncio
async def test_book_table_even_seats(setup_test_environment,
                                     auth_headers: dict):
    """Test booking a table with an even number of people."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/book",
                                     params={"num_individuals": 4},
                                     headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["seats"] == 4
        assert data["table_id"] is not None


@pytest.mark.asyncio
async def test_book_table_odd_seats_round_up(setup_test_environment,
                                             auth_headers: dict):
    """Test booking for an odd number that should round up."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        response = await client.post("/book",
                                     params={"num_individuals": 3},
                                     headers=auth_headers)
        assert response.status_code == 201
        data = response.json()
        assert data["seats"] == 4


@pytest.mark.asyncio
async def test_create_and_cancel_booking_flow(setup_test_environment,
                                              auth_headers: dict):
    """Test the full flow of creating and then canceling a reservation."""
    async with AsyncClient(app=app, base_url="http://test") as client:
        # 1. Create a reservation
        booking_response = await client.post("/book",
                                             params={"num_individuals": 2},
                                             headers=auth_headers)
        assert booking_response.status_code == 201
        reservation_id = booking_response.json()["reservation_id"]

        # 2. Cancel the reservation
        cancel_response = await client.post("/cancel",
                                            params={"reservation_id": reservation_id},
                                            headers=auth_headers)
        assert cancel_response.status_code == 202

        # 3. Verify it was deleted from the database
        async with TestingSessionLocal() as session:
            res = await session.get(Reservation, reservation_id)
            assert res is None
