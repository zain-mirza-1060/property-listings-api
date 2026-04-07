# CuddlyNest LYP API Documentation

## Overview

The CuddlyNest LYP (List Your Property) API is a comprehensive property listing management system that supports the full lifecycle of property data management, from initial creation to publishing. The API provides 4 core endpoints: bootstrap, save, update, and fetch.

**Base URL:** `http://localhost:8000` (local) / `https://api.cuddlynest.com` (production)

## Authentication

All API endpoints require authentication via API key in the `x-api-key` header.

```http
x-api-key: QfTjWnZr4u7x!A%D*G-KaNdRgUkXp2s5
```

## Idempotency

All write operations (POST, PATCH) require an `Idempotency-Key` header to ensure safe retries and prevent duplicate operations.

```http
Idempotency-Key: unique-request-id-12345
```

---

## 1. Bootstrap Data API

### GET `/property_bootstrap`

Retrieves configuration and dictionary data required for property listing forms. This endpoint uses cached data from the `lnp_bootstrap_cache` table for optimal performance.

**Headers:**
- `x-api-key` (required)

**Response:**
```json
{
  "statusCode": 200,
  "message": "Bootstrap data.",
  "version": "v1",
  "refreshed_at": "2025-09-10T11:33:28",
  "data": {
    "currencies": [
      {"code": "USD", "symbol": "$", "name": "US Dollar"},
      {"code": "EUR", "symbol": "€", "name": "Euro"}
    ],
    "unit_types": [],
    "fee_types": [
      {"id": 1, "name": "Cleaning Fee"},
      {"id": 2, "name": "Service Fee"}
    ],
    "product_currencies": [],
    "property_types": {
      "types": [
        {"id": 1, "name": "Apartment"},
        {"id": 2, "name": "House"},
        {"id": 3, "name": "Villa"}
      ]
    },
    "bed_types": [
      {"id": 1, "name": "Queen"},
      {"id": 2, "name": "Twin"},
      {"id": 3, "name": "King"}
    ],
    "facilities": [
      {"id": 1, "name": "Wi-Fi", "group_id": 1},
      {"id": 2, "name": "Parking", "group_id": 2}
    ],
    "property_rules": {
      "checkin_time": null,
      "checkout_time": null,
      "minimum_stay": 1,
      "maximum_stay": 60,
      "is_instant_listing": "yes",
      "required_info_fields": [
        {
          "id": "5",
          "name": "Names of all guests",
          "is_selected": "no"
        },
        {
          "id": "7",
          "name": "Date of birth",
          "is_selected": "no"
        }
      ],
      "house_rules": [
        {"id": 1, "rules": "No smoking", "rules_en": "No smoking"},
        {"id": 2, "rules": "No pets", "rules_en": "No pets allowed"}
      ],
      "date_specific_length_of_stay": [],
      "cancellation_policies": [
        {
          "is_selected": "no",
          "name": "Flexible",
          "description": "Offer a full refund if a guest cancels 24 hours in advance"
        },
        {
          "is_selected": "no",
          "name": "Custom",
          "description": "Specify any refund amount, as well as the number of days/hours required before check-in",
          "custom_policies": []
        },
        {
          "is_selected": "no",
          "name": "Non-refundable",
          "description": "No refund to guests who cancel or leave early"
        }
      ],
      "booking_required_to_msg": [
        {
          "text": "Travelers do not require a booking to send a direct message",
          "value": 0,
          "is_selected": "no"
        },
        {
          "text": "Travelers require a booking to send a direct message",
          "value": 1,
          "is_selected": "no"
        }
      ]
    },
    "amenities": [
      {"id": 1, "name": "Swimming Pool", "group_id": 1},
      {"id": 2, "name": "Fitness Center", "group_id": 2}
    ],
    "languages": [
      {"id": 1, "name": "English", "lang_code": "en"},
      {"id": 2, "name": "Spanish", "lang_code": "es"}
    ],
    "countries": [
      {"id": 1, "name": "United States", "country_code": "US", "currency_type": "USD"},
      {"id": 2, "name": "Canada", "country_code": "CA", "currency_type": "CAD"}
    ],
    "pre_payment_rule": [
      {
        "text": "50% prepayment",
        "value": 50
      },
      {
        "text": "100% prepayment",
        "value": 100
      }
    ],
    "payment_rules": [
      "Full prepayment",
      "Pay before the cancellation expires"
    ],
    "sleeping": [],
    "location": {
      "email": "hammad@cuddlynest.com",
      "phone": "+923363964203"
    },
    "photos": [],
    "product_image_types": [
      "Accommodation exterior",
      "Bathroom",
      "Bar",
      "Bedroom",
      "Dining",
      "Garden",
      "Gym",
      "Hot tub",
      "Kitchen",
      "Lobby",
      "Reception",
      "Restaurant",
      "Terrace",
      "Swimming Pool",
      "Other"
    ],
    "room_image_types": [
      "Bedroom",
      "Bathroom",
      "En-suite bathroom",
      "Designated work space",
      "Closet space",
      "Walk-in-closet",
      "Reading nook",
      "Storage"
    ],
    "description": {
      "product_title": null,
      "description": null
    },
    "pricing": [
      {
        "currency": "USD",
        "base_price": 0,
        "weekly_discount": 0,
        "monthly_discount": 0,
        "pre_payment_rule": 0,
        "security_deposit": 0,
        "cleaning_fee": 0,
        "extra_guest_charges": 0,
        "after_guests": 0,
        "damage_protection_fee": 0,
        "damage_protection_covers": 0,
        "security_deposit_tooltip": "An optional fee to be refunded to guests 14 days after checkout provided there is no damage to the property",
        "cleaning_fee_tooltip": "An optional, non-refundable fee to cover cleaning expenses",
        "damage_protection_tooltip": "An optional, non-refundable fee to cover property insurance policies",
        "extra_guest_charges_tooltip": "An optional fee for additional persons",
        "custom_extra_charges": [],
        "is_static_data": "yes"
      }
    ],
    "availability": [],
    "is_multiunit": [
      {
        "id": "1",
        "name": "Single Unit",
        "description": "Properties that are comprised of a single housing unit"
      },
      {
        "id": "2",
        "name": "Multi-unit",
        "description": "Properties that include more than one housing unit"
      }
    ]
  }
}
```

### Cache Management Endpoints

#### GET `/setup_cache`

Sets up the bootstrap cache table and stored procedures.

**Headers:**
- `x-api-key` (required)

**Response:**
```json
{
  "success": true,
  "message": "Cache setup complete with stored procedure, seeded row, and weekly refresh"
}
```

#### GET `/refresh_cache`

Manually refreshes the bootstrap cache data.

**Headers:**
- `x-api-key` (required)

**Response:**
```json
{
  "success": true,
  "message": "Cache refreshed",
  "result": "Cache data updated successfully"
}
```

---

## 2. Save Property Data API

### POST `/v1/properties`

Saves property data for a specific section. Supports both JSON and multipart form data.

**Headers:**
- `x-api-key` (required)
- `Idempotency-Key` (required)
- `Content-Type: application/json` (for JSON) or `multipart/form-data` (for file uploads)

### Supported Sections

#### 2.1 Property Types (`property_types`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "property_types",
  "payload": {
    "property_type": "Home or Vacation rental",
    "room_type": "Entire home/apt",
    "sub_property_type": "Apartment"
  },
  "type": "vr"
}
```

**Response:**
```json
{
  "statusCode": 200,
  "message": "Data saved.",
  "data": {
    "property_type": "Home or Vacation rental",
    "room_type": "Entire home/apt",
    "sub_property_type": "Apartment"
  }
}
```

#### 2.2 Bed Types (`bed_types`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "bed_types",
  "payload": {
    "bedrooms": 2,
    "beds": [
      {"bed_type": "Queen", "quantity": 1},
      {"bed_type": "Twin", "quantity": 1}
    ]
  },
  "type": "vr"
}
```

#### 2.3 Location (`location`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "location",
  "payload": {
    "address": "123 Main Street",
    "city": "New York",
    "state": "NY",
    "country": "US",
    "postal_code": "10001",
    "latitude": 40.7128,
    "longitude": -74.0060
  },
  "type": "vr"
}
```

#### 2.4 Facilities (`facilities`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "facilities",
  "payload": {
    "facilities": ["wifi", "parking", "pool", "gym"],
    "accessibility": ["wheelchair_accessible", "elevator"]
  },
  "type": "vr"
}
```

#### 2.5 Rules (`rules`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "rules",
  "payload": {
    "check_in_time": "15:00",
    "check_out_time": "11:00",
    "min_stay": 2,
    "max_stay": 30,
    "house_rules": ["no_smoking", "no_pets", "no_parties"]
  },
  "type": "vr"
}
```

#### 2.6 Amenities (`amenities`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "amenities",
  "payload": {
    "amenities": ["pool", "gym", "spa", "restaurant"],
    "room_amenities": ["air_conditioning", "tv", "minibar"]
  },
  "type": "vr"
}
```

#### 2.7 Description (`description`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "description",
  "payload": {
    "title": "Beautiful Downtown Apartment",
    "summary": "Modern apartment in the heart of the city",
    "description": "This stunning apartment features...",
    "highlights": ["City views", "Modern kitchen", "Walk to subway"]
  },
  "type": "vr"
}
```

#### 2.8 Pricing (`pricing`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "pricing",
  "payload": {
    "base_price": 150.00,
    "currency": "USD",
    "cleaning_fee": 25.00,
    "service_fee": 15.00,
    "security_deposit": 200.00,
    "pricing_rules": {
      "weekend_multiplier": 1.5,
      "holiday_multiplier": 2.0
    }
  },
  "type": "vr"
}
```

#### 2.9 Availability Calendar (`availability_calendar`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "availability_calendar",
  "payload": {
    "availability": [
      {
        "date": "2024-01-15",
        "available": true,
        "price": 150.00
      },
      {
        "date": "2024-01-16",
        "available": false,
        "reason": "blocked"
      }
    ]
  },
  "type": "vr"
}
```

#### 2.10 Save Images (`save_images`)

**Multipart Form Request:**
```
Content-Type: multipart/form-data

section: save_images
product_id: 123
type: vr
upload-file[1]: [image file]
upload-file[2]: [image file]
caption[1]: "Living room view"
caption[2]: "Kitchen area"
image_type[1]: "Living Room"
image_type[2]: "Kitchen"
```

**Response:**
```json
{
  "statusCode": 200,
  "message": "Saved images successfully.",
  "data": {
    "images": [
      {
        "id": "img_123_1",
        "url": "https://cdn.example.com/images/img_123_1.jpg",
        "caption": "Living room view",
        "image_type": "Living Room"
      },
      {
        "id": "img_123_2",
        "url": "https://cdn.example.com/images/img_123_2.jpg",
        "caption": "Kitchen area",
        "image_type": "Kitchen"
      }
    ]
  }
}
```

#### 2.11 Save Unit Images (`save_unit_images`)

**Multipart Form Request:**
```
Content-Type: multipart/form-data

section: save_unit_images
product_id: 123
unit_id: 456
type: hotel
upload-file[1]: [image file]
upload-file[2]: [image file]
caption[1]: "Room view"
caption[2]: "Bathroom"
image_type[1]: "Room"
image_type[2]: "Bathroom"
```

#### 2.12 Delete Image (`delete_image`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "delete_image",
  "payload": {
    "image_id": "img_123_1"
  },
  "type": "vr"
}
```

#### 2.13 Delete Product Images (`delete_product_images`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "delete_product_images",
  "payload": {},
  "type": "vr"
}
```

#### 2.14 Delete Unit Images (`delete_unit_images`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "delete_unit_images",
  "payload": {
    "unit_id": 456
  },
  "type": "hotel"
}
```

#### 2.15 Publish (`publish`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "publish",
  "payload": {
    "action": "publish"
  },
  "type": "vr"
}
```

#### 2.16 Image Sorting (`image_sorting`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "image_sorting",
  "payload": {
    "image_order": ["img_123_2", "img_123_1", "img_123_3"]
  },
  "type": "vr"
}
```

#### 2.17 Set Image Priority (`set_image_priority`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "set_image_priority",
  "payload": {
    "image_id": "img_123_1",
    "priority": 1
  },
  "type": "vr"
}
```

#### 2.18 Update Product Status (`update_product_status`)

**JSON Request:**
```json
{
  "product_id": 123,
  "section": "update_product_status",
  "payload": {
    "status": "InReview"
  },
  "type": "vr"
}
```

---

## 3. Update Property API

### PATCH `/v1/properties/{product_id}`

Updates property data using specific operations.

**Headers:**
- `x-api-key` (required)
- `Idempotency-Key` (required)
- `Content-Type: application/json`

**Path Parameters:**
- `product_id` (integer, required): The ID of the property to update

### Supported Operations

#### 3.1 Publish/Unpublish (`publish_unpublish`)

**Request:**
```json
{
  "op": "publish_unpublish",
  "payload": {
    "action": "publish"
  }
}
```

**Response:**
```json
{
  "statusCode": 200,
  "message": "Product status updated successfully.",
  "data": {
    "status": "Publish",
    "published_at": "2024-01-15T10:30:00Z"
  }
}
```

#### 3.2 Image Sorting (`image_sorting`)

**Request:**
```json
{
  "op": "image_sorting",
  "payload": {
    "image_order": ["img_123_2", "img_123_1", "img_123_3"]
  }
}
```

#### 3.3 Set Image Priority (`set_image_priority`)

**Request:**
```json
{
  "op": "set_image_priority",
  "payload": {
    "image_id": "img_123_1",
    "priority": 1
  }
}
```

#### 3.4 Update Product Status (`update_product_status`)

**Request:**
```json
{
  "op": "update_product_status",
  "payload": {
    "status": "InReview",
    "reason": "Under review by admin"
  }
}
```

---

## 4. Fetch Property API

### GET `/v1/properties/{product_id}`

Retrieves complete property data including all sections.

**Headers:**
- `x-api-key` (required)

**Path Parameters:**
- `product_id` (integer, required): The ID of the property to fetch

**Query Parameters:**
- `preview` (integer, optional): Set to 1 for preview mode (default: 0)

**Response:**
```json
{
  "product_id": 123,
  "state": "Publish",
  "is_multiunit": false,
  "property_type": "Home or Vacation rental",
  "room_type": "Entire home/apt",
  "property_types": {
    "property_type": "Home or Vacation rental",
    "room_type": "Entire home/apt",
    "sub_property_type": "Apartment"
  },
  "bed_types": {
    "bedrooms": 2,
    "beds": [
      {"bed_type": "Queen", "quantity": 1},
      {"bed_type": "Twin", "quantity": 1}
    ]
  },
  "location": {
    "address": "123 Main Street",
    "city": "New York",
    "state": "NY",
    "country": "US",
    "postal_code": "10001",
    "latitude": 40.7128,
    "longitude": -74.0060
  },
  "facilities": {
    "facilities": ["wifi", "parking", "pool", "gym"],
    "accessibility": ["wheelchair_accessible", "elevator"]
  },
  "rules": {
    "check_in_time": "15:00",
    "check_out_time": "11:00",
    "min_stay": 2,
    "max_stay": 30,
    "house_rules": ["no_smoking", "no_pets", "no_parties"]
  },
  "amenities": {
    "amenities": ["pool", "gym", "spa", "restaurant"],
    "room_amenities": ["air_conditioning", "tv", "minibar"]
  },
  "description": {
    "title": "Beautiful Downtown Apartment",
    "summary": "Modern apartment in the heart of the city",
    "description": "This stunning apartment features...",
    "highlights": ["City views", "Modern kitchen", "Walk to subway"]
  },
  "pricing": {
    "base_price": 150.00,
    "currency": "USD",
    "cleaning_fee": 25.00,
    "service_fee": 15.00,
    "security_deposit": 200.00,
    "pricing_rules": {
      "weekend_multiplier": 1.5,
      "holiday_multiplier": 2.0
    }
  },
  "availability_calendar": {
    "availability": [
      {
        "date": "2024-01-15",
        "available": true,
        "price": 150.00
      }
    ]
  },
  "photos": {
    "images": [
      {
        "id": "img_123_1",
        "url": "https://cdn.example.com/images/img_123_1.jpg",
        "caption": "Living room view",
        "image_type": "Living Room"
      }
    ],
    "unit_images": []
  },
  "units": [
    {
      "unit_id": 456,
      "unit_name": "Deluxe Room",
      "unit_type": "Room",
      "unit_amenities": ["air_conditioning", "tv"],
      "unit_price": 200.00,
      "unit_size": "25 sqm",
      "unit_bedroom": 1,
      "unit_bathroom": 1.0,
      "unit_occupancy": 2
    }
  ]
}
```

---

## System APIs

### GET `/`

Root endpoint providing API information.

**Response:**
```json
{
  "message": "CuddlyNest LYP API is running",
  "version": "2.0.0",
  "docs": "/docs",
  "health": "/health"
}
```

### GET `/health`

Health check endpoint.

**Response:**
```json
{
  "status": "healthy",
  "service": "LNP API",
  "version": "1.0.0",
  "environment": "local"
}
```

### GET `/metrics`

System metrics and monitoring data.

**Response:**
```json
{
  "status": "healthy",
  "timestamp": "2024-01-15T10:30:00Z",
  "version": "2.0.0",
  "database": {
    "status": "connected",
    "type": "MySQL"
  },
  "cache": {
    "status": "connected",
    "type": "Redis"
  },
  "system": {
    "cpu_percent": 15.2,
    "memory_percent": 45.8,
    "disk_percent": 23.1
  },
  "uptime_seconds": 86400
}
```

---

## Error Responses

### 400 Bad Request
```json
{
  "detail": "Idempotency-Key header is required"
}
```

### 401 Unauthorized
```json
{
  "detail": "Invalid API key"
}
```

### 404 Not Found
```json
{
  "detail": "Listing with product_id 123 not found"
}
```

### 409 Conflict
```json
{
  "detail": "Idempotency-Key reused with different request"
}
```

### 422 Validation Error
```json
{
  "detail": "Validation error details"
}
```

### 500 Internal Server Error
```json
{
  "detail": "Internal server error"
}
```

---

## Data Models

### Property States
- `Unfinish` - Draft state
- `InReview` - Under review
- `Publish` - Live/published
- `Rejected` - Rejected
- `Blocked` - Blocked
- `OnHold` - On hold
- `UnPublish` - Unpublished

### Property Types
- `Home or Vacation rental`
- `Hotel`
- `Serviced Apartment`
- `B&B, hostel or guesthouse`

### Room Types
- `Entire home/apt`
- `Private room`
- `Shared room`

### Update Operations
- `publish_unpublish` - Publish/unpublish product
- `image_sorting` - Reorder images
- `set_image_priority` - Set image priority
- `update_product_status` - Update product status

---

## Rate Limiting

API requests are rate limited based on the API key:
- **Development**: 1000 requests per hour
- **Staging**: 500 requests per hour
- **Production**: 100 requests per hour

---

## Support

For API support and questions, contact the development team or refer to the interactive API documentation at `/docs` (Swagger UI) or `/redoc` (ReDoc).
