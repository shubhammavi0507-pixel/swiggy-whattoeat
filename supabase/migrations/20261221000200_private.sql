-- Private storage for later authenticated workflows. No browser or catalogue grants.
-- Only a trusted server may set this transaction-local identity after verifying a session.
create role wte_student nologin noinherit nobypassrls;
grant usage on schema wte to wte_student;
create function wte.current_student() returns uuid language sql stable
  set search_path = pg_catalog
  as $$ select nullif(current_setting('wte.student_id',true),'')::uuid $$;
revoke execute on function wte.current_student() from public;
grant execute on function wte.current_student() to wte_student;

create table wte.users (
 id uuid primary key default gen_random_uuid(),
 auth_subject uuid unique, mode text not null check (mode in ('demo','hosted')),
 campus_id uuid not null references wte.campuses,
 diet text not null check (diet in ('unrestricted','vegetarian','vegan')),
 exclusions text[] not null default '{}', weekly_target_paise wte.money_paise check (weekly_target_paise>0),
 memory_enabled boolean not null default false, learn_after timestamptz not null default now(),
 check ((mode='hosted')=(auth_subject is not null)), unique(id,campus_id)
);
-- Supabase provides auth.users. Standalone PostgreSQL only supports demo accounts.
do $$ begin
 if to_regclass('auth.users') is not null then
   alter table wte.users add foreign key(auth_subject) references auth.users(id);
 else
   alter table wte.users add constraint local_demo_only check (mode='demo');
 end if;
end $$;
create index users_campus on wte.users(campus_id);
create table wte.analyst_grants (
 user_id uuid references wte.users, campus_id uuid references wte.campuses,
 primary key(user_id,campus_id)
);
create table wte.web_sessions (
 digest bytea primary key check (octet_length(digest)=32), user_id uuid not null references wte.users,
 ciphertext bytea not null, expires_at timestamptz not null, revoked_at timestamptz
);
create table wte.demo_sessions (
 digest bytea primary key check (octet_length(digest)=32), user_id uuid not null references wte.users,
 expires_at timestamptz not null, revoked_at timestamptz
);
create index web_expiry on wte.web_sessions(expires_at);
create index demo_expiry on wte.demo_sessions(expires_at);
create table wte.memory_overrides (
 user_id uuid references wte.users, cuisine wte.label, weight numeric not null check (weight between 0 and 1),
 primary key(user_id,cuisine)
);
create table wte.decisions (
 id uuid primary key default gen_random_uuid(), user_id uuid not null references wte.users,
 campus_id uuid not null references wte.campuses, created_at timestamptz not null default now(),
 filters jsonb not null check (jsonb_typeof(filters)='object'), result_count int not null check (result_count>=0),
 engine_version wte.label not null, outcome text check(outcome in ('order','mess')), outcome_at timestamptz,
 mess_item_id uuid references wte.mess_items,
 check ((outcome is null)=(outcome_at is null)), check ((outcome is not distinct from 'mess')=(mess_item_id is not null)),
 unique(id,user_id,campus_id)
);
create index decision_reports on wte.decisions(campus_id,created_at);
create index decision_history on wte.decisions(user_id,created_at);
create table wte.decision_matches (
 decision_id uuid, user_id uuid not null, campus_id uuid not null, dish_id uuid, restaurant_id uuid not null,
 rank int not null check(rank>0), quote jsonb not null check(jsonb_typeof(quote)='object'),
 primary key(decision_id,dish_id), unique(decision_id,rank),
 foreign key(decision_id,user_id,campus_id) references wte.decisions(id,user_id,campus_id),
 foreign key(restaurant_id,campus_id) references wte.restaurants(id,campus_id),
 foreign key(dish_id,restaurant_id) references wte.dishes(id,restaurant_id)
);
create table wte.groups (
 id uuid primary key default gen_random_uuid(), host_id uuid not null, campus_id uuid not null,
 invite_digest bytea not null unique check(octet_length(invite_digest)=32),
 expires_at timestamptz not null, revision int not null default 1 check (revision>0),
 unique(id,campus_id), foreign key(host_id,campus_id) references wte.users(id,campus_id)
);
create index group_expiry on wte.groups(expires_at);
create table wte.group_members (
 group_id uuid, user_id uuid, campus_id uuid not null, position int not null check(position between 1 and 6),
 confirmed boolean not null default false, filters jsonb not null check(jsonb_typeof(filters)='object'),
 primary key(group_id,user_id), unique(group_id,position),
 foreign key(group_id,campus_id) references wte.groups(id,campus_id),
 foreign key(user_id,campus_id) references wte.users(id,campus_id)
);
create table wte.proposals (
 group_id uuid, revision int check (revision>0), dish_id uuid not null, restaurant_id uuid not null,
 campus_id uuid not null, total_paise wte.money_paise not null, min_score int not null check(min_score between 0 and 100),
 primary key(group_id,revision), foreign key(group_id,campus_id) references wte.groups(id,campus_id),
 foreign key(restaurant_id,campus_id) references wte.restaurants(id,campus_id),
 foreign key(dish_id,restaurant_id) references wte.dishes(id,restaurant_id)
);
create table wte.proposal_shares (
 group_id uuid, revision int, user_id uuid, share_paise wte.money_paise not null,
 primary key(group_id,revision,user_id), foreign key(group_id,revision) references wte.proposals,
 foreign key(group_id,user_id) references wte.group_members
);
create table wte.carts (
 user_id uuid primary key, version int not null check(version>=0), campus_id uuid not null,
 decision_id uuid not null, restaurant_id uuid not null, quote jsonb not null check(jsonb_typeof(quote)='object'),
 expires_at timestamptz not null, unique(user_id,restaurant_id),
 foreign key(user_id,campus_id) references wte.users(id,campus_id),
 foreign key(decision_id,user_id,campus_id) references wte.decisions(id,user_id,campus_id),
 foreign key(restaurant_id,campus_id) references wte.restaurants(id,campus_id)
);
create table wte.cart_lines (
 user_id uuid, restaurant_id uuid not null, dish_id uuid, quantity int not null check(quantity between 1 and 20),
 primary key(user_id,dish_id), foreign key(user_id,restaurant_id) references wte.carts(user_id,restaurant_id),
 foreign key(dish_id,restaurant_id) references wte.dishes(id,restaurant_id)
);
create table wte.orders (
 id uuid primary key default gen_random_uuid(), decision_id uuid not null unique, user_id uuid not null,
 campus_id uuid not null, restaurant_id uuid not null, idempotency_key uuid not null, request_digest bytea not null,
 placed_at timestamptz not null default now(), delivery_at timestamptz not null check(delivery_at>placed_at),
 simulated boolean not null default true check(simulated), policy_version wte.label not null,
 subtotal_paise wte.money_paise not null, discount_paise wte.money_paise not null check(discount_paise<=subtotal_paise),
 packaging_paise wte.money_paise not null, delivery_paise wte.money_paise not null,
 tax_paise wte.money_paise not null, total_paise wte.money_paise not null,
 check(total_paise=subtotal_paise-discount_paise+packaging_paise+delivery_paise+tax_paise),
 unique(user_id,idempotency_key), unique(id,user_id,restaurant_id),
 foreign key(decision_id,user_id,campus_id) references wte.decisions(id,user_id,campus_id),
 foreign key(restaurant_id,campus_id) references wte.restaurants(id,campus_id)
);
create index order_history on wte.orders(user_id,placed_at);
create table wte.order_lines (
 order_id uuid, user_id uuid not null, restaurant_id uuid not null, dish_id uuid, name wte.label not null,
 cuisine wte.label not null, unit_paise wte.money_paise not null, quantity int not null check(quantity between 1 and 20),
 primary key(order_id,dish_id), foreign key(order_id,user_id,restaurant_id) references wte.orders(id,user_id,restaurant_id),
 foreign key(dish_id,restaurant_id) references wte.dishes(id,restaurant_id)
);

-- Sessions, grants and unprojected group data remain deny-all.
do $$
declare t text;
begin
 foreach t in array array['web_sessions','demo_sessions','analyst_grants','groups','proposals']
 loop
   execute format('alter table wte.%I enable row level security',t);
 end loop;
 foreach t in array array['users','memory_overrides','decisions','decision_matches','group_members','proposal_shares','carts','cart_lines','orders','order_lines']
 loop
   execute format('alter table wte.%I enable row level security',t);
   execute format('grant select on wte.%I to wte_student',t);
   execute format('create policy own_rows on wte.%I for select to wte_student using (%I=wte.current_student())',
     t, case when t='users' then 'id' else 'user_id' end);
 end loop;
end $$;
