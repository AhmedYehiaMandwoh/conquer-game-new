#!/bin/bash
# Adds levelled characters to the throwaway test database (never the real one): seed.sh CLASS...
# Log in as sk_CLASS. The password is that of the first account the tests registered.
export MSYS_NO_PATHCONV=1
for c in "$@"; do
  case $c in warrior) w=glaive_3;; mage) w=staff_3;; archer) w=bow_3;; *) w=blades_3;; esac
  docker exec -i tr-e2e-db psql -qU postgres <<SQL
INSERT INTO accounts (username, password_hash) SELECT 'sk_$c', password_hash FROM accounts ORDER BY id LIMIT 1 ON CONFLICT DO NOTHING;
INSERT INTO characters (account_id, name, class, appearance, level, map_id, x, y, gold, state)
SELECT id, 'Sk$c', '$c', 0, 12, 'twin_city', 30.5, 20.5, 5000, jsonb_build_object('bag', (SELECT jsonb_agg('{}'::jsonb) FROM generate_series(1,34)) || '[{"n":20,"item":"potion_hp2"},{"n":20,"item":"potion_mp2"}]',
 'gear', '{"weapon":"$w","helmet":"helmet_plumed","armor":"armor_scale","boots":"boots_wind","ring":"ring_ember","necklace":"necklace_jade"}'::jsonb, 'done', null, 'active', '{}'::jsonb)
FROM accounts WHERE username = 'sk_$c' ON CONFLICT DO NOTHING;
SQL
done
