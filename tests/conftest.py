from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import StaticPool, create_engine
from sqlalchemy.orm import sessionmaker

from carnet_entretien.api.dependencies import get_todays_date, get_vehicle_repository
from carnet_entretien.api.main import app
from carnet_entretien.db.tables import Base
from carnet_entretien.repositories.in_memory_vehicle_repository import InMemoryVehicleRepository
from carnet_entretien.repositories.sql_vehicle_repository import SqlVehicleRepository
from carnet_entretien.repositories.vehicle_repository import VehicleRepository

TODAY = date(2026, 12, 1)


@pytest.fixture(params=["memory", "sql"])
def client(request):
    repository: VehicleRepository
    if request.param == "memory":
        repository = InMemoryVehicleRepository()
    else:
        engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
        Base.metadata.create_all(engine)
        repository = SqlVehicleRepository(sessionmaker(engine))
    app.dependency_overrides[get_vehicle_repository] = lambda: repository
    app.dependency_overrides[get_todays_date] = lambda: TODAY
    yield TestClient(app)
    app.dependency_overrides.clear()
