from uuid import uuid4


def test_read_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_vehicle_returns_201_and_contains_id(client):
    response = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": 39000, "first_registration_date": "2019-07-12"},
    )

    assert response.status_code == 201
    assert "id" in response.json()


def test_create_vehicle_with_registration_date_in_the_futur_returns_error(client):
    response = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": 39000, "first_registration_date": "2026-12-12"},
    )

    assert response.status_code == 422


def test_create_vehicle_without_kms_returns_422(client):
    response = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "first_registration_date": "2019-07-12"},
    )

    assert response.status_code == 200


def test_create_vehicle_with_negative_kms_returns_422(client):
    response = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": -39000, "first_registration_date": "2019-07-12"},
    )

    assert response.status_code == 422


def test_get_vehicle_returns_200(client):
    post_response = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": 39000, "first_registration_date": "2019-07-12"},
    )

    vehicle_dict = post_response.json()
    vehicle_id = vehicle_dict["id"]

    get_response = client.get(f"/vehicles/{vehicle_id}")

    assert get_response.json() == {
        "brand": "Dacia",
        "model": "Sandero",
        "mileage_kms": 39000,
        "first_registration_date": "2019-07-12",
        "id": vehicle_id,
        "maintenance_history": [],
    }


def test_get_vehicle_with_wrong_id_returns_422(client):
    vehicle_fake_id = "1234"

    get_response = client.get(f"/vehicles/{vehicle_fake_id}")

    assert get_response.status_code == 422


def test_get_vehicle_with_non_existing_id_returns_404(client):
    vehicle_fake_id = uuid4()

    get_response = client.get(f"/vehicles/{vehicle_fake_id}")
    assert get_response.status_code == 404


def test_get_vehicle_list(client):
    post_response_1 = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": 39000, "first_registration_date": "2019-07-12"},
    )

    post_response_2 = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Logan", "mileage_kms": 80_000, "first_registration_date": "2016-02-23"},
    )
    set_ids_from_post = {post_response_1.json()["id"], post_response_2.json()["id"]}
    get_response = client.get("/vehicles")
    vehicles_list = get_response.json()
    vehicles_ids_set = {v["id"] for v in vehicles_list}

    assert get_response.status_code == 200
    assert set_ids_from_post == vehicles_ids_set


def test_add_maintenance_to_vehicle(client):
    vehicle = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": 39000, "first_registration_date": "2019-07-12"},
    )
    vehicle_id = vehicle.json()["id"]

    maintenance_response = client.post(
        f"/vehicles/{vehicle_id}/maintenances",
        json={"maintenance_type": "annual_service", "maintenance_date": "2022-07-12", "mileage_kms": 38000},
    )

    assert maintenance_response.status_code == 201
    assert maintenance_response.json() == {
        "brand": "Dacia",
        "model": "Sandero",
        "mileage_kms": 39000,
        "first_registration_date": "2019-07-12",
        "id": vehicle_id,
        "maintenance_history": [
            {"maintenance_type": "annual_service", "maintenance_date": "2022-07-12", "mileage_kms": 38000}
        ],
    }


def test_add_maintenance_unknown_vehicle_returns_error(client):
    vehicle_id = uuid4()

    maintenance_response = client.post(
        f"/vehicles/{vehicle_id}/maintenances",
        json={"maintenance_type": "annual_service", "maintenance_date": "2022-07-12", "mileage_kms": 38000},
    )

    assert maintenance_response.status_code == 404


def test_maintenance_with_greater_kms_than_vehicle_returns_422(client):
    vehicle = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": 39000, "first_registration_date": "2019-07-12"},
    )
    vehicle_id = vehicle.json()["id"]

    maintenance_response = client.post(
        f"/vehicles/{vehicle_id}/maintenances",
        json={"maintenance_type": "annual_service", "maintenance_date": "2022-07-12", "mileage_kms": 44000},
    )

    assert maintenance_response.status_code == 422
    assert maintenance_response.json()["detail"] == "The maintenance kms must NOT be greater than the vehicle kms"


def test_maintenance_with_wrong_type_returns_422(client):
    vehicle = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": 39000, "first_registration_date": "2019-07-12"},
    )
    vehicle_id = vehicle.json()["id"]

    maintenance_response = client.post(
        f"/vehicles/{vehicle_id}/maintenances",
        json={"maintenance_type": "bodywork", "maintenance_date": "2022-07-12", "mileage_kms": 38000},
    )

    assert maintenance_response.status_code == 422


def test_modify_vehicle_mileage(client):
    vehicle = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": 39000, "first_registration_date": "2019-07-12"},
    )
    vehicle_id = vehicle.json()["id"]

    mileage_modification_response = client.patch(
        f"/vehicles/{vehicle_id}/mileage",
        json={"mileage_kms": 44000},
    )

    vehicle_modified = mileage_modification_response.json()

    assert mileage_modification_response.status_code == 200
    assert vehicle_modified["mileage_kms"] == 44000


def test_modify_mileage_on_unknown_vehicle_returns_error(client):
    vehicle_id = uuid4()

    mileage_modification_response = client.patch(
        f"/vehicles/{vehicle_id}/mileage",
        json={"mileage_kms": 44000},
    )

    assert mileage_modification_response.status_code == 404


def test_modify_mileage_with_lower_value_returns_error(client):
    vehicle = client.post(
        "/vehicles",
        json={"brand": "Dacia", "model": "Sandero", "mileage_kms": 39000, "first_registration_date": "2019-07-12"},
    )
    vehicle_id = vehicle.json()["id"]

    mileage_modification_response = client.patch(
        f"/vehicles/{vehicle_id}/mileage",
        json={"mileage_kms": 30000},
    )

    assert mileage_modification_response.status_code == 422


def test_get_vehicle_due_maintenances_is_empty(client):
    vehicle = client.post(
        "/vehicles",
        json={
            "brand": "Dacia",
            "model": "Sandero",
            "mileage_kms": 5000,
            "first_registration_date": "2026-01-01",
        },
    )
    vehicle_id = vehicle.json()["id"]

    due_maintenances_response = client.get(f"/vehicles/{vehicle_id}/due-maintenances")

    assert due_maintenances_response.status_code == 200
    assert due_maintenances_response.json() == []


def test_get_vehicle_due_maintenances_is_not_empty(client):
    vehicle = client.post(
        "/vehicles",
        json={
            "brand": "Dacia",
            "model": "Sandero",
            "mileage_kms": 5000,
            "first_registration_date": "2025-01-01",
        },
    )
    vehicle_id = vehicle.json()["id"]

    due_maintenances_response = client.get(f"/vehicles/{vehicle_id}/due-maintenances")

    assert due_maintenances_response.status_code == 200
    assert due_maintenances_response.json() == ["annual_service"]


def test_get_unknown_vehicle_due_maintenances_returns_error(client):
    vehicle_id = uuid4()

    due_maintenances_response = client.get(f"/vehicles/{vehicle_id}/due-maintenances")

    assert due_maintenances_response.status_code == 404


def test_delete_vehicle(client):
    vehicle = client.post(
        "/vehicles",
        json={
            "brand": "Dacia",
            "model": "Sandero",
            "mileage_kms": 5000,
            "first_registration_date": "2025-01-01",
        },
    )
    vehicle_id = vehicle.json()["id"]

    client.delete(f"/vehicles/{vehicle_id}")

    deleted_vehicle = client.get(f"/vehicles/{vehicle_id}")

    assert vehicle.status_code == 201
    assert deleted_vehicle.status_code == 404


def test_delete_wrong_id_vehicle(client):
    vehicle_id = uuid4()

    deleted_vehicle = client.delete(f"/vehicles/{vehicle_id}")

    assert deleted_vehicle.status_code == 404
