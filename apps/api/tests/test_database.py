import pytest
from racemind_schemas import DriverCreate
from sqlalchemy.exc import IntegrityError

from src.repositories.core import driver_repo


def test_create_driver(db_session):
    driver_in = DriverCreate(
        code="VER",
        first_name="Max",
        last_name="Verstappen",
        source="openf1",
        source_id="max_verstappen"
    )
    driver = driver_repo.create(db_session, obj_in=driver_in)
    assert driver.id is not None
    assert driver.code == "VER"
    assert driver.data_quality_status.value == "UNVERIFIED"

def test_unique_driver_constraint(db_session):
    driver_in = DriverCreate(
        code="HAM",
        first_name="Lewis",
        last_name="Hamilton",
        source="openf1"
    )
    driver_repo.create(db_session, obj_in=driver_in)
    
    # Attempting to create the exact same driver should raise IntegrityError
    # due to uq_driver_code_name constraint
    driver_in_duplicate = DriverCreate(
        code="HAM",
        first_name="Lewis",
        last_name="Hamilton",
        source="another_source"
    )
    
    with pytest.raises(IntegrityError):
        driver_repo.create(db_session, obj_in=driver_in_duplicate)
