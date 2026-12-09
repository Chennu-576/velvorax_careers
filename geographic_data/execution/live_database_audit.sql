-- Read-only live Supabase geographic audit.
BEGIN READ ONLY;

SELECT current_database() AS database_name, current_user AS database_user,
       inet_server_addr()::text AS server_address;

SELECT 'countries' AS table_name, count(*) AS total,
       count(*) FILTER (WHERE is_active) AS active,
       count(*) FILTER (WHERE NOT is_active) AS inactive
FROM countries
UNION ALL
SELECT 'states_provinces', count(*), count(*) FILTER (WHERE is_active),
       count(*) FILTER (WHERE NOT is_active) FROM states_provinces
UNION ALL
SELECT 'districts', count(*), count(*) FILTER (WHERE is_active),
       count(*) FILTER (WHERE NOT is_active) FROM districts
UNION ALL
SELECT 'cities_towns', count(*), count(*) FILTER (WHERE is_active),
       count(*) FILTER (WHERE NOT is_active) FROM cities_towns
UNION ALL
SELECT 'mandals_tehsils', count(*), count(*) FILTER (WHERE is_active),
       count(*) FILTER (WHERE NOT is_active) FROM mandals_tehsils
UNION ALL
SELECT 'postal_codes', count(*), NULL, NULL FROM postal_codes;

SELECT c.id, c.name, c.iso2, c.iso3, c.is_active
FROM countries c
ORDER BY c.name;

SELECT c.iso2, c.name AS country_name, s.id AS state_id, s.name AS state_name,
       s.code, s.is_active
FROM states_provinces s
JOIN countries c ON c.id = s.country_id
ORDER BY c.iso2, s.name;

SELECT c.iso2, s.name AS state_name, d.id AS district_id, d.name AS district_name,
       d.is_active
FROM districts d
JOIN states_provinces s ON s.id = d.state_id
JOIN countries c ON c.id = s.country_id
ORDER BY c.iso2, s.name, d.name;

SELECT 'state_country_orphans' AS check_name, count(*) AS rows
FROM states_provinces s LEFT JOIN countries c ON c.id = s.country_id
WHERE c.id IS NULL
UNION ALL
SELECT 'district_state_orphans', count(*)
FROM districts d LEFT JOIN states_provinces s ON s.id = d.state_id
WHERE s.id IS NULL
UNION ALL
SELECT 'city_state_orphans', count(*)
FROM cities_towns t LEFT JOIN states_provinces s ON s.id = t.state_id
WHERE s.id IS NULL
UNION ALL
SELECT 'city_district_orphans', count(*)
FROM cities_towns t LEFT JOIN districts d ON d.id = t.district_id
WHERE t.district_id IS NOT NULL AND d.id IS NULL
UNION ALL
SELECT 'mandal_district_orphans', count(*)
FROM mandals_tehsils m LEFT JOIN districts d ON d.id = m.district_id
WHERE d.id IS NULL
UNION ALL
SELECT 'postal_city_orphans', count(*)
FROM postal_codes p LEFT JOIN cities_towns t ON t.id = p.city_id
WHERE p.city_id IS NOT NULL AND t.id IS NULL
UNION ALL
SELECT 'postal_district_orphans', count(*)
FROM postal_codes p LEFT JOIN districts d ON d.id = p.district_id
WHERE p.district_id IS NOT NULL AND d.id IS NULL
UNION ALL
SELECT 'postal_mandal_orphans', count(*)
FROM postal_codes p LEFT JOIN mandals_tehsils m ON m.id = p.mandal_id
WHERE p.mandal_id IS NOT NULL AND m.id IS NULL;

WITH normalized AS (
  SELECT s.country_id, lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) AS name_key,
         count(*) AS duplicate_count
  FROM states_provinces s
  GROUP BY s.country_id, lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g'))
  HAVING count(*) > 1
)
SELECT 'duplicate_states' AS check_name, count(*) AS duplicate_groups
FROM normalized
UNION ALL
SELECT 'duplicate_districts', count(*) FROM (
  SELECT d.state_id, lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g'))
  FROM districts d
  GROUP BY d.state_id, lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g'))
  HAVING count(*) > 1
) x
UNION ALL
SELECT 'duplicate_cities', count(*) FROM (
  SELECT t.state_id, t.district_id, lower(regexp_replace(trim(t.name), '[^[:alnum:]]', '', 'g'))
  FROM cities_towns t
  GROUP BY t.state_id, t.district_id, lower(regexp_replace(trim(t.name), '[^[:alnum:]]', '', 'g'))
  HAVING count(*) > 1
) x
UNION ALL
SELECT 'duplicate_mandals', count(*) FROM (
  SELECT m.district_id, lower(regexp_replace(trim(m.name), '[^[:alnum:]]', '', 'g'))
  FROM mandals_tehsils m
  GROUP BY m.district_id, lower(regexp_replace(trim(m.name), '[^[:alnum:]]', '', 'g'))
  HAVING count(*) > 1
) x;

SELECT d.id, d.name, d.is_active,
       (SELECT count(*) FROM cities_towns t WHERE t.district_id = d.id) AS city_count,
       (SELECT count(*) FROM mandals_tehsils m WHERE m.district_id = d.id) AS mandal_count,
       (SELECT count(*) FROM postal_codes p WHERE p.district_id = d.id) AS postal_count,
       (SELECT count(*) FROM candidate_profiles cp WHERE cp.district_id = d.id) AS candidate_count
FROM districts d
JOIN states_provinces s ON s.id = d.state_id
JOIN countries c ON c.id = s.country_id
WHERE c.iso2 = 'IN' AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) IN ('andhrapradesh', 'telangana')
ORDER BY s.name, d.name;

SELECT count(*) AS candidate_profiles,
       count(*) FILTER (WHERE country_id IS NOT NULL) AS with_country_id,
       count(*) FILTER (WHERE state_id IS NOT NULL) AS with_state_id,
       count(*) FILTER (WHERE district_id IS NOT NULL) AS with_district_id,
       count(*) FILTER (WHERE city_id IS NOT NULL) AS with_city_id,
       count(*) FILTER (WHERE mandal_id IS NOT NULL) AS with_mandal_id,
       count(*) FILTER (WHERE postal_code_id IS NOT NULL) AS with_postal_id
FROM candidate_profiles;

SELECT
  count(*) FILTER (WHERE cp.country_id IS NOT NULL AND c.id IS NULL) AS invalid_country_refs,
  count(*) FILTER (WHERE cp.state_id IS NOT NULL AND s.id IS NULL) AS invalid_state_refs,
  count(*) FILTER (WHERE cp.district_id IS NOT NULL AND d.id IS NULL) AS invalid_district_refs,
  count(*) FILTER (WHERE cp.city_id IS NOT NULL AND t.id IS NULL) AS invalid_city_refs,
  count(*) FILTER (WHERE cp.mandal_id IS NOT NULL AND m.id IS NULL) AS invalid_mandal_refs,
  count(*) FILTER (WHERE cp.postal_code_id IS NOT NULL AND p.id IS NULL) AS invalid_postal_refs
FROM candidate_profiles cp
LEFT JOIN countries c ON c.id = cp.country_id
LEFT JOIN states_provinces s ON s.id = cp.state_id
LEFT JOIN districts d ON d.id = cp.district_id
LEFT JOIN cities_towns t ON t.id = cp.city_id
LEFT JOIN mandals_tehsils m ON m.id = cp.mandal_id
LEFT JOIN postal_codes p ON p.id = cp.postal_code_id;

ROLLBACK;
