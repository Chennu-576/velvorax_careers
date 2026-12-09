BEGIN;

CREATE TEMP TABLE ap_source_names (name text) ON COMMIT DROP;
INSERT INTO ap_source_names (name) VALUES
('Alluri Sitharama Raju'), ('Anakapalli'), ('Ananthapur'), ('Annamayya'),
('Bapatla'), ('Chittoor'), ('Dr B R Ambedkar Konaseema'), ('East Godavari'),
('Eluru'), ('Guntur'), ('Kadapa'), ('Kakinada'), ('Krishna'), ('Kurnool'),
('Manyam'), ('Markapuram'), ('Nandyal'), ('Nellore'), ('NTR'), ('Palnadu'),
('Polavaram'), ('Prakasam'), ('Sri Balaji'), ('Srikakulam'), ('Sri Sathya Sai'),
('Visakhapatnam'), ('Vizianagaram'), ('West Godavari');

SELECT d.id, d.name AS live_name
FROM districts d
JOIN states_provinces s ON s.id = d.state_id
JOIN countries c ON c.id = s.country_id
WHERE c.iso2 = 'IN'
  AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh'
  AND NOT EXISTS (
    SELECT 1 FROM ap_source_names x
    WHERE lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g')) =
          lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g'))
  )
ORDER BY d.name;

SELECT 'planned_name_updates' AS item, count(*) AS rows
FROM districts d
JOIN states_provinces s ON s.id = d.state_id
JOIN countries c ON c.id = s.country_id
WHERE c.iso2 = 'IN'
  AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh'
  AND lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g')) IN (
    'ananthapuramu', 'drbrambedkarkonaseema', 'ntrdistrict',
    'parvathipurammanyam', 'sripottisriramulunellore', 'tirupati', 'ysrkadapa',
    'srisathyasai'
  )
UNION ALL
SELECT 'planned_new_districts', count(*)
FROM ap_source_names x
WHERE lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g')) IN ('markapuram', 'polavaram')
  AND NOT EXISTS (
    SELECT 1 FROM districts d
    JOIN states_provinces s ON s.id = d.state_id
    JOIN countries c ON c.id = s.country_id
    WHERE c.iso2 = 'IN'
      AND lower(regexp_replace(trim(s.name), '[^[:alnum:]]', '', 'g')) = 'andhrapradesh'
      AND lower(regexp_replace(trim(d.name), '[^[:alnum:]]', '', 'g')) =
          lower(regexp_replace(trim(x.name), '[^[:alnum:]]', '', 'g'))
  );

ROLLBACK;
