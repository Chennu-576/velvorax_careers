BEGIN;
SET LOCAL lock_timeout = '10s';
LOCK TABLE districts, cities_towns, mandals_tehsils, candidate_profiles IN SHARE ROW EXCLUSIVE MODE;

UPDATE districts d
SET name = 'Sri Satya Sai'
FROM states_provinces s
JOIN countries c ON c.id = s.country_id
WHERE d.state_id = s.id
  AND c.iso2 = 'IN'
  AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh'
  AND lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g')) = 'srisathyasai';

DO $$
BEGIN
  IF (SELECT count(*) FROM districts d
      JOIN states_provinces s ON s.id=d.state_id
      JOIN countries c ON c.id=s.country_id
      WHERE c.iso2='IN'
        AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g'))='andhrapradesh') <> 28 THEN
    RAISE EXCEPTION 'Expected 28 Andhra Pradesh districts';
  END IF;

  IF NOT EXISTS (
    SELECT 1 FROM districts d
    JOIN states_provinces s ON s.id=d.state_id
    JOIN countries c ON c.id=s.country_id
    WHERE c.iso2='IN'
      AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g'))='andhrapradesh'
      AND lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g'))='srisatyasai'
  ) THEN
    RAISE EXCEPTION 'Sri Satya Sai reconciliation failed';
  END IF;
END $$;

COMMIT;
