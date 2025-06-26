from enum import Enum
from typing import Any, Dict, List, Optional, Union

from pydantic import BaseModel, Field


class Section(str, Enum):
    PROPERTY_TYPES = "property_types"
    BED_TYPES = "bed_types"
    LOCATION = "location"
    FACILITIES = "facilities"
    RULES = "rules"
    AMENITIES = "amenities"
    DESCRIPTION = "description"
    PRICING = "pricing"
    AVAILABILITY_CALENDAR = "availability_calendar"
    SAVE_IMAGES = "save_images"
    SAVE_UNIT_IMAGES = "save_unit_images"
    DELETE_IMAGE = "delete_image"
    DELETE_PRODUCT_IMAGES = "delete_product_images"
    DELETE_UNIT_IMAGES = "delete_unit_images"
    PUBLISH = "publish"
    IMAGE_SORTING = "image_sorting"
    SET_IMAGE_PRIORITY = "set_image_priority"
    UPDATE_PRODUCT_STATUS = "update_product_status"


class ListingState(str, Enum):
    DRAFT = "Unfinish"
    IN_REVIEW = "InReview"
    LIVE = "Publish"
    REJECTED = "Rejected"
    BLOCKED = "Blocked"
    ON_HOLD = "OnHold"
    UNPUBLISH = "UnPublish"


class PropertyType(str, Enum):
    VACATION_RENTAL = "Home or Vacation rental"
    HOTEL = "Hotel"
    SERVICED_APARTMENT = "Serviced Apartment"
    BNB_HOSTEL = "B&B, hostel or guesthouse"


class RoomType(str, Enum):
    ENTIRE_HOME = "Entire home/apt"
    PRIVATE_ROOM = "Private room"
    SHARED_ROOM = "Shared room"


class UpdateOperation(str, Enum):
    PUBLISH_UNPUBLISH = "publish_unpublish"
    IMAGE_SORTING = "image_sorting"
    SET_IMAGE_PRIORITY = "set_image_priority"
    UPDATE_PRODUCT_STATUS = "update_product_status"


class ListingSaveRequest(BaseModel):
    product_id: Optional[int] = Field(
        None, description="Product ID for updates, null for new listings"
    )
    section: Section = Field(..., description="Section to save/update")
    payload: Union[Dict[str, Any], List[Dict[str, Any]]] = Field(
        ..., description="Section-specific data"
    )
    unit_id: Optional[int] = Field(
        None, description="Unit ID for multi-unit properties (hotels)"
    )
    type: Optional[str] = Field(
        None, description="Property type: 'hotel' or 'vr' (vacation rental)"
    )
    user_id: Optional[int] = Field(None, description="Authenticated user identifier")
    host_id: Optional[int] = Field(
        None, description="Host identifier when user_id is not provided"
    )
    user_phone_number_id: Optional[int] = Field(
        None, description="Optional phone number identifier associated with the user"
    )


class ImageUploadRequest(BaseModel):
    product_id: int = Field(..., description="Product ID")
    section: Section = Field(
        ..., description="Section: save_images or save_unit_images"
    )
    type: str = Field(..., description="Property type: 'hotel' or 'vr'")
    unit_id: Optional[int] = Field(None, description="Unit ID for unit images")


class ImageInfo(BaseModel):
    id: str = Field(..., description="Image ID")
    url: str = Field(..., description="Image URL")
    caption: str = Field("", description="Image caption")
    image_type: str = Field(..., description="Image type (Bedroom, Bathroom, etc.)")


class PhotosData(BaseModel):
    images: List[ImageInfo] = Field(..., description="Property images")
    unit_images: List[ImageInfo] = Field(..., description="Unit-specific images")


class ListingUpdateRequest(BaseModel):
    op: UpdateOperation = Field(..., description="Operation to perform")
    payload: Dict[str, Any] = Field(..., description="Operation-specific data")
    user_id: Optional[int] = Field(None, description="Authenticated user identifier")
    host_id: Optional[int] = Field(
        None, description="Host identifier when user_id is not provided"
    )
    user_phone_number_id: Optional[int] = Field(
        None, description="Optional phone number identifier associated with the user"
    )


class ListingSaveResponse(BaseModel):
    statusCode: int = Field(200, description="HTTP status code")
    message: str = Field(..., description="Success message")
    data: Dict[str, Any] = Field(..., description="Section-specific data")


class ListingUpdateResponse(BaseModel):
    statusCode: int = Field(200, description="HTTP status code")
    message: str = Field(..., description="Success message")
    data: Dict[str, Any] = Field(..., description="Operation-specific data")


class UnitInfo(BaseModel):
    unit_id: int = Field(..., description="Unit ID")
    unit_name: str = Field(..., description="Unit name")
    unit_type: str = Field(..., description="Unit type (Apartment, Room, House)")
    unit_amenities: Optional[List[str]] = Field(None, description="Unit amenities")
    unit_price: Optional[float] = Field(None, description="Unit price")
    unit_size: Optional[str] = Field(None, description="Unit size")
    unit_bedroom: Optional[int] = Field(None, description="Number of bedrooms")
    unit_bathroom: Optional[float] = Field(None, description="Number of bathrooms")
    unit_occupancy: Optional[int] = Field(None, description="Maximum occupancy")


class ListingFetchResponse(BaseModel):
    product_id: int = Field(..., description="Product ID")
    state: ListingState = Field(..., description="Current listing state")
    is_multiunit: bool = Field(
        False, description="Whether this is a multi-unit property"
    )
    property_type: Optional[str] = Field(None, description="Main property type")
    room_type: Optional[RoomType] = Field(None, description="Room type")

    property_types: Optional[Dict[str, Any]] = Field(
        None, description="Property type details"
    )
    bed_types: Optional[Dict[str, Any]] = Field(
        None, description="Bed type information"
    )
    location: Optional[Dict[str, Any]] = Field(None, description="Location details")
    facilities: Optional[Dict[str, Any]] = Field(
        None, description="Facilities information"
    )
    rules: Optional[Dict[str, Any]] = Field(None, description="Property rules")
    amenities: Optional[Dict[str, Any]] = Field(
        None, description="Amenities information"
    )
    description: Optional[Dict[str, Any]] = Field(
        None, description="Property description"
    )
    pricing: Optional[Dict[str, Any]] = Field(None, description="Pricing details")
    availability_calendar: Optional[Dict[str, Any]] = Field(
        None, description="Availability calendar"
    )
    photos: Optional[Dict[str, Any]] = Field(None, description="Photo information")

    units: Optional[List[UnitInfo]] = Field(
        None, description="List of units for multi-unit properties"
    )
