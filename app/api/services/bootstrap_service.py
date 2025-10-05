from typing import Any, Dict, Optional, Protocol

from ...config import settings
from ..repos.mysql_repo import MySQLRepository


def _is_dev() -> bool:
    return settings.ENV == "dev"


class IBootstrapProvider(Protocol):
    """Protocol for bootstrap data providers."""

    def get_cache(self) -> Dict[str, Any]:
        """Return cached bootstrap data."""
        ...


class FakeBootstrapProvider(IBootstrapProvider):

    def get_cache(self) -> Dict[str, Any]:
        if _is_dev():
            sample = {
                "version": 1,
                "refreshed_at": None,
                "dictionaries": {
                    "amenities": [
                        {"code": "wifi", "label": "Wi-Fi", "category": "connectivity"},
                        {
                            "code": "parking",
                            "label": "Parking",
                            "category": "transport",
                        },
                    ],
                    "bed_types": [
                        {"id": 1, "name": "Queen"},
                        {"id": 2, "name": "Twin"},
                    ],
                    "room_types": [{"code": "STD", "name": "Standard Room"}],
                    "star_ratings": [{"value": 3}, {"value": 4}],
                    "currencies": [{"code": "USD", "symbol": "$", "decimals": 2}],
                    "fee_types": [{"code": "cleaning_fee", "label": "Cleaning fee"}],
                    "house_rules": [{"code": "no_smoking", "label": "No smoking"}],
                    "rules": [{"code": "min_stay", "label": "Minimum stay"}],
                    "property_types": [
                        {
                            "id": 10,
                            "name": "Apartment",
                            "subtypes": [{"id": 11, "name": "Studio"}],
                        }
                    ],
                },
            }
            return sample
        else:
            return {"version": 0, "refreshed_at": None, "dictionaries": {}}


class BootstrapService:

    def __init__(self, provider: IBootstrapProvider, repo: MySQLRepository):
        self.provider = provider
        self.repo = repo

    def get(self, product_id: Optional[int] = None) -> Dict[str, Any]:
        cache = self.provider.get_cache()

        prefill = None
        if product_id is not None:
            prefill = self.repo.fetch_listing(product_id)

        return {
            "version": cache["version"],
            "refreshed_at": cache["refreshed_at"],
            "dictionaries": cache["dictionaries"],
            "prefill": prefill,
        }


class MySQLBootstrapProvider(IBootstrapProvider):

    def __init__(self, repo: MySQLRepository):
        self.repo = repo

    def get_cache(self) -> Dict[str, Any]:
        try:
            # Get data from all bootstrap tables
            property_types = self._get_property_types()
            currencies = self._get_currencies()
            bed_types = self._get_bed_types()
            facilities = self._get_facilities()
            amenities = self._get_amenities()
            fee_types = self._get_fee_types()
            house_rules = self._get_house_rules()
            languages = self._get_languages()
            countries = self._get_countries()
            sub_property_types = self._get_sub_property_types()

            return {
                "version": 1,
                "refreshed_at": None,
                "dictionaries": {
                    "property_types": property_types,
                    "currencies": currencies,
                    "bed_types": bed_types,
                    "facilities": facilities,
                    "amenities": amenities,
                    "fee_types": fee_types,
                    "house_rules": house_rules,
                    "languages": languages,
                    "countries": countries,
                    "sub_property_types": sub_property_types,
                },
            }
        except Exception:
            # Fallback to empty data if database fails
            return {"version": 0, "refreshed_at": None, "dictionaries": {}}

    def _get_property_types(self) -> list:
        result = self.repo.execute_query(
            "SELECT id, name FROM fc_property_types WHERE is_active = 1"
        )
        return [{"id": row["id"], "name": row["name"]} for row in result]

    def _get_currencies(self) -> list:
        result = self.repo.execute_query(
            "SELECT * FROM fc_currency WHERE status = 'Active'"
        )
        return [
            {
                "code": row["currency_type"],
                "symbol": row["currency_symbols"],
                "name": row["currency_name"],
            }
            for row in result
        ]

    def _get_bed_types(self) -> list:
        result = self.repo.execute_query(
            "SELECT * FROM fc_bed_types WHERE status = 'Active'"
        )
        return [{"id": row["id"], "name": row["name"]} for row in result]

    def _get_facilities(self) -> list:
        result = self.repo.execute_query(
            "SELECT * FROM fc_facilities WHERE is_active = 1"
        )
        return [
            {"id": row["id"], "name": row["name"], "group_id": row.get("group_id")}
            for row in result
        ]

    def _get_amenities(self) -> list:
        result = self.repo.execute_query(
            "SELECT * FROM fc_amenities WHERE is_active = 1"
        )
        return [
            {
                "id": row["amenity_id"],
                "name": row["name"],
                "group_id": row.get("group_id"),
            }
            for row in result
        ]

    def _get_fee_types(self) -> list:
        result = self.repo.execute_query(
            "SELECT * FROM fc_fee_types WHERE is_active = 1"
        )
        return [{"id": row["id"], "name": row["name"]} for row in result]

    def _get_house_rules(self) -> list:
        result = self.repo.execute_query("SELECT * FROM fc_house_rules")
        return [
            {"id": row["id"], "rules": row["rules"], "rules_en": row["rules_en"]}
            for row in result
        ]

    def _get_languages(self) -> list:
        result = self.repo.execute_query(
            "SELECT * FROM fc_languages WHERE status = 'Active'"
        )
        return [
            {"id": row["id"], "name": row["name"], "lang_code": row["lang_code"]}
            for row in result
        ]

    def _get_countries(self) -> list:
        result = self.repo.execute_query(
            "SELECT * FROM fc_country WHERE status = 'Active'"
        )
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "country_code": row["country_code"],
                "currency_type": row["currency_type"],
            }
            for row in result
        ]

    def _get_sub_property_types(self) -> list:
        result = self.repo.execute_query(
            "SELECT * FROM fc_sub_property_types WHERE status = 'Active'"
        )
        return [
            {
                "id": row["id"],
                "name": row["name"],
                "main_property_type_id": row["main_property_type_id"],
            }
            for row in result
        ]
