from datetime import date
from typing import Annotated
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException

from carnet_entretien.api.dependencies import get_todays_date, get_vehicle_repository
from carnet_entretien.api.schemas import MaintenanceSchema, VehicleCreate, VehicleMileageUpdate, VehicleResponse
from carnet_entretien.enums import MaintenanceType
from carnet_entretien.models import Maintenance, Vehicle
from carnet_entretien.plans import DEFAULT_MAINTENANCE_PLAN
from carnet_entretien.repositories.vehicle_repository import VehicleRepository

RepositoryDep = Annotated[VehicleRepository, Depends(get_vehicle_repository)]
TodayDep = Annotated[date, Depends(get_todays_date)]


def to_response(vehicle_id: UUID, vehicle: Vehicle) -> VehicleResponse:
    return VehicleResponse(
        id=vehicle_id,
        brand=vehicle.brand,
        model=vehicle.model,
        mileage_kms=vehicle.mileage_kms,
        first_registration_date=vehicle.first_registration_date,
        maintenance_history=[
            MaintenanceSchema(
                maintenance_type=m.maintenance_type, maintenance_date=m.maintenance_date, mileage_kms=m.mileage_kms
            )
            for m in vehicle.maintenance_history
        ],
    )


router = APIRouter(prefix="/vehicles", tags=["vehicles"])


@router.post("", status_code=201)
async def create_vehicle(data: VehicleCreate, today: TodayDep, repository: RepositoryDep) -> VehicleResponse:
    vehicle = Vehicle(**data.model_dump())
    try:
        vehicle.check_first_registration_date(vehicle.first_registration_date, today)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))
    vehicle_id = uuid4()
    repository.save(vehicle_id, vehicle)
    return to_response(vehicle_id, vehicle)


@router.get("/{vehicle_id}")
async def get_vehicle(vehicle_id: UUID, repository: RepositoryDep) -> VehicleResponse:
    vehicle = repository.get(vehicle_id)
    if vehicle is None:
        raise HTTPException(status_code=404, detail="vehicle not found")
    return to_response(vehicle_id, vehicle)


@router.get("")
async def get_all_vehicles(repository: RepositoryDep) -> list[VehicleResponse]:
    vehicles_list = []
    for vehicle_id, vehicle in repository.list_all():
        vehicles_list.append(to_response(vehicle_id, vehicle))

    return vehicles_list


@router.post("/{vehicle_id}/maintenances", status_code=201)
async def add_maintenance_to_vehicle(
    data: MaintenanceSchema, vehicle_id: UUID, today: TodayDep, repository: RepositoryDep
) -> VehicleResponse:
    vehicle = repository.get(vehicle_id)

    if vehicle is None:
        raise HTTPException(status_code=404, detail="vehicle not found")
    maintenance = Maintenance(**data.model_dump())

    try:
        vehicle.add_maintenance(maintenance, today)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))

    repository.save(vehicle_id, vehicle)
    return to_response(vehicle_id, vehicle)


@router.patch("/{vehicle_id}/mileage")
async def modify_vehicle_mileage(
    data: VehicleMileageUpdate, vehicle_id: UUID, repository: RepositoryDep
) -> VehicleResponse:
    vehicle = repository.get(vehicle_id)

    if vehicle is None:
        raise HTTPException(status_code=404, detail="vehicle not found")

    try:
        vehicle.modify_vehicle_mileage(data.mileage_kms)
    except ValueError as err:
        raise HTTPException(status_code=422, detail=str(err))

    repository.save(vehicle_id, vehicle)
    return to_response(vehicle_id, vehicle)


@router.get("/{vehicle_id}/due-maintenances")
async def get_vehicle_due_maintenances(
    vehicle_id: UUID, today: TodayDep, repository: RepositoryDep
) -> list[MaintenanceType]:
    vehicle = repository.get(vehicle_id)

    if vehicle is None:
        raise HTTPException(status_code=404, detail="vehicle not found")

    maintenances_due = vehicle.find_maintenance_to_do(DEFAULT_MAINTENANCE_PLAN, today)

    return maintenances_due


@router.delete("/{vehicle_id}", status_code=204)
async def delete_vehicle(vehicle_id: UUID, repository: RepositoryDep) -> None:
    deleted = repository.delete(vehicle_id)

    if not deleted:
        raise HTTPException(status_code=404, detail="vehicle not found")
