-- Run once as migration owner in a dedicated project. No password or browser grants.
create schema wte;
revoke all on schema wte from public;
create role wte_reader login nosuperuser nocreatedb nocreaterole noinherit nobypassrls;
grant usage on schema wte to wte_reader;

create domain wte.label as text check (length(btrim(value)) between 1 and 120);
create domain wte.money_paise as bigint check (value between 0 and 10000000);
create domain wte.diet as text check (value in ('vegetarian','non-vegetarian','vegan'));

create table wte.campuses (
  id uuid primary key, name wte.label not null unique, city wte.label not null,
  timezone text not null check (timezone='Asia/Kolkata'),
  synthetic boolean not null check (synthetic)
);
create table wte.pricing_rules (
  id uuid primary key, version wte.label unique not null,
  tax_bps integer not null check (tax_bps between 0 and 10000),
  synthetic boolean not null check (synthetic)
);
create table wte.restaurants (
  id uuid primary key, campus_id uuid not null references wte.campuses,
  rule_id uuid not null references wte.pricing_rules, name wte.label not null,
  cuisine wte.label not null, delivery_paise wte.money_paise not null,
  active boolean not null, synthetic boolean not null check (synthetic),
  unique(campus_id,name), unique(id,campus_id)
);
create index restaurants_available on wte.restaurants(campus_id,cuisine) where active;
create index restaurants_rule on wte.restaurants(rule_id);
create table wte.dishes (
  id uuid primary key, restaurant_id uuid not null references wte.restaurants,
  name wte.label not null, cuisine wte.label not null, diet wte.diet not null,
  tastes text[] not null check (cardinality(tastes)>0 and array_position(tastes,null) is null and
    tastes <@ array['mild','tangy','spicy','sweet','savoury','smoky','creamy']),
  portion text not null check (portion in ('low','medium','high')),
  grams integer not null check (grams between 1 and 2000),
  kcal integer not null check (kcal between 1 and 5000),
  protein_g integer not null check (protein_g between 0 and grams and protein_g*4<=kcal),
  allergens text[], -- NULL means coverage unknown
  price_paise wte.money_paise not null check (price_paise>0),
  packaging_paise wte.money_paise not null,
  eta_minutes integer not null check (eta_minutes between 1 and 180),
  stock integer not null check (stock>=0), version integer not null check (version>0),
  synthetic boolean not null check (synthetic),
  unique(restaurant_id,name), unique(id,restaurant_id)
);
create index dishes_available on wte.dishes(restaurant_id,diet,price_paise) where stock>0;
create index dishes_tastes on wte.dishes using gin(tastes);
create table wte.coupons (
  id uuid primary key, restaurant_id uuid not null references wte.restaurants,
  code wte.label not null, minimum_paise wte.money_paise not null,
  discount_paise wte.money_paise not null check (discount_paise>0),
  starts_at timestamptz not null, ends_at timestamptz not null,
  synthetic boolean not null check (synthetic),
  check (starts_at < ends_at), unique(restaurant_id,code)
);
create index coupon_eligibility on wte.coupons(restaurant_id,minimum_paise,ends_at);

-- Fixed, disjoint local service slots repeated every ISO week.
create table wte.mess_windows (
  id uuid primary key, campus_id uuid not null references wte.campuses,
  weekday integer not null check (weekday between 1 and 7),
  meal text not null, start_minute integer not null, end_minute integer not null,
  synthetic boolean not null check (synthetic),
  check ((meal,start_minute,end_minute) in (('breakfast',450,570),('lunch',735,855),('dinner',1140,1260))),
  unique(campus_id,weekday,meal)
);
create table wte.mess_items (
  id uuid primary key, window_id uuid not null references wte.mess_windows,
  name wte.label not null, diet wte.diet not null, allergens text[],
  verified boolean not null, included boolean not null,
  synthetic boolean not null check (synthetic), unique(window_id,name)
);

do $$
declare t text;
begin
  foreach t in array array['campuses','pricing_rules','restaurants','dishes','coupons','mess_windows','mess_items']
  loop
    execute format('alter table wte.%I enable row level security', t);
    execute format('grant select on wte.%I to wte_reader', t);
    execute format('create policy demo_only on wte.%I for select to wte_reader using (synthetic)', t);
  end loop;
end $$;
create policy available on wte.restaurants as restrictive for select to wte_reader using(active);
create policy available on wte.dishes as restrictive for select to wte_reader
  using(stock>0 and exists(select from wte.restaurants r where r.id=restaurant_id));
create policy available on wte.coupons as restrictive for select to wte_reader
  using(exists(select from wte.restaurants r where r.id=restaurant_id));
create policy verified_only on wte.mess_items as restrictive for select to wte_reader using(verified);
