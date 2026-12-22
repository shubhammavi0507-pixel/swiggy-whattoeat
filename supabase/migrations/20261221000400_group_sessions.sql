-- Isolated, short-lived demo groups. No hosted user or catalogue write grants.
create role wte_groups login nosuperuser nocreatedb nocreaterole noinherit nobypassrls;
grant usage on schema wte to wte_groups;
create table wte.group_sessions (
 id uuid primary key, invite text unique not null check(length(invite)=64),
 expires bigint not null, revision integer not null check(revision>0),
 payload text not null check(jsonb_array_length(payload::jsonb->'members') between 1 and 6)
);
create index group_sessions_expiry on wte.group_sessions(expires);
alter table wte.group_sessions enable row level security;
grant select,insert,update,delete on wte.group_sessions to wte_groups;
create policy group_service on wte.group_sessions to wte_groups using(true) with check(true);
