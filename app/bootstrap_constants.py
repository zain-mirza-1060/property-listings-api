"""Bootstrap cache constants for the LNP application.

This module contains static data structures used in the bootstrap cache.
"""

PRODUCT_IMAGE_TYPES = [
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
    "Other",
]

ROOM_IMAGE_TYPES = [
    "Bedroom",
    "Bathroom",
    "En-suite bathroom",
    "Designated work space",
    "Closet space",
    "Walk-in-closet",
    "Reading nook",
    "Storage",
]

PRE_PAYMENT_RULE = [
    {"text": "50% prepayment", "value": 50},
    {"text": "100% prepayment", "value": 100},
]

PAYMENT_RULES = ["Full prepayment", "Pay before the cancellation expires"]

# Placeholder for constant fields in the API response
LOCATION = {"email": "hammad@cuddlynest.com", "phone": "+923363964203"}

DESCRIPTION = {"product_title": None, "description": None}

IS_MULTIUNIT = [
    {
        "id": "1",
        "name": "Single Unit",
        "description": "Properties that are comprised of a single housing unit",
    },
    {
        "id": "2",
        "name": "Multi-unit",
        "description": "Properties that include more than one housing unit",
    },
]

# Property Rules Default
PROPERTY_RULES_DEFAULT = {
    "checkin_time": None,
    "checkout_time": None,
    "minimum_stay": 1,
    "maximum_stay": 60,
    "is_instant_listing": "yes",
    "required_info_fields": [
        {"id": "5", "name": "Names of all guests", "is_selected": "no"},
        {"id": "7", "name": "Date of birth", "is_selected": "no"},
    ],
    "house_rules": [],
    "date_specific_length_of_stay": [],
    "cancellation_policies": [
        {
            "is_selected": "no",
            "name": "Flexible",
            "description": "Offer a full refund if a guest cancels 24 hours in advance",
        },
        {
            "is_selected": "no",
            "name": "Custom",
            "description": "Specify any refund amount, as well as the number of days/hours required before check-in",
            "custom_policies": [],
        },
        {
            "is_selected": "no",
            "name": "Non-refundable",
            "description": "No refund to guests who cancel or leave early",
        },
    ],
    "booking_required_to_msg": [
        {
            "text": "Travelers do not require a booking to send a direct message",
            "value": 0,
            "is_selected": "no",
        },
        {
            "text": "Travelers require a booking to send a direct message",
            "value": 1,
            "is_selected": "no",
        },
    ],
}

PRICING = [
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
        "is_static_data": "yes",
    }
]

UNIT_TYPES = []
PHOTOS = []
AVAILABILITY = []
SLEEPING = []
