import os
import sys
import time
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient

from app.main import app

# Add the parent directory to the path so we can import app
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


# Test configuration
TEST_API_KEY = os.environ.get("X_API_KEY", "")


@pytest.fixture
def mock_connection():
    mock_conn = AsyncMock()

    mock_cursor = AsyncMock()
    mock_cursor.__aenter__ = AsyncMock(return_value=mock_cursor)
    mock_cursor.__aexit__ = AsyncMock(return_value=None)

    mock_cursor.execute = AsyncMock()
    mock_cursor.fetchone = AsyncMock()
    mock_cursor.callproc = AsyncMock()

    mock_conn.cursor.return_value = mock_cursor

    mock_conn.close = AsyncMock()

    return mock_conn


@pytest.fixture
def mock_cache_data():
    return {
        "version": "v1",
        "refreshed_at": "2024-01-01T00:00:00",
        "data": {
            "fc_bed_types": {"1": "King Size", "2": "Queen Size"},
            "fc_room_types": {"1": "Single", "2": "Double"},
            "fc_property_types": {"1": "Apartment", "2": "House"},
            "fc_sub_property_types": {},
            "fc_child_sub_property_types": {},
            "fc_property_type_relation": {},
            "fc_currency": {"1": {"code": "USD", "symbol": "$", "name": "US Dollar"}},
            "fc_country_currency": {},
            "fc_house_rules": {},
            "fc_amenity_data": {},
            "fc_amenities_groups": {},
            "fc_amenities_categories": {},
            "fc_languages": {},
            "fc_country": {},
            "fc_fee_types": {},
        },
    }


@pytest.fixture
def sample_property_data():
    return {
        "title": "Test Property",
        "description": "This is a test property description with sufficient length",
    }


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture(autouse=True)
def verify_database_config():
    """Verify database configuration."""
    from app.config import settings

    # Tests should use real database (lyp_test_db) to test actual functionality
    assert not settings.USE_FAKE_REPO, "Tests should use real database, not fake repo"

    print(
        f"✅ Using database: {settings.MYSQL_DB_HOST}:{settings.MYSQL_DB_PORT}/{settings.MYSQL_DB_NAME} (env: {settings.DB_ENV})"
    )


@pytest.fixture
def auth_headers():
    return {"x-api-key": TEST_API_KEY, "Content-Type": "application/json"}


@pytest.fixture
def unique_idempotency_key():
    return f"test-{int(time.time() * 1000)}"


@pytest.fixture
def valid_property_type_data():
    return {
        "type": "hotel",
        "main_property_type_id": "2",
        "sub_property_type_id": "1",
        "child_sub_property_type_id": "",
        "room_type": [
            {
                "name": "Deluxe Room",
                "number_of_rooms": 2,
                "capacity": {"adults": 3, "child": 1, "infants": 0},
                "floor_area": {"size": 25, "unit": "m²"},
            }
        ],
        "star_rating": 4,
    }


@pytest.fixture
def valid_bed_types_data():
    return {
        "type": "hotel",
        "product_id": 1,
        "units": [
            {
                "id": "1",
                "bed_type_ids": [
                    {"bed_type_id": "1", "bed_type_count": 1},
                    {"bed_type_id": "2", "bed_type_count": 1},
                ],
                "bedrooms_count": 2,
                "bathrooms_count": 1,
                "bathrooms_shared": "No",
                "another_beds": [],
            }
        ],
    }


@pytest.fixture
def valid_location_data():
    return {
        "product_id": 1,
        "type": "hotel",
        "country": "United States",
        "state": "California",
        "city": "San Francisco",
        "address1": "123 Market Street",
        "address2": "Suite 100",
        "zip": "94105",
        "lat": 37.7749,
        "long": -122.4194,
        "phone": "+1-555-123-4567",
        "email": "contact@hotel.com",
        "directions": "Near Union Square",
    }


@pytest.fixture
def valid_facilities_data():
    return {
        "type": "hotel",
        "product_id": 1,
        "facilities": ["1", "2", "3"],
        "currency": "USD",
        "extra_fee": [
            {"unit_id": -1, "facility_id": 1, "fee_type_id": 1, "amount": 10.0}
        ],
    }


@pytest.fixture
def valid_amenities_data():
    return {
        "type": "hotel",
        "product_id": 1,
        "units": [
            {"unit_id": "1", "amenities": ["1", "2", "3"], "another_amenities": []}
        ],
    }


@pytest.fixture
def valid_rules_data():
    return {
        "type": "hotel",
        "product_id": 1,
        "checkin_time": "15",
        "checkout_time": "11",
        "minimum_stay": 1,
        "maximum_stay": 30,
        "instant_listing": "yes",
        "booking_required_to_msg": False,
        "policy": {"cancellation_policy": "Flexible"},
        "rules": {"house_rules": ["1", "2"], "name": []},
        "required_info_fields": ["5"],
        "specific_stay": [],
    }


@pytest.fixture
def valid_pricing_data():
    return {
        "type": "hotel",
        "product_id": 1,
        "units": [
            {
                "unit_id": "1",
                "base_price": 150.0,
                "currency": "USD",
                "weekly_discount": 5,
                "monthly_discount": 10,
                "extra_guest_charges": 25.0,
                "cleaning_fee": 15.0,
                "security_deposit": 100.0,
                "damage_protection_fee": 50.0,
                "damage_protection_covers": 5.0,
                "after_guests": 2,
                "payment_rule": "Full prepayment",
            }
        ],
    }


@pytest.fixture
def valid_availability_data():
    return {
        "type": "hotel",
        "product_id": 1,
        "units": [
            {
                "id": "1",
                "settings": {
                    "availability": 30,
                    "preparation_time": 2,
                    "advance_notice": 1,
                },
                "availability": [
                    {
                        "date_start": "2025-01-01",
                        "date_end": "2025-01-31",
                        "price": "150.0",
                        "status": "available",
                        "quantity": "",
                    }
                ],
            }
        ],
    }


@pytest.fixture
def valid_description_data():
    return {
        "type": "hotel",
        "product_id": 1,
        "product_title": "Luxury Hotel in Downtown",
        "description": "<p>Beautiful hotel with modern amenities and excellent service.</p>",
    }
