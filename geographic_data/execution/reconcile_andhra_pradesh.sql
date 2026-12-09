-- Reconciles the 26 historical AP names to the current 28-name AEPOS register.
-- Preserves district IDs and all existing child/candidate relationships.
BEGIN;
SET LOCAL lock_timeout = '10s';
LOCK TABLE districts, cities_towns, mandals_tehsils, candidate_profiles IN SHARE ROW EXCLUSIVE MODE;
CREATE TEMP TABLE _ap_source_names (name text) ON COMMIT DROP;
INSERT INTO _ap_source_names (name) VALUES
('Alluri Sitharama Raju'), ('Anakapalli'), ('Ananthapur'), ('Annamayya'),
('Bapatla'), ('Chittoor'), ('Dr B R Ambedkar Konaseema'), ('East Godavari'),
('Eluru'), ('Guntur'), ('Kadapa'), ('Kakinada'), ('Krishna'), ('Kurnool'),
('Manyam'), ('Markapuram'), ('Nandyal'), ('Nellore'), ('NTR'), ('Palnadu'),
('Polavaram'), ('Prakasam'), ('Sri Balaji'), ('Srikakulam'), ('Sri Sathya Sai'),
('Visakhapatnam'), ('Vizianagaram'), ('West Godavari');

DO $$
DECLARE
  ap_state_id integer;
BEGIN
  SELECT s.id INTO ap_state_id
  FROM states_provinces s
  JOIN countries c ON c.id = s.country_id
  WHERE c.iso2 = 'IN'
    AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh';

  IF ap_state_id IS NULL THEN
    RAISE EXCEPTION 'Andhra Pradesh state record was not found';
  END IF;

  IF (SELECT count(*) FROM districts d WHERE d.state_id = ap_state_id) <> 26 THEN
    RAISE EXCEPTION 'Unexpected AP district count: expected 26 live legacy rows';
  END IF;

  IF (SELECT count(*) FROM districts d WHERE d.state_id = ap_state_id AND d.id IN (
    SELECT d2.id FROM districts d2 WHERE d2.state_id = ap_state_id
  )) <> 26 THEN
    RAISE EXCEPTION 'Unexpected AP district relationship';
  END IF;
END $$;

WITH ap AS (
  SELECT d.*
  FROM districts d
  JOIN states_provinces s ON s.id = d.state_id
  JOIN countries c ON c.id = s.country_id
  WHERE c.iso2 = 'IN'
    AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh'
),
mapping(old_key, new_name) AS (
  VALUES
    ('ananthapuramu', 'Ananthapur'),
    ('drbrambedkarkonaseema', 'Dr B R Ambedkar Konaseema'),
    ('ntrdistrict', 'NTR'),
    ('parvathipurammanyam', 'Manyam'),
    ('sripottisriramulunellore', 'Nellore'),
    ('tirupati', 'Sri Balaji'),
    ('ysrkadapa', 'Kadapa'),
    ('srisathyasai', 'Sri Satya Sai')
)
UPDATE districts d
SET name = m.new_name
FROM ap
JOIN mapping m
  ON lower(regexp_replace(trim(ap.name), '[^[:alnum:]]', '', 'g')) = m.old_key
WHERE d.id = ap.id;

INSERT INTO districts (state_id, name, is_active)
SELECT s.id, x.name, TRUE
FROM states_provinces s
JOIN countries c ON c.id = s.country_id
CROSS JOIN (
  VALUES ('Markapuram'), ('Polavaram')
) x(name)
WHERE c.iso2 = 'IN'
  AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh'
  AND NOT EXISTS (
    SELECT 1 FROM districts d
    WHERE d.state_id = s.id
      AND lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g')) =
          lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g'))
  );

DO $$
DECLARE
  ap_count integer;
BEGIN
  SELECT count(*) INTO ap_count
  FROM districts d
  JOIN states_provinces s ON s.id = d.state_id
  JOIN countries c ON c.id = s.country_id
  WHERE c.iso2 = 'IN'
    AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh';

  IF ap_count <> 28 THEN
    RAISE EXCEPTION 'AP reconciliation did not produce exactly 28 districts';
  END IF;

  IF EXISTS (
    SELECT 1
    FROM districts d
    JOIN states_provinces s ON s.id = d.state_id
    JOIN countries c ON c.id = s.country_id
    WHERE c.iso2 = 'IN'
      AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh'
      AND NOT EXISTS (
        SELECT 1 FROM _ap_source_names x
        WHERE lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g')) =
              lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g'))
      )
  ) THEN
    RAISE EXCEPTION 'AP reconciliation produced an unmatched live district';
  END IF;

  IF EXISTS (
    SELECT 1 FROM _ap_source_names x
    WHERE NOT EXISTS (
      SELECT 1
      FROM districts d
      JOIN states_provinces s ON s.id = d.state_id
      JOIN countries c ON c.id = s.country_id
      WHERE c.iso2 = 'IN'
        AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh'
        AND lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g')) =
            lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g'))
    )
  ) THEN
    RAISE EXCEPTION 'AP reconciliation did not resolve every source district';
  END IF;
END $$;

COMMIT;

