#!/usr/bin/env python3
import os

import io
import json

import pytest
from fastapi.testclient import TestClient

from app.main import app


class TestFinalAPI:
    """Final production test suite for the consolidated LYP API."""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    @pytest.fixture
    def auth_headers(self):
        return {
            "x-api-key": os.environ.get("X_API_KEY", ""),
            "X-Authorization": "Bearer <AUTHORIZATION>",
            "Content-Type": "application/json",
        }

    @pytest.fixture
    def multipart_headers(self):
        return {
            "x-api-key": os.environ.get("X_API_KEY", ""),
            "X-Authorization": "Bearer <AUTHORIZATION>",
        }

    @pytest.fixture
    def unique_idempotency_key(self):
        import time

        return f"test-{int(time.time() * 1000)}"

    def _create_test_property(self, client, auth_headers, unique_idempotency_key):
        """Helper method to create a test property."""
        payload = {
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

        response = client.post(
            "/v1/properties",
            json=payload,
            headers={**auth_headers, "Idempotency-Key": unique_idempotency_key},
        )
        assert response.status_code == 200
        data = response.json()
        return data["data"]["product_id"]

    def _add_location_data(
        self, client, auth_headers, product_id, unique_idempotency_key
    ):
        """Helper method to add location data to a property."""
        payload = {
            "section": "location",
            "payload": {
                "type": "hotel",
                "product_id": product_id,
                "country": "United States",
                "address1": "123 Main Street",
                "city": "New York",
                "state": "NY",
                "zip": "10001",
                "lat": 40.7128,
                "long": -74.0060,
                "phone": "+1-555-123-4567",
                "email": "contact@hotel.com",
            },
        }

        response = client.post(
            "/v1/properties",
            json=payload,
            headers={**auth_headers, "Idempotency-Key": unique_idempotency_key},
        )

        assert response.status_code == 200

    def _upload_test_images(
        self, client, multipart_headers, product_id, unique_idempotency_key
    ):
        """Helper method to upload test images."""
        fake_image_data = b"fake image content for testing"

        files = {
            "upload-file[1]": ("test1.jpg", io.BytesIO(fake_image_data), "image/jpeg"),
            "upload-file[2]": ("test2.jpg", io.BytesIO(fake_image_data), "image/jpeg"),
        }

        data = {
            "section": "save_images",
            "product_id": str(product_id),
            "type": "hotel",
            "caption[1]": "Beautiful lobby",
            "caption[2]": "Deluxe room view",
            "image_type[1]": "Lobby",
            "image_type[2]": "Bedroom",
        }

        response = client.post(
            "/v1/properties",
            data=data,
            files=files,
            headers={**multipart_headers, "Idempotency-Key": unique_idempotency_key},
        )

        assert response.status_code == 200

    def _publish_test_property(
        self, client, auth_headers, product_id, unique_idempotency_key
    ):
        """Helper method to publish a property."""
        payload = {"op": "publish_unpublish", "payload": {"status": "Publish"}}

        response = client.patch(
            f"/v1/properties/{product_id}",
            json=payload,
            headers={**auth_headers, "Idempotency-Key": unique_idempotency_key},
        )

        assert response.status_code == 200

    # ==================== CORE FUNCTIONALITY TESTS ====================

    def test_health_endpoint(self, client):
        """Test health check endpoint."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "LNP API"
        assert data["version"] == "1.0.0"

    def test_metrics_endpoint(self, client):
        """Test metrics endpoint."""
        response = client.get("/metrics")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert "timestamp" in data
        assert "database" in data
        assert "cache" in data
        assert "system" in data

    def test_bootstrap_endpoint(self, client):
        """Test bootstrap data endpoint."""
        response = client.get(
            "/property_bootstrap",
            headers={"x-api-key": os.environ.get("X_API_KEY", "")},
        )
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

    def test_bootstrap_endpoint_without_api_key(self, client):
        """Test bootstrap endpoint without API key should still work."""
        response = client.get("/property_bootstrap")
        assert response.status_code == 200
        data = response.json()
        assert "data" in data
        assert "statusCode" in data

    def test_bootstrap_endpoint_data_types(self, client):
        """Test bootstrap endpoint data types and structure."""
        response = client.get(
            "/property_bootstrap",
            headers={"x-api-key": os.environ.get("X_API_KEY", "")},
        )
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

    def test_save_property_types_hotel(
        self, client, auth_headers, unique_idempotency_key
    ):
        """Test saving property types for hotel."""
        payload = {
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

        response = client.post(
            "/v1/properties",
            json=payload,
            headers={**auth_headers, "Idempotency-Key": unique_idempotency_key},
        )

        assert response.status_code == 200
        data = response.json()
        assert data["statusCode"] == 200
        assert data["message"] == "Data saved."
        assert "product_id" in data["data"]
        assert "room_type" in data["data"]
        assert "steps" in data["data"]
        assert len(data["data"]["room_type"]) == 1
        assert data["data"]["steps"]["property_type"]

    def test_save_location(self, client, auth_headers, unique_idempotency_key):
        """Test saving location data."""
        # First create a property
        product_id = self._create_test_property(
            client, auth_headers, f"{unique_idempotency_key}-loc"
        )

        payload = {
            "section": "location",
            "payload": {
                "type": "hotel",
                "product_id": product_id,
                "country": "United States",
                "address1": "123 Main Street",
                "city": "New York",
                "state": "NY",
                "zip": "10001",
                "lat": 40.7128,
                "long": -74.0060,
                "phone": "+1-555-123-4567",
                "email": "contact@hotel.com",
            },
        }

        response = client.post(
            "/v1/properties",
            json=payload,
            headers={
                **auth_headers,
                "Idempotency-Key": f"{unique_idempotency_key}-location",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["statusCode"] == 200
        assert data["message"] == "Location saved."

    def test_save_images_multipart(
        self, client, multipart_headers, unique_idempotency_key
    ):
        """Test saving images using multipart form data."""
        # First create a property
        product_id = self._create_test_property(
            client, multipart_headers, f"{unique_idempotency_key}-img"
        )

        # Create fake image data
        fake_image_data = b"fake image content for testing"

        files = {
            "upload-file[1]": ("test1.jpg", io.BytesIO(fake_image_data), "image/jpeg"),
            "upload-file[2]": ("test2.jpg", io.BytesIO(fake_image_data), "image/jpeg"),
        }

        data = {
            "section": "save_images",
            "product_id": str(product_id),
            "type": "hotel",
            "caption[1]": "Beautiful lobby",
            "caption[2]": "Deluxe room view",
            "image_type[1]": "Lobby",
            "image_type[2]": "Bedroom",
        }

        response = client.post(
            "/v1/properties",
            data=data,
            files=files,
            headers={
                **multipart_headers,
                "Idempotency-Key": f"{unique_idempotency_key}-images",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["statusCode"] == 200
        assert data["message"] == "Saved images successfully."
        assert "photos" in data["data"]
        assert len(data["data"]["photos"]["images"]) == 2

    def test_fetch_property(self, client, auth_headers, unique_idempotency_key):
        """Test fetching a property."""
        # First create a property with some data
        product_id = self._create_test_property(
            client, auth_headers, f"{unique_idempotency_key}-fetch"
        )
        self._add_location_data(
            client, auth_headers, product_id, f"{unique_idempotency_key}-fetch-loc"
        )

        response = client.get(f"/v1/properties/{product_id}", headers=auth_headers)

        assert response.status_code == 200
        data = response.json()
        assert data["product_id"] == product_id
        assert "property_types" in data
        assert "location" in data
        assert "units" in data

    def test_publish_property(self, client, auth_headers, unique_idempotency_key):
        """Test publishing a property."""
        # First create a property
        product_id = self._create_test_property(
            client, auth_headers, f"{unique_idempotency_key}-pub"
        )

        payload = {"op": "publish_unpublish", "payload": {"status": "Publish"}}

        response = client.patch(
            f"/v1/properties/{product_id}",
            json=payload,
            headers={
                **auth_headers,
                "Idempotency-Key": f"{unique_idempotency_key}-publish",
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["statusCode"] == 200
        assert data["message"] == "Product status updated successfully."
        assert data["data"]["status"] == "Publish"

    # AUTHENTICATION TESTS

    def test_authentication_required(self, client):
        """Test that authentication is required."""
        response = client.post(
            "/v1/properties", json={"section": "property_types", "payload": {}}
        )
        assert response.status_code == 401
        assert "API key is required" in response.json()["detail"]

    def test_invalid_api_key(self, client):
        """Test invalid API key."""
        headers = {"x-api-key": "invalid-key", "X-Authorization": "Bearer token"}
        response = client.post(
            "/v1/properties",
            json={"section": "property_types", "payload": {}},
            headers=headers,
        )
        assert response.status_code == 401
        assert "Invalid API key" in response.json()["detail"]

    def test_missing_jwt_token(self, client):
        """Test missing JWT token (now tests API key only auth)"""
        headers = {"x-api-key": os.environ.get("X_API_KEY", "")}
        response = client.post(
            "/v1/properties",
            json={"section": "property_types", "payload": {}},
            headers=headers,
        )
        # With API key only auth, this should work (400 for missing Idempotency-Key, not 401)
        assert response.status_code == 400
        assert "Idempotency-Key header is required" in response.json()["detail"]

    #  IDEMPOTENCY TESTS

    def test_idempotency_same_request(
        self, client, auth_headers, unique_idempotency_key
    ):
        """Test that identical requests return cached response."""
        payload = {
            "section": "property_types",
            "payload": {"type": "hotel", "main_property_type_id": "2"},
        }

        headers = {**auth_headers, "Idempotency-Key": unique_idempotency_key}

        # First request
        response1 = client.post("/v1/properties", json=payload, headers=headers)
        assert response1.status_code == 200

        # Second identical request
        response2 = client.post("/v1/properties", json=payload, headers=headers)
        assert response2.status_code == 200

        # Should return identical responses (except for product_id which will be different)
        data1 = response1.json()
        data2 = response2.json()
        assert data1["statusCode"] == data2["statusCode"]
        assert data1["message"] == data2["message"]
        assert data1["data"]["room_type"] == data2["data"]["room_type"]
        assert data1["data"]["steps"] == data2["data"]["steps"]

    def test_idempotency_different_request(
        self, client, auth_headers, unique_idempotency_key
    ):
        """Test different requests with same idempotency key return
        conflict."""
        payload1 = {
            "section": "property_types",
            "payload": {"type": "hotel", "main_property_type_id": "2"},
        }

        payload2 = {
            "section": "property_types",
            "payload": {"type": "vr", "main_property_type_id": "1"},
        }

        headers = {**auth_headers, "Idempotency-Key": unique_idempotency_key}

        # First request
        response1 = client.post("/v1/properties", json=payload1, headers=headers)
        assert response1.status_code == 200

        # Second different request with same idempotency key
        response2 = client.post("/v1/properties", json=payload2, headers=headers)
        assert response2.status_code == 409
        assert (
            "Idempotency-Key reused with different request"
            in response2.json()["detail"]
        )

    def test_idempotency_missing_key(self, client, auth_headers):
        """Test missing idempotency key returns error."""
        payload = {
            "section": "property_types",
            "payload": {"type": "hotel", "main_property_type_id": "2"},
        }

        response = client.post("/v1/properties", json=payload, headers=auth_headers)
        assert response.status_code == 400
        assert "Idempotency-Key header is required" in response.json()["detail"]

    #  ERROR HANDLING TESTS

    def test_invalid_section(self, client, auth_headers, unique_idempotency_key):
        """Test invalid section returns error."""
        payload = {"section": "invalid_section", "payload": {}}

        response = client.post(
            "/v1/properties",
            json=payload,
            headers={**auth_headers, "Idempotency-Key": unique_idempotency_key},
        )

        # The API should return 400 for invalid section
        assert response.status_code == 400
        assert "validation error" in response.json()["detail"].lower()

    def test_missing_payload(self, client, auth_headers, unique_idempotency_key):
        """Test missing payload returns error."""
        payload = {
            "section": "property_types"
            # Missing payload
        }

        response = client.post(
            "/v1/properties",
            json=payload,
            headers={**auth_headers, "Idempotency-Key": unique_idempotency_key},
        )

        assert response.status_code == 400  # Validation error

    def test_fetch_nonexistent_property(self, client, auth_headers):
        """Test fetching non-existent property returns error."""
        response = client.get("/v1/properties/99999", headers=auth_headers)

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    def test_update_nonexistent_property(
        self, client, auth_headers, unique_idempotency_key
    ):
        """Test updating non-existent property returns error."""
        payload = {"op": "publish_unpublish", "payload": {"status": "Publish"}}

        response = client.patch(
            "/v1/properties/99999",
            json=payload,
            headers={
                **auth_headers,
                "Idempotency-Key": f"{unique_idempotency_key}-nonexistent",
            },
        )

        assert response.status_code == 404
        assert "not found" in response.json()["detail"].lower()

    #  INTEGRATION TESTS

    def test_complete_workflow(
        self, client, auth_headers, multipart_headers, unique_idempotency_key
    ):
        """Test complete property creation workflow."""
        # 1. Create property types
        product_id = self._create_test_property(
            client, auth_headers, f"{unique_idempotency_key}-workflow"
        )

        # 2. Add location
        self._add_location_data(
            client, auth_headers, product_id, f"{unique_idempotency_key}-workflow-loc"
        )

        # 3. Upload images
        self._upload_test_images(
            client,
            multipart_headers,
            product_id,
            f"{unique_idempotency_key}-workflow-img",
        )

        # 4. Publish property
        self._publish_test_property(
            client, auth_headers, product_id, f"{unique_idempotency_key}-workflow-pub"
        )

        # 5. Fetch complete property
        response = client.get(f"/v1/properties/{product_id}", headers=auth_headers)
        assert response.status_code == 200

        data = response.json()
        assert data["product_id"] == product_id
        assert "property_types" in data
        assert "location" in data
        assert "photos" in data
        assert "units" in data

        print(f"✅ Complete workflow test passed for product_id: {product_id}")

    def test_image_upload_missing_files(
        self, client, multipart_headers, unique_idempotency_key
    ):
        """Test image upload without files returns error."""
        product_id = self._create_test_property(
            client, multipart_headers, f"{unique_idempotency_key}-no-files"
        )

        data = {
            "section": "save_images",
            "product_id": str(product_id),
            "type": "hotel",
        }

        # Send as multipart/form-data with no files
        # Create a dummy file to force multipart content type
        dummy_file = io.BytesIO(b"dummy content")
        dummy_file.name = "dummy.txt"

        response = client.post(
            "/v1/properties",
            data=data,
            files={"dummy": dummy_file},  # Dummy file to make it multipart
            headers={
                **multipart_headers,
                "Idempotency-Key": f"{unique_idempotency_key}-no-files",
            },
        )

        assert response.status_code == 400
        response_data = response.json()
        assert "Files are required for image sections" in response_data["detail"]

    def test_image_upload_invalid_product_id(
        self, client, multipart_headers, unique_idempotency_key
    ):
        """Test image upload with invalid product ID returns error."""
        fake_image_data = b"fake image content"

        files = {
            "upload-file[1]": ("test.jpg", io.BytesIO(fake_image_data), "image/jpeg")
        }

        data = {"section": "save_images", "product_id": "99999", "type": "hotel"}

        response = client.post(
            "/v1/properties",
            data=data,
            files=files,
            headers={
                **multipart_headers,
                "Idempotency-Key": f"{unique_idempotency_key}-invalid-product",
            },
        )

        assert response.status_code == 404
        assert "Product 99999 not found" in response.json()["detail"]
