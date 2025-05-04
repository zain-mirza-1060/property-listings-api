CREATE_BOOTSTRAP_CACHE_TABLE = """
CREATE TABLE IF NOT EXISTS lnp_bootstrap_cache (
  id INT PRIMARY KEY,
  version VARCHAR(64) NOT NULL DEFAULT 'v1',
  refreshed_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,

  -- Core sections
  currencies JSON NOT NULL,
  fee_types JSON NOT NULL,
  product_currencies JSON NOT NULL,
  property_types JSON NOT NULL,
  bed_types JSON NOT NULL,
  house_rules JSON NOT NULL,
  amenities JSON NOT NULL,
  facilities JSON NOT NULL,
  languages JSON NOT NULL,
  countries JSON NOT NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;
"""


SEED_BOOTSTRAP_CACHE = """
INSERT INTO lnp_bootstrap_cache (
  id, version, refreshed_at,
  currencies, fee_types, product_currencies, property_types, bed_types,
  house_rules, amenities, facilities, languages, countries
)
SELECT 1, 'v1', NOW(),
    JSON_ARRAY(), JSON_ARRAY(), JSON_ARRAY(), JSON_ARRAY(), JSON_ARRAY(),
    JSON_ARRAY(), JSON_ARRAY(), JSON_ARRAY(), JSON_ARRAY(), JSON_ARRAY()
WHERE NOT EXISTS (SELECT 1 FROM lnp_bootstrap_cache WHERE id = 1);
"""

REFRESH_CACHE_PROCEDURE = """
DROP PROCEDURE IF EXISTS sp_refresh_bootstrap_cache;

CREATE PROCEDURE sp_refresh_bootstrap_cache()
BEGIN
  UPDATE lnp_bootstrap_cache SET

    -- Bed Types
    bed_types = COALESCE((
      SELECT JSON_ARRAYAGG(
        JSON_OBJECT(
          'id', bt.id,
          'name', bt.name
        )
      )
      FROM fc_bed_types bt
    ), JSON_ARRAY()),

    -- Fee Types
    fee_types = COALESCE((
      SELECT JSON_ARRAYAGG(
        JSON_OBJECT(
          'id', ft.id,
          'name', ft.name
        )
      )
      FROM fc_fee_types ft
    ), JSON_ARRAY()),

    -- Currencies
    currencies = COALESCE((
      SELECT JSON_ARRAYAGG(
        JSON_OBJECT(
          'id', c.id,
          'long', c.currency_name,
          'short', c.currency_type,
          'symbol', c.currency_symbols,
          'featured', 0
        )
      )
      FROM fc_currency c
    ), JSON_ARRAY()),

    -- Product Currencies
    product_currencies = COALESCE((
      SELECT JSON_ARRAYAGG(
        JSON_OBJECT(
          'long', c.currency_name,
          'short', c.currency_type,
          'symbol', c.currency_symbols
        )
      )
      FROM fc_currency c
    ), JSON_ARRAY()),

    -- Property Types with nested sub & child
    property_types = COALESCE((
      SELECT JSON_ARRAYAGG(
        JSON_OBJECT(
          'id', pt.id,
          'name', pt.name,
          'description', pt.description,
          'image', pt.image,
          'is_selected', 'no',
          'sub_property_type', (
            SELECT COALESCE(JSON_ARRAYAGG(
              JSON_OBJECT(
                'id', spt.id,
                'name', spt.name,
                'description', spt.description,
                'image', spt.image,
                'is_selected', 'no',
                'sub_property_type', (
                  SELECT COALESCE(JSON_ARRAYAGG(
                    JSON_OBJECT(
                      'id', cspt.id,
                      'name', cspt.name,
                      'description', cspt.description,
                      'image', cspt.image,
                      'is_selected', 'no'
                    )
                  ), JSON_ARRAY())
                  FROM fc_property_type_relation rel
                  JOIN fc_sub_property_types cspt
                    ON cspt.name = rel.sub_property_type
                  WHERE rel.main_property_type = spt.name
                )
              )
            ), JSON_ARRAY())
            FROM fc_sub_property_types spt
            WHERE spt.main_property_type_id = pt.id
              AND spt.status = 'Active'
          )
        )
      )
      FROM fc_property_types pt
      WHERE pt.status = 'Active'
    ), JSON_ARRAY()),

    -- House Rules
    house_rules = COALESCE((
      SELECT JSON_ARRAYAGG(
        JSON_OBJECT(
          'id', hr.id,
          'rule_name', hr.rules,
          'is_selected', 'no',
          'is_user_added', CASE WHEN hr.user_id > 0 THEN 1 ELSE 0 END
        )
      )
      FROM fc_house_rules hr
    ), JSON_ARRAY()),

    -- Amenities grouped by category
    amenities = COALESCE((
      SELECT JSON_ARRAYAGG(
        JSON_OBJECT(
          'id', cats.category_id,
          'name', CONCAT('Category ', cats.category_id),
          'items', (
            SELECT JSON_ARRAYAGG(
              JSON_OBJECT(
                'id', lv.id,
                'name', lv.list_value,
                'is_selected', 'no'
              )
            )
            FROM fc_list_values lv
            WHERE lv.category_id = cats.category_id
              AND lv.status = 'Active'
          )
        )
      )
      FROM (
        SELECT DISTINCT category_id
        FROM fc_list_values
        WHERE status = 'Active'
      ) cats
    ), JSON_ARRAY()),

    -- Facilities
    facilities = JSON_OBJECT(
      'currency', NULL,
      'categories', COALESCE((
        SELECT JSON_ARRAYAGG(
          JSON_OBJECT(
            'id', cats.category_id,
            'name', CONCAT('Category ', cats.category_id),
            'items', (
              SELECT JSON_ARRAYAGG(
                JSON_OBJECT(
                  'id', lv.id,
                  'name', lv.list_value,
                  'is_selected', 'no',
                  'extra_charges', NULL
                )
              )
              FROM fc_list_values lv
              WHERE lv.category_id = cats.category_id
                AND lv.status = 'Active'
            )
          )
        )
        FROM (
          SELECT DISTINCT category_id
          FROM fc_list_values
          WHERE status = 'Active'
        ) cats
      ), JSON_ARRAY())
    ),

    -- Languages
    languages = COALESCE((
      SELECT JSON_ARRAYAGG(
        JSON_OBJECT(
          'id', l.id,
          'code', l.lang_code,
          'name', l.name
        )
      )
      FROM fc_languages l
    ), JSON_ARRAY()),

    -- Countries
    countries = COALESCE((
      SELECT JSON_ARRAYAGG(
        JSON_OBJECT(
          'id', c.id,
          'code', c.country_code,
          'name', c.name
        )
      )
      FROM fc_country c
    ), JSON_ARRAY()),

    refreshed_at = NOW()
  WHERE id = 1;
END
"""
