import logging
from typing import Any, Dict, List, Optional, Set

from fastapi import HTTPException

from app.constants import HTTPStatus

from .repos.mysql_repo import MySQLRepository

logger = logging.getLogger(__name__)


class BootstrapValidator:

    def __init__(self, repository: MySQLRepository):
        self.repo = repository
        self._cache = {}
        self._cache_ttl = 300  # 5 minutes cache

    def _get_cached_data(self, table: str) -> Optional[Set[int]]:
        if table in self._cache:
            return self._cache[table]
        return None

    def _cache_data(self, table: str, data: Set[int]):
        self._cache[table] = data

    def _get_valid_ids(self, table: str, id_column: str = "id") -> Set[int]:
        cached = self._get_cached_data(table)
        if cached is not None:
            return cached

        try:
            query = f"SELECT {id_column} FROM {table} WHERE status = 'Active'"
            result = self.repo.execute_query(query)
            valid_ids = {row[id_column] for row in result}
            self._cache_data(table, valid_ids)
            return valid_ids
        except Exception as e:
            logger.error(f"Error fetching valid IDs from {table}: {e}")
            return set()

    def validate_property_types(
        self, main_type_id: str, sub_type_id: str = None, child_sub_type_id: str = None
    ) -> bool:
        try:
            valid_main_types = self._get_valid_ids("fc_main_property_types")

            # Validate main property type
            if int(main_type_id) not in valid_main_types:
                raise HTTPException(
                    status_code=HTTPStatus.BAD_REQUEST,
                    detail=f"Invalid main_property_type_id: {main_type_id}. Valid IDs: {sorted(valid_main_types)}",
                )

            # TODO: Add sub_type and child_sub_type validation when we have those tables
            # For now, we'll just validate the main type

            return True
        except ValueError:
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail=f"Invalid property type ID format: {main_type_id}",
            )

    def validate_bed_types(self, bed_type_ids: List[str]) -> bool:
        try:
            valid_bed_types = self._get_valid_ids("fc_bed_types")

            invalid_ids = []
            for bed_id in bed_type_ids:
                if int(bed_id) not in valid_bed_types:
                    invalid_ids.append(bed_id)

            if invalid_ids:
                raise HTTPException(
                    status_code=HTTPStatus.BAD_REQUEST,
                    detail=f"Invalid bed_type_ids: {invalid_ids}. Valid IDs: {sorted(valid_bed_types)}",
                )

            return True
        except ValueError as e:
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail=f"Invalid bed type ID format: {e}",
            )

    def validate_amenities(self, amenity_ids: List[str]) -> bool:
        try:
            valid_amenities = self._get_valid_ids("fc_list_values")

            invalid_ids = []
            for amenity_id in amenity_ids:
                if int(amenity_id) not in valid_amenities:
                    invalid_ids.append(amenity_id)

            if invalid_ids:
                raise HTTPException(
                    status_code=HTTPStatus.BAD_REQUEST,
                    detail=f"Invalid amenity_ids: {invalid_ids}. Valid IDs: {sorted(valid_amenities)}",
                )

            return True
        except ValueError as e:
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail=f"Invalid amenity ID format: {e}",
            )

    def validate_facilities(self, facility_ids: List[str]) -> bool:
        # For now, we'll use the same validation as amenities since they're in fc_list_values
        # In a real system, there might be a separate facilities table
        return self.validate_amenities(facility_ids)

    def validate_fee_types(self, fee_type_ids: List[int]) -> bool:
        # For now, we'll use a hardcoded list since we don't have a fee_types table
        # In production, this should come from a database table
        valid_fee_types = {1, 2, 3, 4, 5}  # Per Night, One Time, Per Guest, etc.

        invalid_ids = []
        for fee_id in fee_type_ids:
            if fee_id not in valid_fee_types:
                invalid_ids.append(fee_id)

        if invalid_ids:
            raise HTTPException(
                status_code=HTTPStatus.BAD_REQUEST,
                detail=f"Invalid fee_type_ids: {invalid_ids}. Valid IDs: {sorted(valid_fee_types)}",
            )

        return True

    def validate_room_types(self, room_type_data: List[Dict[str, Any]]) -> bool:
        for room in room_type_data:
            if "bed_type_ids" in room:
                bed_type_ids = [str(bed["bed_type_id"]) for bed in room["bed_type_ids"]]
                self.validate_bed_types(bed_type_ids)

        return True

    def validate_facilities_with_fees(self, facilities_data: Dict[str, Any]) -> bool:
        # Validate facility IDs
        if "facilities" in facilities_data:
            self.validate_facilities(facilities_data["facilities"])

        # Validate extra fees
        if "extra_fee" in facilities_data:
            fee_type_ids = [fee["fee_type_id"] for fee in facilities_data["extra_fee"]]
            self.validate_fee_types(fee_type_ids)

        # Note: another_facilities validation removed - feature not implemented

        return True

    def validate_amenities_with_units(self, amenities_data: Dict[str, Any]) -> bool:
        if "units" in amenities_data:
            for unit in amenities_data["units"]:
                if "amenities" in unit:
                    self.validate_amenities(unit["amenities"])

        return True


# Global validator instance
bootstrap_validator = None


def get_bootstrap_validator() -> BootstrapValidator:
    global bootstrap_validator
    if bootstrap_validator is None:
        # We'll need to inject the repository here
        # For now, we'll create it when needed
        from .repos.mysql_repo import MySQLRepository

        bootstrap_validator = BootstrapValidator(MySQLRepository())
    return bootstrap_validator
