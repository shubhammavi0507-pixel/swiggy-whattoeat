alter table wte.pricing_rules add column platform_paise integer not null default 0
  check (platform_paise between 0 and 10000000);
alter table wte.restaurants add column rating_tenths integer
  check (rating_tenths between 0 and 50);
