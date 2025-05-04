import json
import logging
from typing import Any, Dict, List, Optional

import mysql.connector
from mysql.connector import Error

from app.config import settings

logger = logging.getLogger(__name__)


class MySQLRepository:
    def __init__(self):
        self.connection = None

    def _connect(self):
        try:
            connection_params = {
                "host": settings.MYSQL_DB_HOST,
                "port": settings.MYSQL_DB_PORT,
                "database": settings.MYSQL_DB_NAME,
                "user": settings.MYSQL_DB_USERNAME,
                "password": settings.MYSQL_DB_PASSWORD,
                "autocommit": True,
            }

            if settings.DB_ENV == "staging":
                connection_params.update(
                    {
                        "ssl_disabled": False,
                        "ssl_verify_cert": True,
                        "ssl_verify_identity": True,
                    }
                )

            self.connection = mysql.connector.connect(**connection_params)
            logger.info(
                f"Connected to MySQL database: {settings.MYSQL_DB_HOST}:{settings.MYSQL_DB_PORT}/{settings.MYSQL_DB_NAME}"
            )
        except Error as e:
            logger.error(f"Error connecting to MySQL: {e}")
            raise RuntimeError(f"Database connection failed: {e}")

    def _ensure_connection(self):
        if not self.connection or not self.connection.is_connected():
            self._connect()

    def execute_query(self, query: str, params: tuple = ()) -> List[Dict[str, Any]]:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(query, params)
            results = cursor.fetchall()
            cursor.close()
            return results
        except Exception as e:
            logger.error(f"Error executing query: {e}")
            raise

    def _create_new_listing(
        self, user_id: int, user_phone_number_id: Optional[int] = None
    ) -> int:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            insert_query = """
                INSERT INTO fc_product (
                    product_name, product_title, user_id,
                    user_phone_number_id, user_status, is_host_deleted,
                    host_deleted_date, status, created, modified
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, NOW(), NOW())
            """

            cursor.execute(
                insert_query,
                (
                    "New Listing",
                    "New Listing",
                    user_id,
                    user_phone_number_id,
                    "Active",
                    0,
                    None,
                    "Unfinish",
                ),
            )

            product_id = cursor.lastrowid
            logger.info(f"Created new listing with product_id: {product_id}")
            return product_id

        except Error as e:
            logger.error(f"Error creating new listing: {e}")
            raise RuntimeError(f"Failed to create new listing: {e}")
        finally:
            if cursor:
                cursor.close()

    def get_listing_owner(self, product_id: int) -> Optional[Dict[str, Any]]:
        self._ensure_connection()
        cursor = None
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT user_id, user_phone_number_id, user_status, is_host_deleted, host_deleted_date
                FROM fc_product
                WHERE id = %s
                """,
                (product_id,),
            )
            return cursor.fetchone()
        except Error as e:
            logger.error(f"Error fetching listing owner for {product_id}: {e}")
            raise RuntimeError(f"Failed to fetch listing owner: {e}")
        finally:
            if cursor:
                cursor.close()

    def update_listing_owner_details(
        self, product_id: int, user_id: int, user_phone_number_id: Optional[int] = None
    ) -> None:
        self._ensure_connection()
        cursor = None
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                """
                UPDATE fc_product
                SET user_id = %s,
                    user_phone_number_id = %s,
                    user_status = %s,
                    is_host_deleted = %s,
                    host_deleted_date = %s,
                    modified = NOW()
                WHERE id = %s
                """,
                (user_id, user_phone_number_id, "Active", 0, None, product_id),
            )
        except Error as e:
            logger.error(f"Error updating listing owner for {product_id}: {e}")
            raise RuntimeError(f"Failed to update listing owner: {e}")
        finally:
            if cursor:
                cursor.close()

    def save_property_types(self, product_id: int, data: Dict[str, Any]) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            update_query = """
                UPDATE fc_product SET
                    home_type = %s,
                    accommodates = %s,
                    bedrooms = %s,
                    beds = %s,
                    bathrooms = %s,
                    star_rating = %s,
                    property_size = %s,
                    property_size_unit = %s
                WHERE id = %s
            """

            room_types = data.get("room_type", [])

            total_accommodates = sum(
                room.get("capacity", {}).get("adults", 0) for room in room_types
            )
            total_bedrooms = sum(room.get("number_of_rooms", 0) for room in room_types)

            cursor.execute(
                update_query,
                (
                    data.get("type"),
                    total_accommodates,
                    total_bedrooms,
                    total_bedrooms,
                    1,
                    data.get("star_rating"),
                    data.get("product_size", 0),
                    data.get("product_size_unit", "m²"),
                    product_id,
                ),
            )

            # Handle room types for multi-unit properties
            if room_types:
                # Delete existing room types
                cursor.execute(
                    "DELETE FROM fc_product_units WHERE product_id = %s", (product_id,)
                )

                # Insert new room types
                for room in room_types:
                    insert_unit_query = """
                        INSERT INTO fc_product_units (
                            product_id, unit_name, unit_type, unit_size,
                            unit_bedroom, unit_bathroom, unit_occupancy
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """

                    capacity_data = room.get("capacity", {})
                    floor_area = room.get("floor_area", {})

                    cursor.execute(
                        insert_unit_query,
                        (
                            product_id,
                            room.get("name"),
                            "Room",  # Default unit type
                            floor_area.get("size"),
                            room.get("number_of_rooms"),
                            1,  # Default bathrooms
                            capacity_data.get("adults", 0),
                        ),
                    )

            logger.info(f"Property types saved for product {product_id}")
            return True

        except Error as e:
            logger.error(f"Error saving property types: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def save_bed_types(self, product_id: int, data: Dict[str, Any]) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            # Update main product bathrooms count
            if "bathrooms_count" in data:
                cursor.execute(
                    "UPDATE fc_product SET bathrooms = %s WHERE id = %s",
                    (data["bathrooms_count"], product_id),
                )

            # Handle units
            units = data.get("units", [])
            for unit in units:
                unit_id = unit.get("id")
                if not unit_id:
                    continue

                # Update unit information
                update_unit_query = """
                    UPDATE fc_product_units SET
                        unit_bedroom = %s,
                        unit_bathroom = %s,
                        unit_occupancy = %s
                    WHERE id = %s AND product_id = %s
                """

                cursor.execute(
                    update_unit_query,
                    (
                        unit.get("bedrooms_count"),
                        unit.get("bathrooms_count"),
                        sum(
                            bed.get("bed_type_count", 0)
                            for bed in unit.get("bed_type_ids", [])
                        ),
                        unit_id,
                        product_id,
                    ),
                )

                # Handle bed types for this unit - store as comma-separated string
                bed_type_ids = unit.get("bed_type_ids", [])
                if bed_type_ids:
                    # Create bed type string (e.g., "32:1,36:1" for bed_type_id:count)
                    bed_type_strings = []
                    total_beds = 0
                    for bed_type in bed_type_ids:
                        bed_id = bed_type.get("bed_type_id")
                        bed_count = bed_type.get("bed_type_count", 0)
                        if bed_id and bed_count > 0:
                            bed_type_strings.append(f"{bed_id}:{bed_count}")
                            total_beds += int(bed_count)

                    # Update unit with bed types and total beds
                    cursor.execute(
                        "UPDATE fc_product_units SET unit_beds = %s, unit_occupancy = %s WHERE id = %s AND product_id = %s",
                        (",".join(bed_type_strings), total_beds, unit_id, product_id),
                    )

            logger.info(f"Bed types saved for product {product_id}")
            return True

        except Error as e:
            logger.error(f"Error saving bed types: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def save_location(self, product_id: int, data: Dict[str, Any]) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            update_query = """
                UPDATE fc_product SET
                    address = %s,
                    city = %s,
                    m_state = %s,
                    m_country = %s,
                    postal_code = %s,
                    lat = %s,
                    `long` = %s,
                    arrival_instructions = %s
                WHERE id = %s
            """

            cursor.execute(
                update_query,
                (
                    data.get("address1"),  # address
                    data.get("city"),  # city
                    data.get("state"),  # m_state
                    data.get("country"),  # m_country
                    data.get("zip"),  # postal_code
                    data.get("lat"),  # lat
                    data.get("long"),  # long
                    data.get("directions"),  # arrival_instructions
                    product_id,
                ),
            )

            # Update contact info
            if "email" in data or "phone" in data:
                # Check if contact info exists
                cursor.execute(
                    "SELECT id FROM fc_product_contact_info WHERE product_id = %s",
                    (product_id,),
                )
                existing = cursor.fetchone()

                if existing:
                    # Update existing
                    update_contact_query = """
                        UPDATE fc_product_contact_info
                        SET email = %s, phone_numbers = %s, updated_at = NOW()
                        WHERE product_id = %s
                    """
                    cursor.execute(
                        update_contact_query,
                        (data.get("email"), data.get("phone"), product_id),
                    )
                else:
                    # Insert new
                    insert_contact_query = """
                        INSERT INTO fc_product_contact_info (
                            product_id, email, phone_numbers, created_at
                        ) VALUES (%s, %s, %s, NOW())
                    """
                    cursor.execute(
                        insert_contact_query,
                        (product_id, data.get("email"), data.get("phone")),
                    )

            logger.info(f"Location saved for product {product_id}")
            return True

        except Error as e:
            logger.error(f"Error saving location: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def save_facilities(self, product_id: int, data: Dict[str, Any]) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            # Delete existing facilities
            cursor.execute(
                "DELETE FROM fc_product_facilities_extra_fee WHERE product_id = %s",
                (product_id,),
            )

            # Insert facilities (with default fee_type_id and amount)
            facilities = data.get("facilities", [])
            for facility_id in facilities:
                cursor.execute(
                    "INSERT INTO fc_product_facilities_extra_fee (product_id, facility_id, fee_type_id, amount, currency) VALUES (%s, %s, %s, %s, %s)",
                    (product_id, facility_id, 1, 0, data.get("currency", "USD")),
                )

            # Handle extra fees
            extra_fees = data.get("extra_fee", [])
            for fee in extra_fees:
                cursor.execute(
                    "INSERT INTO fc_product_facilities_extra_fee (product_id, facility_id, fee_type_id, amount) VALUES (%s, %s, %s, %s)",
                    (
                        product_id,
                        fee.get("facility_id"),
                        fee.get("fee_type_id"),
                        fee.get("amount"),
                    ),
                )

            # Note: another_facilities feature removed - table
            # fc_product_another_facilities doesn't exist

            logger.info(f"Facilities saved for product {product_id}")
            return True

        except Error as e:
            logger.error(f"Error saving facilities: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def save_rules(self, product_id: int, data: Dict[str, Any]) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            update_query = """
                UPDATE fc_product SET
                    checkin_time = %s,
                    checkout_time = %s,
                    minimum_stay = %s,
                    maximum_stay = %s,
                    instant_listing = %s,
                    booking_required_to_msg = %s
                WHERE id = %s
            """

            cursor.execute(
                update_query,
                (
                    data.get("checkin_time"),
                    data.get("checkout_time"),
                    data.get("minimum_stay"),
                    data.get("maximum_stay"),
                    data.get("instant_listing"),
                    data.get("booking_required_to_msg"),
                    product_id,
                ),
            )

            # Handle cancellation policy
            policy = data.get("policy", {})
            if policy.get("cancellation_policy"):
                cursor.execute(
                    "UPDATE fc_product SET cancellation_policy = %s WHERE id = %s",
                    (policy["cancellation_policy"], product_id),
                )

            # Handle required info fields (column doesn't exist in fc_product)
            # required_fields = data.get("required_info_fields", [])
            # if required_fields:
            #     cursor.execute(
            #         "UPDATE fc_product SET required_info_fields = %s WHERE id = %s",
            #         (",".join(required_fields), product_id)
            #     )

            # Handle house rules
            rules = data.get("rules", {})
            house_rules = rules.get("house_rules", [])
            if house_rules:
                cursor.execute(
                    "UPDATE fc_product SET house_rules = %s WHERE id = %s",
                    (",".join(house_rules), product_id),
                )

            logger.info(f"Rules saved for product {product_id}")
            return True

        except Error as e:
            logger.error(f"Error saving rules: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def save_amenities(self, product_id: int, data: Dict[str, Any]) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            # Handle units
            units = data.get("units", [])
            for unit in units:
                unit_id = unit.get("unit_id")
                if not unit_id:
                    continue

                # Get amenities and custom amenities
                amenities = unit.get("amenities", [])
                custom_amenities = unit.get("custom_amenity", [])

                # Combine amenities and custom amenities
                all_amenities = amenities + custom_amenities

                # Update the unit_amenities column in fc_product_units
                if all_amenities:
                    amenities_str = ",".join(all_amenities)
                    cursor.execute(
                        "UPDATE fc_product_units SET unit_amenities = %s WHERE id = %s AND product_id = %s",
                        (amenities_str, unit_id, product_id),
                    )
                else:
                    # Clear amenities if none provided
                    cursor.execute(
                        "UPDATE fc_product_units SET unit_amenities = NULL WHERE id = %s AND product_id = %s",
                        (unit_id, product_id),
                    )

            logger.info(f"Amenities saved for product {product_id}")
            return True

        except Error as e:
            logger.error(f"Error saving amenities: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def save_description(self, product_id: int, data: Dict[str, Any]) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            if data.get("product_title"):
                cursor.execute(
                    "UPDATE fc_product SET product_title = %s WHERE id = %s",
                    (data.get("product_title"), product_id),
                )

            # Save description in fc_product_description_lang table
            if data.get("description"):
                # Check if description already exists for this product
                cursor.execute(
                    "SELECT id FROM fc_product_description_lang WHERE product_id = %s AND language_code = 'en'",
                    (product_id,),
                )
                existing = cursor.fetchone()

                if existing:
                    # Update existing description
                    cursor.execute(
                        "UPDATE fc_product_description_lang SET title = %s, description = %s WHERE product_id = %s AND language_code = 'en'",
                        (
                            data.get("product_title", ""),
                            data.get("description"),
                            product_id,
                        ),
                    )
                else:
                    # Insert new description
                    cursor.execute(
                        "INSERT INTO fc_product_description_lang (product_id, language_code, language_name, title, description) VALUES (%s, %s, %s, %s, %s)",
                        (
                            product_id,
                            "en",
                            "English",
                            data.get("product_title", ""),
                            data.get("description"),
                        ),
                    )

            logger.info(f"Description saved for product {product_id}")
            return True

        except Error as e:
            logger.error(f"Error saving description: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def save_pricing(self, product_id: int, data: Dict[str, Any]) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            # Handle units
            units = data.get("units", [])
            for unit in units:
                unit_id = unit.get("unit_id")
                if not unit_id:
                    continue

                # Check if pricing already exists for this unit
                cursor.execute(
                    "SELECT id FROM fc_product_pricing WHERE product_id = %s AND unit_id = %s",
                    (product_id, unit_id),
                )
                existing = cursor.fetchone()

                if existing:
                    # Update existing pricing
                    update_query = """
                        UPDATE fc_product_pricing SET
                            base_price = %s,
                            currency = %s,
                            weekly_discount = %s,
                            monthly_discount = %s,
                            cleaning_fee = %s,
                            security_deposit = %s,
                            extra_guest_charges = %s,
                            after_guests = %s,
                            damage_protection_fee = %s,
                            damage_protection_covers = %s,
                            payment_rule = %s
                        WHERE product_id = %s AND unit_id = %s
                    """

                    cursor.execute(
                        update_query,
                        (
                            unit.get("base_price"),
                            unit.get("currency"),
                            unit.get("weekly_discount"),
                            unit.get("monthly_discount"),
                            unit.get("cleaning_fee"),
                            unit.get("security_deposit"),
                            unit.get("extra_guest_charges"),
                            unit.get("after_guests"),
                            unit.get("damage_protection_fee"),
                            unit.get("damage_protection_covers"),
                            unit.get("payment_rule"),
                            product_id,
                            unit_id,
                        ),
                    )
                else:
                    # Insert new pricing
                    insert_query = """
                        INSERT INTO fc_product_pricing (
                            product_id, unit_id, base_price, currency, weekly_discount,
                            monthly_discount, cleaning_fee, security_deposit, extra_guest_charges,
                            after_guests, damage_protection_fee, damage_protection_covers, payment_rule
                        ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """

                    cursor.execute(
                        insert_query,
                        (
                            product_id,
                            unit_id,
                            unit.get("base_price"),
                            unit.get("currency"),
                            unit.get("weekly_discount"),
                            unit.get("monthly_discount"),
                            unit.get("cleaning_fee"),
                            unit.get("security_deposit"),
                            unit.get("extra_guest_charges"),
                            unit.get("after_guests"),
                            unit.get("damage_protection_fee"),
                            unit.get("damage_protection_covers"),
                            unit.get("payment_rule"),
                        ),
                    )

            logger.info(f"Pricing saved for product {product_id}")
            return True

        except Error as e:
            logger.error(f"Error saving pricing: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def save_availability_calendar(self, product_id: int, data: Dict[str, Any]) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            # Handle units
            units = data.get("units", [])
            for unit in units:
                unit_id = unit.get("id")
                if not unit_id:
                    continue

                # Update unit settings in fc_product_units (only fields that exist)
                settings = unit.get("settings", {})
                if settings:
                    cursor.execute(
                        "UPDATE fc_product_units SET preparation_time = %s, advance_notice = %s WHERE id = %s AND product_id = %s",
                        (
                            settings.get("preparation_time"),
                            settings.get("advance_notice"),
                            unit_id,
                            product_id,
                        ),
                    )

                # Store availability calendar data as JSON in fc_units_schedule_v2
                availability = unit.get("availability", [])
                if availability:
                    # Check if schedule already exists for this unit
                    cursor.execute(
                        "SELECT id FROM fc_units_schedule_v2 WHERE product_id = %s AND unit_id = %s",
                        (product_id, unit_id),
                    )
                    existing = cursor.fetchone()

                    # Prepare the data as JSON
                    schedule_data = {"availability": availability, "settings": settings}

                    if existing:
                        # Update existing schedule
                        cursor.execute(
                            "UPDATE fc_units_schedule_v2 SET data = %s WHERE product_id = %s AND unit_id = %s",
                            (json.dumps(schedule_data), product_id, unit_id),
                        )
                    else:
                        # Insert new schedule
                        cursor.execute(
                            "INSERT INTO fc_units_schedule_v2 (product_id, unit_id, data) VALUES (%s, %s, %s)",
                            (product_id, unit_id, json.dumps(schedule_data)),
                        )

            logger.info(f"Availability calendar saved for product {product_id}")
            return True

        except Error as e:
            logger.error(f"Error saving availability calendar: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def save_images_from_files(
        self,
        product_id: int,
        files: List[Any],
        captions: Dict[str, str],
        image_types: Dict[str, str],
    ) -> bool:
        """Save images from file uploads - placeholder for file upload handling."""
        logger.info(
            f"Images save requested for product {product_id} - file upload handling needed"
        )
        return True

    def save_unit_images_from_files(
        self,
        unit_id: int,
        files: List[Any],
        captions: Dict[str, str],
        image_types: Dict[str, str],
    ) -> bool:
        """Save unit images from file uploads - placeholder for file upload handling."""
        logger.info(
            f"Unit images save requested for unit {unit_id} - file upload handling needed"
        )
        return True

    def get_listing(self, product_id: int) -> Optional[Dict[str, Any]]:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor(dictionary=True)

            # Get basic product info
            cursor.execute(
                """
                SELECT * FROM fc_product WHERE id = %s
            """,
                (product_id,),
            )

            product = cursor.fetchone()
            if not product:
                return None

            # Get contact info
            cursor.execute(
                """
                SELECT * FROM fc_product_contact_info WHERE product_id = %s
            """,
                (product_id,),
            )
            contact = cursor.fetchone()

            # Get units
            cursor.execute(
                """
                SELECT * FROM fc_product_units WHERE product_id = %s
            """,
                (product_id,),
            )
            units_raw = cursor.fetchall()

            # Convert units to the expected format
            units = []
            for unit in units_raw:
                units.append(
                    {
                        "unit_id": unit.get("id"),
                        "unit_name": unit.get("unit_name", ""),
                        "unit_type": unit.get("unit_type", ""),
                        "unit_amenities": (
                            unit.get("unit_amenities", "").split(",")
                            if unit.get("unit_amenities")
                            else []
                        ),
                        "unit_price": unit.get("unit_price"),
                        "unit_size": unit.get("unit_size"),
                        "unit_bedroom": unit.get("unit_bedroom"),
                        "unit_bathroom": unit.get("unit_bathroom"),
                        "unit_occupancy": unit.get("unit_occupancy"),
                    }
                )

            # Build response
            response = {
                "product_id": product_id,
                "status": product.get(
                    "status", "Unfinish"
                ),  # Changed from "state" to "status"
                "is_multiunit": len(units) > 1,
                "home_type": product.get(
                    "home_type"
                ),  # Include home_type for step validation
                "property_type": product.get("main_property_type_id"),
                "room_type": product.get("room_type"),
                "contact": contact,
                "location": {
                    "address1": product.get("address"),
                    "address2": product.get("address2"),
                    "city": product.get("city"),
                    "state": product.get("m_state"),
                    "country": product.get("m_country"),
                    "zip": product.get("postal_code"),
                    "lat": product.get("lat"),
                    "long": product.get("long"),
                    "directions": product.get("arrival_instructions"),
                },
                "description": {
                    "product_title": product.get("product_title"),
                    "description": product.get("description"),
                },
                "units": units,
            }

            return response

        except Error as e:
            logger.error(f"Error getting listing: {e}")
            return None
        finally:
            if cursor:
                cursor.close()

    def update_listing_status(self, product_id: int, new_state: str) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE fc_product SET status = %s, modified = NOW() WHERE id = %s",
                (new_state, product_id),
            )
            logger.info(f"Updated listing {product_id} status to {new_state}")
            return True
        except Error as e:
            logger.error(f"Error updating listing status: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def clear_all(self) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            # Delete in reverse order of dependencies
            tables = [
                "fc_product_contact_info",
                "fc_product_units",
                "fc_product_facilities",
                "fc_product_facilities_extra_fee",
                "fc_product_amenities",
                "fc_product_another_amenities",
                "fc_product_bed_types",
                "fc_availability_calendar",
                "fc_product",
            ]

            for table in tables:
                cursor.execute(f"DELETE FROM {table}")

            logger.info("Cleared all test data")
            return True
        except Error as e:
            logger.error(f"Error clearing test data: {e}")
            return False
        finally:
            if cursor:
                cursor.close()

    def fetch_listing(self, product_id: int) -> Optional[Dict[str, Any]]:
        listing = self.get_listing(product_id)
        if listing:
            # Add availability calendar data
            listing["availability_calendar"] = self.fetch_availability_calendar(
                product_id
            )
        return listing

    def save_images(self, product_id: int, images: List[Dict[str, Any]]) -> bool:
        cursor = None
        try:
            cursor = self.connection.cursor(dictionary=True)

            # Delete existing images for this product
            cursor.execute(
                "DELETE FROM fc_rental_photos WHERE product_id = %s", (product_id,)
            )

            # Insert new images
            for image in images:
                cursor.execute(
                    """
                    INSERT INTO fc_rental_photos (product_id, product_image, caption, image_type, status, created_at)
                    VALUES (%s, %s, %s, %s, 'Active', NOW())
                """,
                    (
                        product_id,
                        image.get("url", ""),
                        image.get("caption", ""),
                        image.get("image_type", ""),
                    ),
                )

            self.connection.commit()
            logger.info(f"Saved {len(images)} images for product {product_id}")
            return True
        except Error as e:
            logger.error(f"Error saving images: {e}")
            if cursor:
                cursor.rollback()
            return False
        finally:
            if cursor:
                cursor.close()

    def save_unit_images(self, unit_id: int, images: List[Dict[str, Any]]) -> bool:
        cursor = None
        try:
            cursor = self.connection.cursor(dictionary=True)

            # For now, we'll store unit images in the same table as product images
            # In the future, this might need to be adjusted based on the actual schema
            # Delete existing images for this unit (using a placeholder approach)
            # Note: This is a simplified implementation - may need adjustment based on
            # actual requirements

            # Insert new images
            for image in images:
                cursor.execute(
                    """
                    INSERT INTO fc_rental_photos (product_id, product_image, caption, image_type, status, created_at)
                    VALUES (%s, %s, %s, %s, 'Active', NOW())
                """,
                    (
                        unit_id,  # Using unit_id as product_id for now
                        image.get("url", ""),
                        image.get("caption", ""),
                        image.get("image_type", ""),
                    ),
                )

            self.connection.commit()
            logger.info(f"Saved {len(images)} unit images for unit {unit_id}")
            return True
        except Error as e:
            logger.error(f"Error saving unit images: {e}")
            if cursor:
                cursor.rollback()
            return False
        finally:
            if cursor:
                cursor.close()

    def get_product_images(self, product_id: int) -> List[Dict[str, Any]]:
        cursor = None
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT id, product_image as url, caption, image_type, created_at
                FROM fc_rental_photos
                WHERE product_id = %s AND status = 'Active'
                ORDER BY created_at ASC
            """,
                (product_id,),
            )
            return cursor.fetchall()
        except Error as e:
            logger.error(f"Error fetching product images: {e}")
            return []
        finally:
            if cursor:
                cursor.close()

    def get_unit_images(self, unit_id: int) -> List[Dict[str, Any]]:
        cursor = None
        try:
            cursor = self.connection.cursor(dictionary=True)
            cursor.execute(
                """
                SELECT id, product_image as url, caption, image_type, created_at
                FROM fc_rental_photos
                WHERE product_id = %s AND status = 'Active'
                ORDER BY created_at ASC
            """,
                (unit_id,),
            )
            return cursor.fetchall()
        except Error as e:
            logger.error(f"Error fetching unit images: {e}")
            return []
        finally:
            if cursor:
                cursor.close()

    def delete_image(self, image_id: int) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()
            cursor.execute("DELETE FROM fc_rental_photos WHERE id = %s", (image_id,))
            deleted_count = cursor.rowcount
            cursor.close()
            return deleted_count > 0
        except Error as e:
            logger.error(f"Error deleting image {image_id}: {e}")
            raise

    def delete_product_images(self, product_id: int) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "DELETE FROM fc_rental_photos WHERE product_id = %s", (product_id,)
            )
            deleted_count = cursor.rowcount
            cursor.close()
            return deleted_count > 0
        except Error as e:
            logger.error(f"Error deleting product images for {product_id}: {e}")
            raise

    def delete_unit_images(self, unit_id: int) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()
            # Since fc_rental_photos doesn't have unit_id, we need to find the product_id first
            # For now, we'll use a different approach - delete by product_id if available
            # This is a limitation of the current schema
            cursor.execute(
                "DELETE FROM fc_rental_photos WHERE product_id = %s", (unit_id,)
            )
            deleted_count = cursor.rowcount
            cursor.close()
            return deleted_count > 0
        except Error as e:
            logger.error(f"Error deleting unit images for {unit_id}: {e}")
            raise

    def fetch_availability_calendar(self, product_id: int) -> Dict[str, Any]:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor(dictionary=True)

            # Get units for this product
            cursor.execute(
                """
                SELECT id as unit_id, unit_name
                FROM fc_product_units
                WHERE product_id = %s
            """,
                (product_id,),
            )
            units = cursor.fetchall()

            if not units:
                return {"availability": []}

            availability_data = []

            for unit in units:
                unit_id = unit["unit_id"]
                # unit_name available from unit["unit_name"] if needed

                # Get schedule data for this unit
                cursor.execute(
                    """
                    SELECT data FROM fc_units_schedule_v2
                    WHERE product_id = %s AND unit_id = %s
                """,
                    (product_id, unit_id),
                )
                schedule_row = cursor.fetchone()

                if (
                    schedule_row
                    and schedule_row["data"]
                    and schedule_row["data"].strip()
                ):
                    import json

                    schedule_data = json.loads(schedule_row["data"])

                    # Generate 90 days of availability data
                    daily_schedule = self._generate_daily_availability(schedule_data)

                    availability_data.append(
                        {"unit_id": str(unit_id), "schedule": [daily_schedule]}
                    )
                else:
                    # Generate default availability if no data exists
                    daily_schedule = self._generate_default_availability()
                    availability_data.append(
                        {"unit_id": str(unit_id), "schedule": [daily_schedule]}
                    )

            return {
                "statusCode": 200,
                "message": "calendar loaded successfully.",
                "data": {"availability": availability_data},
            }

        except Error as e:
            logger.error(f"Error fetching availability calendar: {e}")
            return []
        finally:
            if cursor:
                cursor.close()

    def _generate_daily_availability(
        self, schedule_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        import time
        from datetime import datetime, timedelta

        daily_schedule = {}
        today = datetime.now().date()

        # Get availability ranges from schedule data
        availability_ranges = schedule_data.get("availability", [])

        # Generate 90 days of data
        for i in range(90):
            current_date = today + timedelta(days=i)
            date_str = current_date.strftime("%Y-%m-%d")

            # Find matching availability range for this date
            price = "0.00"
            status = "booked"  # Default to "booked" instead of "unavailable"

            for range_data in availability_ranges:
                start_date = datetime.strptime(
                    range_data.get("date_start", ""), "%Y-%m-%d"
                ).date()
                end_date = datetime.strptime(
                    range_data.get("date_end", ""), "%Y-%m-%d"
                ).date()

                if start_date <= current_date <= end_date:
                    price = str(range_data.get("price", "0.00"))
                    status = range_data.get("status", "available")
                    break

            # Generate daily entry based on status
            if status == "available":
                daily_schedule[date_str] = {
                    "status": "available",
                    "price": price,
                    "available": "",
                    "bind": 0,
                    "info": "",
                    "notes": "",
                    "promo": 0,
                    "saved_at": int(time.time()),
                }
            else:  # booked status
                daily_schedule[date_str] = {
                    "status": "booked",
                    "available": "",
                    "bind": 0,
                    "info": "",
                    "notes": "",
                    "promo": 0,
                    "price": 0,
                    "class": " one_event_day first_event_day last_event_day",
                    "event": {
                        "summary": "Not available for bookings",
                        "event_days": 1,
                        "title": "Not available for bookings",
                    },
                }

        return daily_schedule

    def _generate_default_availability(self) -> Dict[str, Any]:
        from datetime import datetime, timedelta

        daily_schedule = {}
        today = datetime.now().date()

        # Generate 90 days of default booked data (as per document.txt format)
        for i in range(90):
            current_date = today + timedelta(days=i)
            date_str = current_date.strftime("%Y-%m-%d")

            daily_schedule[date_str] = {
                "status": "booked",
                "available": "",
                "bind": 0,
                "info": "",
                "notes": "",
                "promo": 0,
                "price": 0,
                "class": " one_event_day first_event_day last_event_day",
                "event": {
                    "summary": "Not available for bookings",
                    "event_days": 1,
                    "title": "Not available for bookings",
                },
            }

        return daily_schedule

    def publish_product(self, product_id: int, status: str) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE fc_product SET status = %s WHERE id = %s", (status, product_id)
            )
            success = cursor.rowcount > 0
            cursor.close()
            return success
        except Error as e:
            logger.error(f"Error publishing product {product_id}: {e}")
            raise

    def image_sorting(self, image_id: int, product_id: int) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()
            # For now, just verify the image exists and return success
            # In a real implementation, you'd add a sort_order column or use a
            # different approach
            cursor.execute(
                "SELECT id FROM fc_rental_photos WHERE id = %s AND product_id = %s",
                (image_id, product_id),
            )
            exists = cursor.fetchone() is not None
            cursor.close()
            return exists
        except Error as e:
            logger.error(f"Error updating image sorting: {e}")
            raise

    def set_image_priority(
        self, product_id: int, images: List[str], units: List[Dict[str, Any]]
    ) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()

            # For now, just verify the images exist and return success
            # In a real implementation, you'd add a sort_order column or use a
            # different approach
            for image_id in images:
                cursor.execute(
                    "SELECT id FROM fc_rental_photos WHERE id = %s AND product_id = %s",
                    (image_id, product_id),
                )
                if not cursor.fetchone():
                    cursor.close()
                    return False

            # Check unit images
            for unit in units:
                unit_images = unit.get("images", [])
                for image_id in unit_images:
                    cursor.execute(
                        "SELECT id FROM fc_rental_photos WHERE id = %s AND product_id = %s",
                        (image_id, product_id),
                    )
                    if not cursor.fetchone():
                        cursor.close()
                        return False

            cursor.close()
            return True
        except Error as e:
            logger.error(f"Error setting image priority: {e}")
            raise

    def update_product_status(self, product_id: int, status: str) -> bool:
        self._ensure_connection()
        try:
            cursor = self.connection.cursor()
            cursor.execute(
                "UPDATE fc_product SET status = %s WHERE id = %s", (status, product_id)
            )
            success = cursor.rowcount > 0
            cursor.close()
            return success
        except Error as e:
            logger.error(f"Error updating product status: {e}")
            raise
