from datetime import date

import pytest
from fastapi.testclient import TestClient

from carnet_entretien.api.dependencies import get_todays_date, get_vehicle_repository
from carnet_entretien.api.main import app
from carnet_entretien.repositories.in_memory_vehicle_repository import InMemoryVehicleRepository

TODAY = date(2026, 12, 1)


@pytest.fixture
def client():
    repository = InMemoryVehicleRepository()
    app.dependency_overrides[get_vehicle_repository] = lambda: repository
    app.dependency_overrides[get_todays_date] = lambda: TODAY
    yield TestClient(app)
    app.dependency_overrides.clear()
