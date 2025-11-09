import os
import sys
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from main import app

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "app"))


client = TestClient(app)


class TestRootEndpoint:

    def test_root_endpoint(self):
        response = client.get("/")
        assert response.status_code == 200
        data = response.json()
        assert data["message"] == "CuddlyNest LYP API is running"
        assert data["version"] == "2.0.0"


class TestHealthEndpoint:

    def test_health_endpoint(self):
        response = client.get("/health")
        assert response.status_code == 200

        data = response.json()
        assert data["status"] == "healthy"
        assert all(key in data for key in ["service", "version", "environment"])


class TestPropertiesEndpoint:

    def test_create_property_success(self):
        property_data = {
            "section": "property_types",
            "payload": {
                "type": "hotel",
                "main_property_type_id": "2",
                "room_type": [
                    {
                        "name": "Deluxe Room",
                        "number_of_rooms": 2,
                        "capacity": {"adults": 2, "child": 1, "infants": 0},
                        "floor_area": {"size": 25, "unit": "m²"},
                    }
                ],
                "star_rating": 4,
            },
        }

        import time

        headers = {
            "x-api-key": os.environ.get("X_API_KEY", ""),
            "Idempotency-Key": f"test-main-{int(time.time() * 1000)}",
        }

        response = client.post("/v1/properties", json=property_data, headers=headers)
        assert response.status_code == 200

        data = response.json()
        assert data["statusCode"] == 200
        assert data["message"] == "Data saved."
        assert "product_id" in data["data"]

    def test_create_property_validation_errors(self):
        import time

        headers = {
            "x-api-key": os.environ.get("X_API_KEY", ""),
            "Idempotency-Key": f"test-validation-{int(time.time() * 1000)}",
        }

        # Test missing section
        response = client.post("/v1/properties", json={"payload": {}}, headers=headers)
        assert response.status_code == 400

        # Test missing payload
        response = client.post(
            "/v1/properties", json={"section": "property_types"}, headers=headers
        )
        assert response.status_code == 400


class TestBootstrapEndpoints:

    def test_get_bootstrap_data_success(self):
        headers = {"x-api-key": os.environ.get("X_API_KEY", "")}

        response = client.get("/property_bootstrap", headers=headers)
        assert response.status_code == 200

        data = response.json()

        # Test response structure
        assert "statusCode" in data
        assert "message" in data
        assert "version" in data
        assert "refreshed_at" in data
        assert "data" in data

        # Test data structure
        bootstrap_data = data["data"]
        assert "currencies" in bootstrap_data
        assert "property_types" in bootstrap_data
        assert "bed_types" in bootstrap_data
        assert "facilities" in bootstrap_data
        assert "amenities" in bootstrap_data
        assert "languages" in bootstrap_data
        assert "countries" in bootstrap_data
        assert "pricing" in bootstrap_data
        assert "availability" in bootstrap_data
        assert "location" in bootstrap_data
        assert "product_image_types" in bootstrap_data
        assert "room_image_types" in bootstrap_data

        # Test property_types structure
        property_types = bootstrap_data["property_types"]
        assert "types" in property_types

        # Test property_rules structure (separate from property_types)
        property_rules = bootstrap_data["property_rules"]
        assert "checkin_time" in property_rules
        assert "checkout_time" in property_rules
        assert "minimum_stay" in property_rules
        assert "maximum_stay" in property_rules
        assert "is_instant_listing" in property_rules
        assert "required_info_fields" in property_rules
        assert "house_rules" in property_rules
        assert "cancellation_policies" in property_rules

        # Test pricing structure
        pricing = bootstrap_data["pricing"]
        assert len(pricing) > 0
        price_item = pricing[0]
        assert "currency" in price_item
        assert "base_price" in price_item
        assert "weekly_discount" in price_item
        assert "monthly_discount" in price_item
        assert "pre_payment_rule" in price_item
        assert "security_deposit" in price_item
        assert "cleaning_fee" in price_item

    def test_bootstrap_endpoint_without_api_key(self):
        """Test bootstrap endpoint without API key should still work."""
        response = client.get("/property_bootstrap")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "statusCode" in data

    def test_bootstrap_endpoint_data_types(self):
        """Test bootstrap endpoint data types and structure."""
        headers = {"x-api-key": os.environ.get("X_API_KEY", "")}
        response = client.get("/property_bootstrap", headers=headers)
        assert response.status_code == 200
        data = response.json()

        bootstrap_data = data["data"]

        # Test that arrays are actually arrays
        assert isinstance(bootstrap_data["currencies"], list)
        assert isinstance(bootstrap_data["bed_types"], list)
        assert isinstance(bootstrap_data["facilities"], list)
        assert isinstance(bootstrap_data["amenities"], list)
        assert isinstance(bootstrap_data["languages"], list)
        assert isinstance(bootstrap_data["countries"], list)
        assert isinstance(bootstrap_data["pricing"], list)
        assert isinstance(bootstrap_data["availability"], list)
        assert isinstance(bootstrap_data["product_image_types"], list)
        assert isinstance(bootstrap_data["room_image_types"], list)

        # Test that objects are actually objects
        assert isinstance(bootstrap_data["property_types"], dict)
        assert isinstance(bootstrap_data["location"], dict)
        assert isinstance(bootstrap_data["description"], dict)

        # Test property_types nested structure
        property_types = bootstrap_data["property_types"]
        assert isinstance(property_types["types"], list)

        # Test property_rules nested structure
        property_rules = bootstrap_data["property_rules"]
        assert isinstance(property_rules["required_info_fields"], list)
        assert isinstance(property_rules["house_rules"], list)
        assert isinstance(property_rules["cancellation_policies"], list)
        assert isinstance(property_rules["booking_required_to_msg"], list)

        # Test pricing structure
        pricing = bootstrap_data["pricing"]
        assert len(pricing) > 0
        price_item = pricing[0]
        assert isinstance(price_item["base_price"], (int, float))
        assert isinstance(price_item["weekly_discount"], (int, float))
        assert isinstance(price_item["monthly_discount"], (int, float))
        assert isinstance(price_item["pre_payment_rule"], (int, float))
        assert isinstance(price_item["security_deposit"], (int, float))
        assert isinstance(price_item["cleaning_fee"], (int, float))


class TestAPIStructure:

    def test_api_documentation_endpoints(self):
        response = client.get("/openapi.json")
        assert response.status_code == 200

        schema = response.json()
        paths = schema.get("paths", {})

        expected_endpoints = [
            "/",
            "/health",
            "/v1/properties",
            "/property_bootstrap",
            "/metrics",
        ]
        for endpoint in expected_endpoints:
            assert endpoint in paths

    def test_cors_headers(self):
        response = client.options("/")
        assert response.status_code in [200, 405]


if __name__ == "__main__":
    pytest.main([__file__])
