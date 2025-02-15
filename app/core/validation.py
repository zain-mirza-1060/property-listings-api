"""Centralized Input Validation Module.

Features:
- API input payload validation
- Configuration validation (from Parameter Store)
- Environment variable validation
- External service response validation
- Clear, actionable validation failure messages
- Reusable validation rules and patterns
"""

import os
import re
from datetime import datetime
from decimal import Decimal
from typing import Any, Callable, Dict, List, Optional, Pattern, Set, Tuple, Type, Union

from pydantic import BaseModel
from pydantic import ValidationError as PydanticValidationError

from .exceptions import ConfigurationError, ValidationError
from .logging import get_logger

logger = get_logger(__name__)


class ValidationRule:
    """Base class for validation rules."""

    def __init__(self, message: Optional[str] = None):
        self.custom_message = message

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        """Validate a value.

        Returns:
            Tuple of (is_valid, error_message)
        """
        raise NotImplementedError

    def get_message(self, field_name: str, default: str) -> str:
        """Get error message, using custom if provided."""
        return self.custom_message or default


class Required(ValidationRule):
    """Validates that a value is not None or empty."""

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is None:
            return False, self.get_message(field_name, f"'{field_name}' is required")

        if isinstance(value, str) and not value.strip():
            return False, self.get_message(
                field_name, f"'{field_name}' cannot be empty"
            )

        if isinstance(value, (list, dict)) and len(value) == 0:
            return False, self.get_message(
                field_name, f"'{field_name}' cannot be empty"
            )

        return True, None


class TypeCheck(ValidationRule):
    """Validates that a value is of the expected type."""

    def __init__(
        self,
        expected_type: Union[Type, Tuple[Type, ...]],
        message: Optional[str] = None,
    ):
        super().__init__(message)
        self.expected_type = expected_type

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and not isinstance(value, self.expected_type):
            type_name = (
                self.expected_type.__name__
                if isinstance(self.expected_type, type)
                else str(self.expected_type)
            )
            return False, self.get_message(
                field_name, f"'{field_name}' must be of type {type_name}"
            )
        return True, None


class MinLength(ValidationRule):
    """Validates minimum length for strings and collections."""

    def __init__(self, min_length: int, message: Optional[str] = None):
        super().__init__(message)
        self.min_length = min_length

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and hasattr(value, "__len__"):
            if len(value) < self.min_length:
                return False, self.get_message(
                    field_name,
                    f"'{field_name}' must have at least {self.min_length} characters/items",
                )
        return True, None


class MaxLength(ValidationRule):
    """Validates maximum length for strings and collections."""

    def __init__(self, max_length: int, message: Optional[str] = None):
        super().__init__(message)
        self.max_length = max_length

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and hasattr(value, "__len__"):
            if len(value) > self.max_length:
                return False, self.get_message(
                    field_name,
                    f"'{field_name}' must have at most {self.max_length} characters/items",
                )
        return True, None


class Range(ValidationRule):
    """Validates that a numeric value is within a range."""

    def __init__(
        self,
        min_value: Optional[Union[int, float]] = None,
        max_value: Optional[Union[int, float]] = None,
        message: Optional[str] = None,
    ):
        super().__init__(message)
        self.min_value = min_value
        self.max_value = max_value

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and isinstance(value, (int, float, Decimal)):
            if self.min_value is not None and value < self.min_value:
                return False, self.get_message(
                    field_name, f"'{field_name}' must be at least {self.min_value}"
                )
            if self.max_value is not None and value > self.max_value:
                return False, self.get_message(
                    field_name, f"'{field_name}' must be at most {self.max_value}"
                )
        return True, None


class Pattern(ValidationRule):
    """Validates that a string matches a regex pattern."""

    def __init__(
        self,
        pattern: Union[str, Pattern],
        message: Optional[str] = None,
        pattern_description: Optional[str] = None,
    ):
        super().__init__(message)
        self.pattern = re.compile(pattern) if isinstance(pattern, str) else pattern
        self.pattern_description = pattern_description or "expected format"

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and isinstance(value, str):
            if not self.pattern.match(value):
                return False, self.get_message(
                    field_name,
                    f"'{field_name}' must match {self.pattern_description}",
                )
        return True, None


class OneOf(ValidationRule):
    """Validates that a value is one of the allowed values."""

    def __init__(
        self, allowed_values: Union[List, Set, Tuple], message: Optional[str] = None
    ):
        super().__init__(message)
        self.allowed_values = set(allowed_values)

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and value not in self.allowed_values:
            return False, self.get_message(
                field_name,
                f"'{field_name}' must be one of: {', '.join(str(v) for v in self.allowed_values)}",
            )
        return True, None


class Email(ValidationRule):
    """Validates email format."""

    EMAIL_PATTERN = re.compile(r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$")

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and isinstance(value, str):
            if not self.EMAIL_PATTERN.match(value):
                return False, self.get_message(
                    field_name, f"'{field_name}' must be a valid email address"
                )
        return True, None


class URL(ValidationRule):
    """Validates URL format."""

    URL_PATTERN = re.compile(
        r"^https?://(?:[-\w.]|(?:%[\da-fA-F]{2}))+(?::\d+)?(?:/[^\s]*)?$"
    )

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and isinstance(value, str):
            if not self.URL_PATTERN.match(value):
                return False, self.get_message(
                    field_name, f"'{field_name}' must be a valid URL"
                )
        return True, None


class DateFormat(ValidationRule):
    """Validates date string format."""

    def __init__(self, date_format: str = "%Y-%m-%d", message: Optional[str] = None):
        super().__init__(message)
        self.date_format = date_format

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and isinstance(value, str):
            try:
                datetime.strptime(value, self.date_format)
            except ValueError:
                return False, self.get_message(
                    field_name,
                    f"'{field_name}' must be in format {self.date_format}",
                )
        return True, None


class Custom(ValidationRule):
    """Custom validation using a callable."""

    def __init__(self, validator: Callable[[Any], bool], message: str):
        super().__init__(message)
        self.validator = validator

    def validate(self, value: Any, field_name: str) -> Tuple[bool, Optional[str]]:
        if value is not None and not self.validator(value):
            return False, self.get_message(field_name, self.custom_message)
        return True, None


class InputValidator:
    """Centralized input validator for API payloads.

    Usage:
        validator = InputValidator()
        validator.add_field("email", [Required(), Email()])
        validator.add_field("age", [TypeCheck(int), Range(0, 150)])
        errors = validator.validate(data)
    """

    def __init__(self):
        self._rules: Dict[str, List[ValidationRule]] = {}
        self._nested_validators: Dict[str, "InputValidator"] = {}

    def add_field(
        self, field_name: str, rules: List[ValidationRule]
    ) -> "InputValidator":
        """Add validation rules for a field."""
        self._rules[field_name] = rules
        return self

    def add_nested(
        self, field_name: str, validator: "InputValidator"
    ) -> "InputValidator":
        """Add a nested validator for complex objects."""
        self._nested_validators[field_name] = validator
        return self

    def validate(
        self, data: Dict[str, Any], raise_on_error: bool = True
    ) -> List[Dict[str, Any]]:
        """Validate input data against defined rules.

        Args:
            data: Dictionary of data to validate
            raise_on_error: Whether to raise ValidationError on failure

        Returns:
            List of error dictionaries if raise_on_error is False

        Raises:
            ValidationError: If validation fails and raise_on_error is True
        """
        errors = []

        # Validate each field
        for field_name, rules in self._rules.items():
            value = data.get(field_name)

            for rule in rules:
                is_valid, error_message = rule.validate(value, field_name)
                if not is_valid:
                    errors.append(
                        {
                            "field": field_name,
                            "message": error_message,
                            "code": type(rule).__name__.upper(),
                        }
                    )
                    break  # Stop at first error for this field

        # Validate nested objects
        for field_name, nested_validator in self._nested_validators.items():
            nested_data = data.get(field_name)
            if nested_data and isinstance(nested_data, dict):
                nested_errors = nested_validator.validate(
                    nested_data, raise_on_error=False
                )
                for error in nested_errors:
                    error["field"] = f"{field_name}.{error['field']}"
                    errors.append(error)
            elif nested_data and isinstance(nested_data, list):
                for idx, item in enumerate(nested_data):
                    if isinstance(item, dict):
                        nested_errors = nested_validator.validate(
                            item, raise_on_error=False
                        )
                        for error in nested_errors:
                            error["field"] = f"{field_name}[{idx}].{error['field']}"
                            errors.append(error)

        if errors and raise_on_error:
            raise ValidationError(
                message="Validation failed",
                field_errors=errors,
            )

        return errors


class ConfigValidator:
    """Validator for configuration from Parameter Store or other sources."""

    def __init__(self, config_source: str = "parameter_store"):
        self.config_source = config_source
        self._required_keys: Set[str] = set()
        self._type_requirements: Dict[str, Type] = {}
        self._validators: Dict[str, List[ValidationRule]] = {}

    def require(
        self,
        key: str,
        expected_type: Optional[Type] = None,
        rules: Optional[List[ValidationRule]] = None,
    ) -> "ConfigValidator":
        """Define a required configuration key."""
        self._required_keys.add(key)
        if expected_type:
            self._type_requirements[key] = expected_type
        if rules:
            self._validators[key] = rules
        return self

    def validate(
        self, config: Dict[str, Any], raise_on_error: bool = True
    ) -> List[Dict[str, Any]]:
        """Validate configuration dictionary.

        Args:
            config: Configuration dictionary to validate
            raise_on_error: Whether to raise ConfigurationError on failure

        Returns:
            List of error dictionaries if raise_on_error is False

        Raises:
            ConfigurationError: If validation fails and raise_on_error is True
        """
        errors = []

        # Check required keys
        for key in self._required_keys:
            if key not in config or config[key] is None:
                errors.append(
                    {
                        "key": key,
                        "message": f"Required configuration '{key}' is missing",
                        "source": self.config_source,
                    }
                )

        # Check types
        for key, expected_type in self._type_requirements.items():
            if key in config and config[key] is not None:
                if not isinstance(config[key], expected_type):
                    errors.append(
                        {
                            "key": key,
                            "message": f"Configuration '{key}' must be of type {expected_type.__name__}",
                            "source": self.config_source,
                            "actual_type": type(config[key]).__name__,
                        }
                    )

        # Run custom validators
        for key, rules in self._validators.items():
            if key in config:
                value = config[key]
                for rule in rules:
                    is_valid, error_message = rule.validate(value, key)
                    if not is_valid:
                        errors.append(
                            {
                                "key": key,
                                "message": error_message,
                                "source": self.config_source,
                            }
                        )

        if errors:
            logger.error(
                "Configuration validation failed",
                event="config_validation_error",
                source=self.config_source,
                error_count=len(errors),
                errors=errors,
            )

            if raise_on_error:
                raise ConfigurationError(
                    message=f"Configuration validation failed: {len(errors)} error(s)",
                    details={"errors": errors, "source": self.config_source},
                )

        return errors


class EnvValidator:
    """Validator for environment variables."""

    def __init__(self):
        self._required_vars: Dict[str, Dict[str, Any]] = {}

    def require(
        self,
        var_name: str,
        expected_type: Type = str,
        default: Optional[Any] = None,
        rules: Optional[List[ValidationRule]] = None,
    ) -> "EnvValidator":
        """Define a required environment variable."""
        self._required_vars[var_name] = {
            "type": expected_type,
            "default": default,
            "rules": rules or [],
        }
        return self

    def validate(
        self, raise_on_error: bool = True
    ) -> Tuple[Dict[str, Any], List[Dict[str, Any]]]:
        """Validate environment variables and return parsed values.

        Returns:
            Tuple of (parsed_values, errors)

        Raises:
            ConfigurationError: If validation fails and raise_on_error is True
        """
        errors = []
        parsed_values = {}

        for var_name, config in self._required_vars.items():
            raw_value = os.environ.get(var_name)

            # Check if required
            if raw_value is None:
                if config["default"] is not None:
                    parsed_values[var_name] = config["default"]
                else:
                    errors.append(
                        {
                            "variable": var_name,
                            "message": f"Required environment variable '{var_name}' is not set",
                        }
                    )
                continue

            # Parse type
            try:
                expected_type = config["type"]
                if expected_type == bool:
                    parsed_value = raw_value.lower() in ("true", "1", "yes", "on")
                elif expected_type == int:
                    parsed_value = int(raw_value)
                elif expected_type == float:
                    parsed_value = float(raw_value)
                elif expected_type == list:
                    import json

                    parsed_value = json.loads(raw_value)
                else:
                    parsed_value = raw_value

                parsed_values[var_name] = parsed_value

            except (ValueError, TypeError) as e:
                errors.append(
                    {
                        "variable": var_name,
                        "message": f"Environment variable '{var_name}' has invalid type: {e}",
                        "expected_type": expected_type.__name__,
                    }
                )
                continue

            # Run validation rules
            for rule in config["rules"]:
                is_valid, error_message = rule.validate(parsed_value, var_name)
                if not is_valid:
                    errors.append({"variable": var_name, "message": error_message})

        if errors:
            logger.error(
                "Environment variable validation failed",
                event="env_validation_error",
                error_count=len(errors),
                errors=errors,
            )

            if raise_on_error:
                raise ConfigurationError(
                    message=f"Environment validation failed: {len(errors)} error(s)",
                    details={"errors": errors},
                )

        return parsed_values, errors


class ExternalResponseValidator:
    """Validator for responses from external services."""

    def __init__(self, service_name: str):
        self.service_name = service_name
        self._schema: Optional[Type[BaseModel]] = None
        self._required_fields: Set[str] = set()
        self._custom_validators: Dict[str, Callable[[Any], bool]] = {}

    def set_schema(self, schema: Type[BaseModel]) -> "ExternalResponseValidator":
        """Set Pydantic schema for response validation."""
        self._schema = schema
        return self

    def require_field(self, field_name: str) -> "ExternalResponseValidator":
        """Add required field."""
        self._required_fields.add(field_name)
        return self

    def add_validator(
        self, field_name: str, validator: Callable[[Any], bool], message: str
    ) -> "ExternalResponseValidator":
        """Add custom field validator."""
        self._custom_validators[field_name] = (validator, message)
        return self

    def validate(
        self, response: Any, raise_on_error: bool = True
    ) -> Tuple[Any, List[Dict[str, Any]]]:
        """Validate external service response.

        Returns:
            Tuple of (validated_response, errors)
        """
        errors = []

        if response is None:
            errors.append(
                {
                    "service": self.service_name,
                    "message": "Response is None",
                }
            )
            if raise_on_error:
                from .exceptions import ExternalServiceError

                raise ExternalServiceError(
                    message=f"Invalid response from {self.service_name}: Response is None",
                    service_name=self.service_name,
                )
            return None, errors

        # If we have a Pydantic schema, validate against it
        if self._schema:
            try:
                if isinstance(response, dict):
                    validated = self._schema(**response)
                    response = validated
                elif isinstance(response, self._schema):
                    validated = response
                else:
                    errors.append(
                        {
                            "service": self.service_name,
                            "message": f"Response must be dict or {self._schema.__name__}",
                        }
                    )
            except PydanticValidationError as e:
                for error in e.errors():
                    errors.append(
                        {
                            "service": self.service_name,
                            "field": ".".join(str(loc) for loc in error["loc"]),
                            "message": error["msg"],
                        }
                    )

        # Check required fields for dict responses
        if isinstance(response, dict):
            for field in self._required_fields:
                if field not in response or response[field] is None:
                    errors.append(
                        {
                            "service": self.service_name,
                            "field": field,
                            "message": f"Required field '{field}' is missing in response",
                        }
                    )

            # Run custom validators
            for field, (validator, message) in self._custom_validators.items():
                if field in response and not validator(response[field]):
                    errors.append(
                        {
                            "service": self.service_name,
                            "field": field,
                            "message": message,
                        }
                    )

        if errors:
            logger.warning(
                f"External response validation failed for {self.service_name}",
                event="external_response_validation_error",
                service=self.service_name,
                error_count=len(errors),
                errors=errors,
            )

            if raise_on_error:
                from .exceptions import ExternalServiceError

                raise ExternalServiceError(
                    message=f"Invalid response from {self.service_name}",
                    service_name=self.service_name,
                    details={"errors": errors},
                )

        return response, errors


# Convenience functions for common validation patterns
def validate_api_payload(
    payload: Dict[str, Any],
    required_fields: Optional[List[str]] = None,
    field_rules: Optional[Dict[str, List[ValidationRule]]] = None,
) -> List[Dict[str, Any]]:
    """Quick validation of API payload.

    Args:
        payload: Data to validate
        required_fields: List of required field names
        field_rules: Dictionary of field names to validation rules

    Returns:
        List of validation errors (empty if valid)

    Raises:
        ValidationError: If validation fails
    """
    validator = InputValidator()

    if required_fields:
        for field in required_fields:
            validator.add_field(field, [Required()])

    if field_rules:
        for field, rules in field_rules.items():
            validator.add_field(field, rules)

    return validator.validate(payload, raise_on_error=True)


def validate_config(
    config: Dict[str, Any],
    required_keys: List[str],
    source: str = "config",
) -> None:
    """Quick validation of configuration.

    Args:
        config: Configuration dictionary
        required_keys: List of required key names
        source: Source name for error messages

    Raises:
        ConfigurationError: If validation fails
    """
    validator = ConfigValidator(config_source=source)
    for key in required_keys:
        validator.require(key)
    validator.validate(config)


def validate_env_vars(
    required_vars: List[str],
    optional_vars: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """Quick validation of environment variables.

    Args:
        required_vars: List of required variable names
        optional_vars: Dict of optional variable names with defaults

    Returns:
        Dictionary of parsed environment variables

    Raises:
        ConfigurationError: If validation fails
    """
    validator = EnvValidator()

    for var in required_vars:
        validator.require(var)

    if optional_vars:
        for var, default in optional_vars.items():
            validator.require(var, default=default)

    parsed, _ = validator.validate()
    return parsed


def validate_external_response(
    response: Any,
    service_name: str,
    required_fields: Optional[List[str]] = None,
    schema: Optional[Type[BaseModel]] = None,
) -> Any:
    """Quick validation of external service response.

    Args:
        response: Response to validate
        service_name: Name of external service
        required_fields: List of required field names
        schema: Optional Pydantic schema

    Returns:
        Validated response

    Raises:
        ExternalServiceError: If validation fails
    """
    validator = ExternalResponseValidator(service_name)

    if schema:
        validator.set_schema(schema)

    if required_fields:
        for field in required_fields:
            validator.require_field(field)

    validated, _ = validator.validate(response)
    return validated
