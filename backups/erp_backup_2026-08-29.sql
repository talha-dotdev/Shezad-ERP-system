--
-- PostgreSQL database dump
--

\restrict HdWMiqhALqQkuCR5oo2T2bMv7Mvy06no8XYBKq8Kg7kO5Oqseb6opTvSrdigdXS

-- Dumped from database version 17.6
-- Dumped by pg_dump version 18.4

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: auth; Type: SCHEMA; Schema: -; Owner: supabase_admin
--

CREATE SCHEMA auth;


ALTER SCHEMA auth OWNER TO supabase_admin;

--
-- Name: extensions; Type: SCHEMA; Schema: -; Owner: postgres
--

CREATE SCHEMA extensions;


ALTER SCHEMA extensions OWNER TO postgres;

--
-- Name: graphql; Type: SCHEMA; Schema: -; Owner: supabase_admin
--

CREATE SCHEMA graphql;


ALTER SCHEMA graphql OWNER TO supabase_admin;

--
-- Name: graphql_public; Type: SCHEMA; Schema: -; Owner: supabase_admin
--

CREATE SCHEMA graphql_public;


ALTER SCHEMA graphql_public OWNER TO supabase_admin;

--
-- Name: pgbouncer; Type: SCHEMA; Schema: -; Owner: pgbouncer
--

CREATE SCHEMA pgbouncer;


ALTER SCHEMA pgbouncer OWNER TO pgbouncer;

--
-- Name: realtime; Type: SCHEMA; Schema: -; Owner: supabase_admin
--

CREATE SCHEMA realtime;


ALTER SCHEMA realtime OWNER TO supabase_admin;

--
-- Name: storage; Type: SCHEMA; Schema: -; Owner: supabase_admin
--

CREATE SCHEMA storage;


ALTER SCHEMA storage OWNER TO supabase_admin;

--
-- Name: vault; Type: SCHEMA; Schema: -; Owner: supabase_admin
--

CREATE SCHEMA vault;


ALTER SCHEMA vault OWNER TO supabase_admin;

--
-- Name: pg_stat_statements; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pg_stat_statements WITH SCHEMA extensions;


--
-- Name: EXTENSION pg_stat_statements; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION pg_stat_statements IS 'track planning and execution statistics of all SQL statements executed';


--
-- Name: pgcrypto; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS pgcrypto WITH SCHEMA extensions;


--
-- Name: EXTENSION pgcrypto; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION pgcrypto IS 'cryptographic functions';


--
-- Name: supabase_vault; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS supabase_vault WITH SCHEMA vault;


--
-- Name: EXTENSION supabase_vault; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION supabase_vault IS 'Supabase Vault Extension';


--
-- Name: uuid-ossp; Type: EXTENSION; Schema: -; Owner: -
--

CREATE EXTENSION IF NOT EXISTS "uuid-ossp" WITH SCHEMA extensions;


--
-- Name: EXTENSION "uuid-ossp"; Type: COMMENT; Schema: -; Owner: 
--

COMMENT ON EXTENSION "uuid-ossp" IS 'generate universally unique identifiers (UUIDs)';


--
-- Name: aal_level; Type: TYPE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TYPE auth.aal_level AS ENUM (
    'aal1',
    'aal2',
    'aal3'
);


ALTER TYPE auth.aal_level OWNER TO supabase_auth_admin;

--
-- Name: code_challenge_method; Type: TYPE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TYPE auth.code_challenge_method AS ENUM (
    's256',
    'plain'
);


ALTER TYPE auth.code_challenge_method OWNER TO supabase_auth_admin;

--
-- Name: factor_status; Type: TYPE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TYPE auth.factor_status AS ENUM (
    'unverified',
    'verified'
);


ALTER TYPE auth.factor_status OWNER TO supabase_auth_admin;

--
-- Name: factor_type; Type: TYPE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TYPE auth.factor_type AS ENUM (
    'totp',
    'webauthn',
    'phone'
);


ALTER TYPE auth.factor_type OWNER TO supabase_auth_admin;

--
-- Name: oauth_authorization_status; Type: TYPE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TYPE auth.oauth_authorization_status AS ENUM (
    'pending',
    'approved',
    'denied',
    'expired'
);


ALTER TYPE auth.oauth_authorization_status OWNER TO supabase_auth_admin;

--
-- Name: oauth_client_type; Type: TYPE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TYPE auth.oauth_client_type AS ENUM (
    'public',
    'confidential'
);


ALTER TYPE auth.oauth_client_type OWNER TO supabase_auth_admin;

--
-- Name: oauth_registration_type; Type: TYPE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TYPE auth.oauth_registration_type AS ENUM (
    'dynamic',
    'manual'
);


ALTER TYPE auth.oauth_registration_type OWNER TO supabase_auth_admin;

--
-- Name: oauth_response_type; Type: TYPE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TYPE auth.oauth_response_type AS ENUM (
    'code'
);


ALTER TYPE auth.oauth_response_type OWNER TO supabase_auth_admin;

--
-- Name: one_time_token_type; Type: TYPE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TYPE auth.one_time_token_type AS ENUM (
    'confirmation_token',
    'reauthentication_token',
    'recovery_token',
    'email_change_token_new',
    'email_change_token_current',
    'phone_change_token'
);


ALTER TYPE auth.one_time_token_type OWNER TO supabase_auth_admin;

--
-- Name: action; Type: TYPE; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE TYPE realtime.action AS ENUM (
    'INSERT',
    'UPDATE',
    'DELETE',
    'TRUNCATE',
    'ERROR'
);


ALTER TYPE realtime.action OWNER TO supabase_realtime_admin;

--
-- Name: equality_op; Type: TYPE; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE TYPE realtime.equality_op AS ENUM (
    'eq',
    'neq',
    'lt',
    'lte',
    'gt',
    'gte',
    'in',
    'like',
    'ilike',
    'is',
    'match',
    'imatch',
    'isdistinct'
);


ALTER TYPE realtime.equality_op OWNER TO supabase_realtime_admin;

--
-- Name: user_defined_filter; Type: TYPE; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE TYPE realtime.user_defined_filter AS (
	column_name text,
	op realtime.equality_op,
	value text,
	negate boolean
);


ALTER TYPE realtime.user_defined_filter OWNER TO supabase_realtime_admin;

--
-- Name: wal_column; Type: TYPE; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE TYPE realtime.wal_column AS (
	name text,
	type_name text,
	type_oid oid,
	value jsonb,
	is_pkey boolean,
	is_selectable boolean
);


ALTER TYPE realtime.wal_column OWNER TO supabase_realtime_admin;

--
-- Name: wal_rls; Type: TYPE; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE TYPE realtime.wal_rls AS (
	wal jsonb,
	is_rls_enabled boolean,
	subscription_ids uuid[],
	errors text[]
);


ALTER TYPE realtime.wal_rls OWNER TO supabase_realtime_admin;

--
-- Name: buckettype; Type: TYPE; Schema: storage; Owner: supabase_storage_admin
--

CREATE TYPE storage.buckettype AS ENUM (
    'STANDARD',
    'ANALYTICS',
    'VECTOR'
);


ALTER TYPE storage.buckettype OWNER TO supabase_storage_admin;

--
-- Name: email(); Type: FUNCTION; Schema: auth; Owner: supabase_auth_admin
--

CREATE FUNCTION auth.email() RETURNS text
    LANGUAGE sql STABLE
    AS $$
  select 
  coalesce(
    nullif(current_setting('request.jwt.claim.email', true), ''),
    (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'email')
  )::text
$$;


ALTER FUNCTION auth.email() OWNER TO supabase_auth_admin;

--
-- Name: FUNCTION email(); Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON FUNCTION auth.email() IS 'Deprecated. Use auth.jwt() -> ''email'' instead.';


--
-- Name: jwt(); Type: FUNCTION; Schema: auth; Owner: supabase_auth_admin
--

CREATE FUNCTION auth.jwt() RETURNS jsonb
    LANGUAGE sql STABLE
    AS $$
  select 
    coalesce(
        nullif(current_setting('request.jwt.claim', true), ''),
        nullif(current_setting('request.jwt.claims', true), '')
    )::jsonb
$$;


ALTER FUNCTION auth.jwt() OWNER TO supabase_auth_admin;

--
-- Name: role(); Type: FUNCTION; Schema: auth; Owner: supabase_auth_admin
--

CREATE FUNCTION auth.role() RETURNS text
    LANGUAGE sql STABLE
    AS $$
  select 
  coalesce(
    nullif(current_setting('request.jwt.claim.role', true), ''),
    (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'role')
  )::text
$$;


ALTER FUNCTION auth.role() OWNER TO supabase_auth_admin;

--
-- Name: FUNCTION role(); Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON FUNCTION auth.role() IS 'Deprecated. Use auth.jwt() -> ''role'' instead.';


--
-- Name: uid(); Type: FUNCTION; Schema: auth; Owner: supabase_auth_admin
--

CREATE FUNCTION auth.uid() RETURNS uuid
    LANGUAGE sql STABLE
    AS $$
  select 
  coalesce(
    nullif(current_setting('request.jwt.claim.sub', true), ''),
    (nullif(current_setting('request.jwt.claims', true), '')::jsonb ->> 'sub')
  )::uuid
$$;


ALTER FUNCTION auth.uid() OWNER TO supabase_auth_admin;

--
-- Name: FUNCTION uid(); Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON FUNCTION auth.uid() IS 'Deprecated. Use auth.jwt() -> ''sub'' instead.';


--
-- Name: grant_pg_cron_access(); Type: FUNCTION; Schema: extensions; Owner: supabase_admin
--

CREATE FUNCTION extensions.grant_pg_cron_access() RETURNS event_trigger
    LANGUAGE plpgsql
    SET search_path TO ''
    AS $$
BEGIN
  IF EXISTS (
    SELECT
    FROM pg_event_trigger_ddl_commands() AS ev
    JOIN pg_extension AS ext
    ON ev.objid = ext.oid
    WHERE ext.extname = 'pg_cron'
  )
  THEN
    grant usage on schema cron to postgres with grant option;

    alter default privileges in schema cron grant all on tables to postgres with grant option;
    alter default privileges in schema cron grant all on functions to postgres with grant option;
    alter default privileges in schema cron grant all on sequences to postgres with grant option;

    alter default privileges for user supabase_admin in schema cron grant all
        on sequences to postgres with grant option;
    alter default privileges for user supabase_admin in schema cron grant all
        on tables to postgres with grant option;
    alter default privileges for user supabase_admin in schema cron grant all
        on functions to postgres with grant option;

    grant all privileges on all tables in schema cron to postgres with grant option;
    revoke all on table cron.job from postgres;
    grant select on table cron.job to postgres with grant option;
    revoke trigger on cron.job_run_details from postgres;
  END IF;
END;
$$;


ALTER FUNCTION extensions.grant_pg_cron_access() OWNER TO supabase_admin;

--
-- Name: FUNCTION grant_pg_cron_access(); Type: COMMENT; Schema: extensions; Owner: supabase_admin
--

COMMENT ON FUNCTION extensions.grant_pg_cron_access() IS 'Grants access to pg_cron';


--
-- Name: grant_pg_graphql_access(); Type: FUNCTION; Schema: extensions; Owner: supabase_admin
--

CREATE FUNCTION extensions.grant_pg_graphql_access() RETURNS event_trigger
    LANGUAGE plpgsql
    SET search_path TO ''
    AS $_$
begin
    if not exists (
        select 1
        from pg_catalog.pg_event_trigger_ddl_commands() ev
        join pg_catalog.pg_extension e on ev.objid = e.oid
        where e.extname = 'pg_graphql'
    ) then
        return;
    end if;

    drop function if exists graphql_public.graphql;
    create or replace function graphql_public.graphql(
        "operationName" text default null,
        query text default null,
        variables jsonb default null,
        extensions jsonb default null
    )
        returns jsonb
        language sql
        set search_path to ''
    as $$
        select graphql.resolve(
            query := query,
            variables := coalesce(variables, '{}'),
            "operationName" := "operationName",
            extensions := extensions
        );
    $$;

    -- Attach the wrapper to the extension so DROP EXTENSION cascades to it,
    -- which in turn triggers set_graphql_placeholder to reinstall the "not enabled" stub.
    alter extension pg_graphql add function graphql_public.graphql(text, text, jsonb, jsonb);

    grant usage on schema graphql to postgres, anon, authenticated, service_role;
    grant execute on function graphql.resolve to postgres, anon, authenticated, service_role;
    grant usage on schema graphql to postgres with grant option;
    grant usage on schema graphql_public to postgres with grant option;
end;
$_$;


ALTER FUNCTION extensions.grant_pg_graphql_access() OWNER TO supabase_admin;

--
-- Name: FUNCTION grant_pg_graphql_access(); Type: COMMENT; Schema: extensions; Owner: supabase_admin
--

COMMENT ON FUNCTION extensions.grant_pg_graphql_access() IS 'Grants access to pg_graphql';


--
-- Name: grant_pg_net_access(); Type: FUNCTION; Schema: extensions; Owner: supabase_admin
--

CREATE FUNCTION extensions.grant_pg_net_access() RETURNS event_trigger
    LANGUAGE plpgsql
    SET search_path TO ''
    AS $$
BEGIN
  IF EXISTS (
    SELECT 1
    FROM pg_event_trigger_ddl_commands() AS ev
    JOIN pg_extension AS ext
    ON ev.objid = ext.oid
    WHERE ext.extname = 'pg_net'
  )
  THEN
    IF NOT EXISTS (
      SELECT 1
      FROM pg_roles
      WHERE rolname = 'supabase_functions_admin'
    )
    THEN
      CREATE USER supabase_functions_admin NOINHERIT CREATEROLE LOGIN NOREPLICATION;
    END IF;

    GRANT USAGE ON SCHEMA net TO supabase_functions_admin, postgres, anon, authenticated, service_role;

    IF EXISTS (
      SELECT FROM pg_extension
      WHERE extname = 'pg_net'
      -- all versions in use on existing projects as of 2025-02-20
      -- version 0.12.0 onwards don't need these applied
      AND extversion IN ('0.2', '0.6', '0.7', '0.7.1', '0.8.0', '0.10.0', '0.11.0')
    ) THEN
      ALTER function net.http_get(url text, params jsonb, headers jsonb, timeout_milliseconds integer) SECURITY DEFINER;
      ALTER function net.http_post(url text, body jsonb, params jsonb, headers jsonb, timeout_milliseconds integer) SECURITY DEFINER;

      ALTER function net.http_get(url text, params jsonb, headers jsonb, timeout_milliseconds integer) SET search_path = net;
      ALTER function net.http_post(url text, body jsonb, params jsonb, headers jsonb, timeout_milliseconds integer) SET search_path = net;

      REVOKE ALL ON FUNCTION net.http_get(url text, params jsonb, headers jsonb, timeout_milliseconds integer) FROM PUBLIC;
      REVOKE ALL ON FUNCTION net.http_post(url text, body jsonb, params jsonb, headers jsonb, timeout_milliseconds integer) FROM PUBLIC;

      GRANT EXECUTE ON FUNCTION net.http_get(url text, params jsonb, headers jsonb, timeout_milliseconds integer) TO supabase_functions_admin, postgres, anon, authenticated, service_role;
      GRANT EXECUTE ON FUNCTION net.http_post(url text, body jsonb, params jsonb, headers jsonb, timeout_milliseconds integer) TO supabase_functions_admin, postgres, anon, authenticated, service_role;
    END IF;
  END IF;
END;
$$;


ALTER FUNCTION extensions.grant_pg_net_access() OWNER TO supabase_admin;

--
-- Name: FUNCTION grant_pg_net_access(); Type: COMMENT; Schema: extensions; Owner: supabase_admin
--

COMMENT ON FUNCTION extensions.grant_pg_net_access() IS 'Grants access to pg_net';


--
-- Name: pgrst_ddl_watch(); Type: FUNCTION; Schema: extensions; Owner: supabase_admin
--

CREATE FUNCTION extensions.pgrst_ddl_watch() RETURNS event_trigger
    LANGUAGE plpgsql
    SET search_path TO ''
    AS $$
DECLARE
  cmd record;
BEGIN
  FOR cmd IN SELECT * FROM pg_event_trigger_ddl_commands()
  LOOP
    IF cmd.command_tag IN (
      'CREATE SCHEMA', 'ALTER SCHEMA'
    , 'CREATE TABLE', 'CREATE TABLE AS', 'SELECT INTO', 'ALTER TABLE'
    , 'CREATE FOREIGN TABLE', 'ALTER FOREIGN TABLE'
    , 'CREATE VIEW', 'ALTER VIEW'
    , 'CREATE MATERIALIZED VIEW', 'ALTER MATERIALIZED VIEW'
    , 'CREATE FUNCTION', 'ALTER FUNCTION'
    , 'CREATE TRIGGER'
    , 'CREATE TYPE', 'ALTER TYPE'
    , 'CREATE RULE'
    , 'COMMENT'
    )
    -- don't notify in case of CREATE TEMP table or other objects created on pg_temp
    AND cmd.schema_name is distinct from 'pg_temp'
    THEN
      NOTIFY pgrst, 'reload schema';
    END IF;
  END LOOP;
END; $$;


ALTER FUNCTION extensions.pgrst_ddl_watch() OWNER TO supabase_admin;

--
-- Name: pgrst_drop_watch(); Type: FUNCTION; Schema: extensions; Owner: supabase_admin
--

CREATE FUNCTION extensions.pgrst_drop_watch() RETURNS event_trigger
    LANGUAGE plpgsql
    SET search_path TO ''
    AS $$
DECLARE
  obj record;
BEGIN
  FOR obj IN SELECT * FROM pg_event_trigger_dropped_objects()
  LOOP
    IF obj.object_type IN (
      'schema'
    , 'table'
    , 'foreign table'
    , 'view'
    , 'materialized view'
    , 'function'
    , 'trigger'
    , 'type'
    , 'rule'
    )
    AND obj.is_temporary IS false -- no pg_temp objects
    THEN
      NOTIFY pgrst, 'reload schema';
    END IF;
  END LOOP;
END; $$;


ALTER FUNCTION extensions.pgrst_drop_watch() OWNER TO supabase_admin;

--
-- Name: set_graphql_placeholder(); Type: FUNCTION; Schema: extensions; Owner: supabase_admin
--

CREATE FUNCTION extensions.set_graphql_placeholder() RETURNS event_trigger
    LANGUAGE plpgsql
    SET search_path TO ''
    AS $_$
    DECLARE
    graphql_is_dropped bool;
    BEGIN
    graphql_is_dropped = (
        SELECT ev.schema_name = 'graphql_public'
        FROM pg_event_trigger_dropped_objects() AS ev
        WHERE ev.schema_name = 'graphql_public'
    );

    IF graphql_is_dropped
    THEN
        create or replace function graphql_public.graphql(
            "operationName" text default null,
            query text default null,
            variables jsonb default null,
            extensions jsonb default null
        )
            returns jsonb
            language plpgsql
            set search_path to ''
        as $$
            DECLARE
                server_version float;
            BEGIN
                server_version = (SELECT (SPLIT_PART((select version()), ' ', 2))::float);

                IF server_version >= 14 THEN
                    RETURN jsonb_build_object(
                        'errors', jsonb_build_array(
                            jsonb_build_object(
                                'message', 'pg_graphql extension is not enabled.'
                            )
                        )
                    );
                ELSE
                    RETURN jsonb_build_object(
                        'errors', jsonb_build_array(
                            jsonb_build_object(
                                'message', 'pg_graphql is only available on projects running Postgres 14 onwards.'
                            )
                        )
                    );
                END IF;
            END;
        $$;
    END IF;

    END;
$_$;


ALTER FUNCTION extensions.set_graphql_placeholder() OWNER TO supabase_admin;

--
-- Name: FUNCTION set_graphql_placeholder(); Type: COMMENT; Schema: extensions; Owner: supabase_admin
--

COMMENT ON FUNCTION extensions.set_graphql_placeholder() IS 'Reintroduces placeholder function for graphql_public.graphql';


--
-- Name: graphql(text, text, jsonb, jsonb); Type: FUNCTION; Schema: graphql_public; Owner: supabase_admin
--

CREATE FUNCTION graphql_public.graphql("operationName" text DEFAULT NULL::text, query text DEFAULT NULL::text, variables jsonb DEFAULT NULL::jsonb, extensions jsonb DEFAULT NULL::jsonb) RETURNS jsonb
    LANGUAGE plpgsql
    AS $$
            DECLARE
                server_version float;
            BEGIN
                server_version = (SELECT (SPLIT_PART((select version()), ' ', 2))::float);

                IF server_version >= 14 THEN
                    RETURN jsonb_build_object(
                        'errors', jsonb_build_array(
                            jsonb_build_object(
                                'message', 'pg_graphql extension is not enabled.'
                            )
                        )
                    );
                ELSE
                    RETURN jsonb_build_object(
                        'errors', jsonb_build_array(
                            jsonb_build_object(
                                'message', 'pg_graphql is only available on projects running Postgres 14 onwards.'
                            )
                        )
                    );
                END IF;
            END;
        $$;


ALTER FUNCTION graphql_public.graphql("operationName" text, query text, variables jsonb, extensions jsonb) OWNER TO supabase_admin;

--
-- Name: get_auth(text); Type: FUNCTION; Schema: pgbouncer; Owner: supabase_admin
--

CREATE FUNCTION pgbouncer.get_auth(p_usename text) RETURNS TABLE(username text, password text)
    LANGUAGE plpgsql SECURITY DEFINER
    SET search_path TO ''
    AS $_$
  BEGIN
      RAISE DEBUG 'PgBouncer auth request: %', p_usename;

      RETURN QUERY
      SELECT
          rolname::text,
          CASE WHEN rolvaliduntil < now()
              THEN null
              ELSE rolpassword::text
          END
      FROM pg_authid
      WHERE rolname=$1 and rolcanlogin;
  END;
  $_$;


ALTER FUNCTION pgbouncer.get_auth(p_usename text) OWNER TO supabase_admin;

--
-- Name: apply_rls(jsonb, integer); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.apply_rls(wal jsonb, max_record_bytes integer DEFAULT (1024 * 1024)) RETURNS SETOF realtime.wal_rls
    LANGUAGE plpgsql
    AS $$
declare
    -- Regclass of the table e.g. public.notes
    entity_ regclass = (quote_ident(wal ->> 'schema') || '.' || quote_ident(wal ->> 'table'))::regclass;

    -- I, U, D, T: insert, update ...
    action realtime.action = (
        case wal ->> 'action'
            when 'I' then 'INSERT'
            when 'U' then 'UPDATE'
            when 'D' then 'DELETE'
            else 'ERROR'
        end
    );

    -- Is row level security enabled for the table
    is_rls_enabled bool = relrowsecurity from pg_class where oid = entity_;

    subscriptions realtime.subscription[] = array_agg(subs)
        from
            realtime.subscription subs
        where
            subs.entity = entity_
            -- Filter by action early - only get subscriptions interested in this action
            -- action_filter column can be: '*' (all), 'INSERT', 'UPDATE', or 'DELETE'
            and (subs.action_filter = '*' or subs.action_filter = action::text);

    -- Subscription vars
    working_role regrole;
    working_selected_columns text[];
    claimed_role regrole;
    claims jsonb;

    subscription_id uuid;
    subscription_has_access bool;
    visible_to_subscription_ids uuid[] = '{}';

    -- structured info for wal's columns
    columns realtime.wal_column[];
    -- previous identity values for update/delete
    old_columns realtime.wal_column[];

    error_record_exceeds_max_size boolean = octet_length(wal::text) > max_record_bytes;

    -- Primary jsonb output for record
    output jsonb;

    -- Loop record for iterating unique roles (outer loop)
    role_record record;
    -- Loop record for iterating unique selected_columns within a role (inner loop)
    cols_record record;
    -- Subscription ids visible at the role level (before fanning out by selected_columns)
    visible_role_sub_ids uuid[] = '{}';

begin
    perform set_config('role', null, true);

    columns =
        array_agg(
            (
                x->>'name',
                x->>'type',
                x->>'typeoid',
                realtime.cast(
                    (x->'value') #>> '{}',
                    coalesce(
                        (x->>'typeoid')::regtype, -- null when wal2json version <= 2.4
                        (x->>'type')::regtype
                    )
                ),
                (pks ->> 'name') is not null,
                true
            )::realtime.wal_column
        )
        from
            jsonb_array_elements(wal -> 'columns') x
            left join jsonb_array_elements(wal -> 'pk') pks
                on (x ->> 'name') = (pks ->> 'name');

    old_columns =
        array_agg(
            (
                x->>'name',
                x->>'type',
                x->>'typeoid',
                realtime.cast(
                    (x->'value') #>> '{}',
                    coalesce(
                        (x->>'typeoid')::regtype, -- null when wal2json version <= 2.4
                        (x->>'type')::regtype
                    )
                ),
                (pks ->> 'name') is not null,
                true
            )::realtime.wal_column
        )
        from
            jsonb_array_elements(wal -> 'identity') x
            left join jsonb_array_elements(wal -> 'pk') pks
                on (x ->> 'name') = (pks ->> 'name');

    for role_record in
        select claims_role
        from (select distinct claims_role from unnest(subscriptions)) t
        order by claims_role::text
    loop
        working_role := role_record.claims_role;

        -- Update `is_selectable` for columns and old_columns (once per role)
        columns =
            array_agg(
                (
                    c.name,
                    c.type_name,
                    c.type_oid,
                    c.value,
                    c.is_pkey,
                    pg_catalog.has_column_privilege(working_role, entity_, c.name, 'SELECT')
                )::realtime.wal_column
            )
            from
                unnest(columns) c;

        old_columns =
                array_agg(
                    (
                        c.name,
                        c.type_name,
                        c.type_oid,
                        c.value,
                        c.is_pkey,
                        pg_catalog.has_column_privilege(working_role, entity_, c.name, 'SELECT')
                    )::realtime.wal_column
                )
                from
                    unnest(old_columns) c;

        if action <> 'DELETE' and count(1) = 0 from unnest(columns) c where c.is_pkey then
            -- Fan out 400 error per distinct selected_columns for this role
            for cols_record in
                select selected_columns
                from (select distinct selected_columns from unnest(subscriptions) s where s.claims_role = working_role) t
                order by coalesce(array_to_string(selected_columns, ','), '')
            loop
                working_selected_columns := cols_record.selected_columns;
                return next (
                    jsonb_build_object(
                        'schema', wal ->> 'schema',
                        'table', wal ->> 'table',
                        'type', action
                    ),
                    is_rls_enabled,
                    (select array_agg(s.subscription_id) from unnest(subscriptions) as s where s.claims_role = working_role and (s.selected_columns is not distinct from working_selected_columns)),
                    array['Error 400: Bad Request, no primary key']
                )::realtime.wal_rls;
            end loop;

        -- The claims role does not have SELECT permission to the primary key of entity
        elsif action <> 'DELETE' and sum(c.is_selectable::int) <> count(1) from unnest(columns) c where c.is_pkey then
            -- Fan out 401 error per distinct selected_columns for this role
            for cols_record in
                select selected_columns
                from (select distinct selected_columns from unnest(subscriptions) s where s.claims_role = working_role) t
                order by coalesce(array_to_string(selected_columns, ','), '')
            loop
                working_selected_columns := cols_record.selected_columns;
                return next (
                    jsonb_build_object(
                        'schema', wal ->> 'schema',
                        'table', wal ->> 'table',
                        'type', action
                    ),
                    is_rls_enabled,
                    (select array_agg(s.subscription_id) from unnest(subscriptions) as s where s.claims_role = working_role and (s.selected_columns is not distinct from working_selected_columns)),
                    array['Error 401: Unauthorized']
                )::realtime.wal_rls;
            end loop;

        else
            -- Create the prepared statement (once per role)
            if is_rls_enabled and action <> 'DELETE' then
                if (select 1 from pg_prepared_statements where name = 'walrus_rls_stmt' limit 1) > 0 then
                    deallocate walrus_rls_stmt;
                end if;
                execute realtime.build_prepared_statement_sql('walrus_rls_stmt', entity_, columns);
            end if;

            -- Collect all visible subscription IDs for this role (filter check + RLS check)
            visible_role_sub_ids = '{}';

            for subscription_id, claims in (
                    select
                        subs.subscription_id,
                        subs.claims
                    from
                        unnest(subscriptions) subs
                    where
                        subs.entity = entity_
                        and subs.claims_role = working_role
                        and (
                            realtime.is_visible_through_filters(columns, subs.filters)
                            or (
                              action = 'DELETE'
                              and realtime.is_visible_through_filters(old_columns, subs.filters)
                            )
                        )
            ) loop

                if not is_rls_enabled or action = 'DELETE' then
                    visible_role_sub_ids = visible_role_sub_ids || subscription_id;
                else
                    -- Check if RLS allows the role to see the record
                    perform
                        -- Trim leading and trailing quotes from working_role because set_config
                        -- doesn't recognize the role as valid if they are included
                        set_config('role', trim(both '"' from working_role::text), true),
                        set_config('request.jwt.claims', claims::text, true);

                    execute 'execute walrus_rls_stmt' into subscription_has_access;

                    -- Reset the role on every FOR..LOOP batch execution.
                    -- The first batch of 10 rows is pre-fetched using the current connection role (PG internal behaviour)
                    -- then we have to reset it again otherwise it would use the role defined in the `set_config` above
                    -- to fetch the remaining rows when rows>10, which could be a user-defined role that lacks execution grants.
                    -- The flow is:
                    --   1. run batch with conn role
                    --   2. set_config working_role
                    --   3. execute walrus
                    --   4. reset role (revert)
                    --   5. repeat
                    perform set_config('role', null, true);

                    if subscription_has_access then
                        visible_role_sub_ids = visible_role_sub_ids || subscription_id;
                    end if;
                end if;
            end loop;

            perform set_config('role', null, true);

            -- Inner loop: per distinct selected_columns for this role
            for cols_record in
                select selected_columns
                from (select distinct selected_columns from unnest(subscriptions) s where s.claims_role = working_role) t
                order by coalesce(array_to_string(selected_columns, ','), '')
            loop
                working_selected_columns := cols_record.selected_columns;

                output = jsonb_build_object(
                    'schema', wal ->> 'schema',
                    'table', wal ->> 'table',
                    'type', action,
                    'commit_timestamp', to_char(
                        ((wal ->> 'timestamp')::timestamptz at time zone 'utc'),
                        'YYYY-MM-DD"T"HH24:MI:SS.MS"Z"'
                    ),
                    'columns', (
                        select
                            jsonb_agg(
                                jsonb_build_object(
                                    'name', pa.attname,
                                    'type', pt.typname
                                )
                                order by pa.attnum asc
                            )
                        from
                            pg_attribute pa
                            join pg_type pt
                                on pa.atttypid = pt.oid
                            left join (
                                select unnest(conkey) as pkey_attnum
                                from pg_constraint
                                where conrelid = entity_ and contype = 'p'
                            ) pk on pk.pkey_attnum = pa.attnum
                        where
                            attrelid = entity_
                            and attnum > 0
                            and pg_catalog.has_column_privilege(working_role, entity_, pa.attname, 'SELECT')
                            and (working_selected_columns is null or pa.attname = any(working_selected_columns) or pk.pkey_attnum is not null)
                    )
                )
                -- Add "record" key for insert and update
                || case
                    when action in ('INSERT', 'UPDATE') then
                        jsonb_build_object(
                            'record',
                            (
                                select
                                    jsonb_object_agg(
                                        -- if unchanged toast, get column name and value from old record
                                        coalesce((c).name, (oc).name),
                                        case
                                            when (c).name is null then (oc).value
                                            else (c).value
                                        end
                                    )
                                from
                                    unnest(columns) c
                                    full outer join unnest(old_columns) oc
                                        on (c).name = (oc).name
                                where
                                    coalesce((c).is_selectable, (oc).is_selectable)
                                    and (working_selected_columns is null or coalesce((c).name, (oc).name) = any(working_selected_columns) or coalesce((c).is_pkey, (oc).is_pkey))
                                    and ( not error_record_exceeds_max_size or (octet_length((c).value::text) <= 64))
                            )
                        )
                    else '{}'::jsonb
                end
                -- Add "old_record" key for update and delete
                || case
                    when action = 'UPDATE' then
                        jsonb_build_object(
                                'old_record',
                                (
                                    select jsonb_object_agg((c).name, (c).value)
                                    from unnest(old_columns) c
                                    where
                                        (c).is_selectable
                                        and (working_selected_columns is null or (c).name = any(working_selected_columns) or (c).is_pkey)
                                        and ( not error_record_exceeds_max_size or (octet_length((c).value::text) <= 64))
                                )
                            )
                    when action = 'DELETE' then
                        jsonb_build_object(
                            'old_record',
                            (
                                select jsonb_object_agg((c).name, (c).value)
                                from unnest(old_columns) c
                                where
                                    (c).is_selectable
                                    and (working_selected_columns is null or (c).name = any(working_selected_columns) or (c).is_pkey)
                                    and ( not error_record_exceeds_max_size or (octet_length((c).value::text) <= 64))
                                    and ( not is_rls_enabled or (c).is_pkey ) -- if RLS enabled, we can't secure deletes so filter to pkey
                            )
                        )
                    else '{}'::jsonb
                end;

                -- Filter visible_role_sub_ids to those matching the current selected_columns group
                visible_to_subscription_ids = coalesce(
                    (
                        select array_agg(s.subscription_id)
                        from unnest(subscriptions) s
                        where s.claims_role = working_role
                          and (s.selected_columns is not distinct from working_selected_columns)
                          and s.subscription_id = any(visible_role_sub_ids)
                    ),
                    '{}'::uuid[]
                );

                return next (
                    output,
                    is_rls_enabled,
                    visible_to_subscription_ids,
                    case
                        when error_record_exceeds_max_size then array['Error 413: Payload Too Large']
                        else '{}'
                    end
                )::realtime.wal_rls;
            end loop;

        end if;
    end loop;

    perform set_config('role', null, true);
end;
$$;


ALTER FUNCTION realtime.apply_rls(wal jsonb, max_record_bytes integer) OWNER TO supabase_realtime_admin;

--
-- Name: broadcast_changes(text, text, text, text, text, record, record, text); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.broadcast_changes(topic_name text, event_name text, operation text, table_name text, table_schema text, new record, old record, level text DEFAULT 'ROW'::text) RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE
    -- Declare a variable to hold the JSONB representation of the row
    row_data jsonb := '{}'::jsonb;
BEGIN
    IF level = 'STATEMENT' THEN
        RAISE EXCEPTION 'function can only be triggered for each row, not for each statement';
    END IF;
    -- Check the operation type and handle accordingly
    IF operation = 'INSERT' OR operation = 'UPDATE' OR operation = 'DELETE' THEN
        row_data := jsonb_build_object('old_record', OLD, 'record', NEW, 'operation', operation, 'table', table_name, 'schema', table_schema);
        PERFORM realtime.send (row_data, event_name, topic_name);
    ELSE
        RAISE EXCEPTION 'Unexpected operation type: %', operation;
    END IF;
EXCEPTION
    WHEN OTHERS THEN
        RAISE EXCEPTION 'Failed to process the row: %', SQLERRM;
END;

$$;


ALTER FUNCTION realtime.broadcast_changes(topic_name text, event_name text, operation text, table_name text, table_schema text, new record, old record, level text) OWNER TO supabase_realtime_admin;

--
-- Name: build_prepared_statement_sql(text, regclass, realtime.wal_column[]); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.build_prepared_statement_sql(prepared_statement_name text, entity regclass, columns realtime.wal_column[]) RETURNS text
    LANGUAGE sql
    AS $$
      /*
      Builds a sql string that, if executed, creates a prepared statement to
      tests retrive a row from *entity* by its primary key columns.
      Example
          select realtime.build_prepared_statement_sql('public.notes', '{"id"}'::text[], '{"bigint"}'::text[])
      */
          select
      'prepare ' || prepared_statement_name || ' as
          select
              exists(
                  select
                      1
                  from
                      ' || entity || '
                  where
                      ' || string_agg(quote_ident(pkc.name) || '=' || quote_nullable(pkc.value #>> '{}') , ' and ') || '
              )'
          from
              unnest(columns) pkc
          where
              pkc.is_pkey
          group by
              entity
      $$;


ALTER FUNCTION realtime.build_prepared_statement_sql(prepared_statement_name text, entity regclass, columns realtime.wal_column[]) OWNER TO supabase_realtime_admin;

--
-- Name: cast(text, regtype); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime."cast"(val text, type_ regtype) RETURNS jsonb
    LANGUAGE plpgsql IMMUTABLE
    AS $$
declare
  res jsonb;
begin
  if type_::text = 'bytea' then
    return to_jsonb(val);
  end if;
  execute format('select to_jsonb(%L::'|| type_::text || ')', val) into res;
  return res;
end
$$;


ALTER FUNCTION realtime."cast"(val text, type_ regtype) OWNER TO supabase_realtime_admin;

--
-- Name: check_equality_op(realtime.equality_op, regtype, text, text); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text) RETURNS boolean
    LANGUAGE plpgsql IMMUTABLE
    AS $$
/*
Casts *val_1* and *val_2* as type *type_* and check the *op* condition for truthiness
*/
declare
    op_symbol text = (
        case
            when op = 'eq' then '='
            when op = 'neq' then '!='
            when op = 'lt' then '<'
            when op = 'lte' then '<='
            when op = 'gt' then '>'
            when op = 'gte' then '>='
            when op = 'in' then '= any'
            else 'UNKNOWN OP'
        end
    );
    res boolean;
begin
    execute format(
        'select %L::'|| type_::text || ' ' || op_symbol
        || ' ( %L::'
        || (
            case
                when op = 'in' then type_::text || '[]'
                else type_::text end
        )
        || ')', val_1, val_2) into res;
    return res;
end;
$$;


ALTER FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text) OWNER TO supabase_realtime_admin;

--
-- Name: check_equality_op(realtime.equality_op, regtype, text, text, boolean); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text, negate boolean) RETURNS boolean
    LANGUAGE plpgsql STABLE
    AS $$
declare
    op_symbol text;
    res boolean;
begin
    -- IS DISTINCT FROM / IS NOT DISTINCT FROM: infix, both sides typed literals
    if op = 'isdistinct' then
        execute format(
            'select %L::%s %s %L::%s',
            val_1,
            type_::text,
            case when negate then 'IS NOT DISTINCT FROM' else 'IS DISTINCT FROM' end,
            val_2,
            type_::text
        ) into res;
        return res;
    end if;

    -- IS requires a keyword RHS (NULL, TRUE, FALSE, UNKNOWN), not a typed literal
    if op = 'is' then
        if val_2 not in ('null', 'true', 'false', 'unknown') then
            raise exception 'invalid value for is filter: must be null, true, false, or unknown';
        end if;
        execute format(
            'select %L::%s %s %s',
            val_1,
            type_::text,
            case when negate then 'IS NOT' else 'IS' end,
            upper(val_2)
        ) into res;
        return res;
    end if;

    op_symbol = case
        when op = 'eq'    then '='
        when op = 'neq'   then '!='
        when op = 'lt'    then '<'
        when op = 'lte'   then '<='
        when op = 'gt'    then '>'
        when op = 'gte'   then '>='
        when op = 'in'    then '= any'
        when op = 'like'   then 'LIKE'
        when op = 'ilike'  then 'ILIKE'
        when op = 'match'  then '~'
        when op = 'imatch' then '~*'
        else null
    end;

    if op_symbol is null then
        raise exception 'unsupported equality operator: %', op::text;
    end if;

    execute format(
        'select %L::%s %s (%L::%s)',
        val_1,
        type_::text,
        op_symbol,
        val_2,
        case when op = 'in' then type_::text || '[]' else type_::text end
    ) into res;

    return case when negate then not res else res end;
end;
$$;


ALTER FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text, negate boolean) OWNER TO supabase_realtime_admin;

--
-- Name: is_visible_through_filters(realtime.wal_column[], realtime.user_defined_filter[]); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.is_visible_through_filters(columns realtime.wal_column[], filters realtime.user_defined_filter[]) RETURNS boolean
    LANGUAGE sql STABLE
    AS $$
    select
        filters is null
        or array_length(filters, 1) is null
        or coalesce(
            count(col.name) = count(1)
            and sum(
                realtime.check_equality_op(
                    op:=f.op,
                    type_:=coalesce(col.type_oid::regtype, col.type_name::regtype),
                    val_1:=col.value #>> '{}',
                    val_2:=f.value,
                    negate:=coalesce(f.negate, false)
                )::int
            ) filter (where col.name is not null) = count(col.name),
            false
        )
    from
        unnest(filters) f
        left join unnest(columns) col
            on f.column_name = col.name;
$$;


ALTER FUNCTION realtime.is_visible_through_filters(columns realtime.wal_column[], filters realtime.user_defined_filter[]) OWNER TO supabase_realtime_admin;

--
-- Name: list_changes(name, name, integer, integer); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.list_changes(publication name, slot_name name, max_changes integer, max_record_bytes integer) RETURNS TABLE(wal jsonb, is_rls_enabled boolean, subscription_ids uuid[], errors text[], slot_changes_count bigint)
    LANGUAGE sql
    SET log_min_messages TO 'fatal'
    AS $$
  WITH pub AS (
    SELECT
      concat_ws(
        ',',
        CASE WHEN bool_or(pubinsert) THEN 'insert' ELSE NULL END,
        CASE WHEN bool_or(pubupdate) THEN 'update' ELSE NULL END,
        CASE WHEN bool_or(pubdelete) THEN 'delete' ELSE NULL END
      ) AS w2j_actions,
      coalesce(
        string_agg(
          realtime.quote_wal2json(format('%I.%I', schemaname, tablename)::regclass),
          ','
        ) filter (WHERE ppt.tablename IS NOT NULL),
        ''
      ) AS w2j_add_tables
    FROM pg_publication pp
    LEFT JOIN pg_publication_tables ppt ON pp.pubname = ppt.pubname
    WHERE pp.pubname = publication
    GROUP BY pp.pubname
    LIMIT 1
  ),
  -- MATERIALIZED ensures pg_logical_slot_get_changes is called exactly once
  w2j AS MATERIALIZED (
    SELECT x.*, pub.w2j_add_tables
    FROM pub,
         pg_logical_slot_get_changes(
           slot_name, null, max_changes,
           'include-pk', 'true',
           'include-transaction', 'false',
           'include-timestamp', 'true',
           'include-type-oids', 'true',
           'format-version', '2',
           'actions', pub.w2j_actions,
           'add-tables', pub.w2j_add_tables
         ) x
  ),
  slot_count AS (
    SELECT count(*)::bigint AS cnt
    FROM w2j
    WHERE w2j.w2j_add_tables <> ''
  ),
  rls_filtered AS (
    SELECT xyz.wal, xyz.is_rls_enabled, xyz.subscription_ids, xyz.errors
    FROM w2j,
         realtime.apply_rls(
           wal := w2j.data::jsonb,
           max_record_bytes := max_record_bytes
         ) xyz(wal, is_rls_enabled, subscription_ids, errors)
    WHERE w2j.w2j_add_tables <> ''
      AND xyz.subscription_ids[1] IS NOT NULL
  )
  SELECT rf.wal, rf.is_rls_enabled, rf.subscription_ids, rf.errors, sc.cnt
  FROM rls_filtered rf, slot_count sc

  UNION ALL

  SELECT null, null, null, null, sc.cnt
  FROM slot_count sc
  WHERE NOT EXISTS (SELECT 1 FROM rls_filtered)
$$;


ALTER FUNCTION realtime.list_changes(publication name, slot_name name, max_changes integer, max_record_bytes integer) OWNER TO supabase_realtime_admin;

--
-- Name: quote_wal2json(regclass); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.quote_wal2json(entity regclass) RETURNS text
    LANGUAGE sql IMMUTABLE STRICT
    AS $$
  SELECT
    realtime.wal2json_escape_identifier(nsp.nspname::text)
    || '.'
    || realtime.wal2json_escape_identifier(pc.relname::text)
  FROM pg_class pc
  JOIN pg_namespace nsp ON pc.relnamespace = nsp.oid
  WHERE pc.oid = entity
$$;


ALTER FUNCTION realtime.quote_wal2json(entity regclass) OWNER TO supabase_realtime_admin;

--
-- Name: send(jsonb, text, text, boolean); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.send(payload jsonb, event text, topic text, private boolean DEFAULT true) RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE
  generated_id uuid;
  final_payload jsonb;
BEGIN
  BEGIN
    generated_id := gen_random_uuid();

    -- Check if payload has an 'id' key, if not, add the generated UUID
    IF payload ? 'id' THEN
      final_payload := payload;
    ELSE
      final_payload := jsonb_set(payload, '{id}', to_jsonb(generated_id));
    END IF;

    -- Set the topic configuration
    EXECUTE format('SET LOCAL realtime.topic TO %L', topic);

    INSERT INTO realtime.messages (id, payload, event, topic, private, extension)
    VALUES (generated_id, final_payload, event, topic, private, 'broadcast');
  EXCEPTION
    WHEN OTHERS THEN
      RAISE WARNING 'WarnSendingBroadcastMessage: %', SQLERRM;
  END;
END;
$$;


ALTER FUNCTION realtime.send(payload jsonb, event text, topic text, private boolean) OWNER TO supabase_realtime_admin;

--
-- Name: send_binary(bytea, text, text, boolean); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.send_binary(payload bytea, event text, topic text, private boolean DEFAULT true) RETURNS void
    LANGUAGE plpgsql
    AS $$
DECLARE
  generated_id uuid;
BEGIN
  BEGIN
    generated_id := gen_random_uuid();

    EXECUTE format('SET LOCAL realtime.topic TO %L', topic);

    INSERT INTO realtime.messages (id, binary_payload, event, topic, private, extension)
    VALUES (generated_id, payload, event, topic, private, 'broadcast');
  EXCEPTION
    WHEN OTHERS THEN
      RAISE WARNING 'WarnSendingBroadcastMessage: %', SQLERRM;
  END;
END;
$$;


ALTER FUNCTION realtime.send_binary(payload bytea, event text, topic text, private boolean) OWNER TO supabase_realtime_admin;

--
-- Name: subscription_check_filters(); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.subscription_check_filters() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
declare
    col_names text[] = coalesce(
            array_agg(a.attname order by a.attnum),
            '{}'::text[]
        )
        from
            pg_catalog.pg_attribute a
        where
            a.attrelid = new.entity
            and a.attnum > 0
            and not a.attisdropped
            and pg_catalog.has_column_privilege(
                (new.claims ->> 'role'),
                a.attrelid,
                a.attnum,
                'SELECT'
            );
    filter realtime.user_defined_filter;
    col_type regtype;
    in_val jsonb;
    selected_col text;
begin
    for filter in select * from unnest(new.filters) loop
        if not filter.column_name = any(col_names) then
            raise exception 'invalid column for filter %', filter.column_name;
        end if;

        col_type = (
            select atttypid::regtype
            from pg_catalog.pg_attribute
            where attrelid = new.entity
                  and attname = filter.column_name
        );
        if col_type is null then
            raise exception 'failed to lookup type for column %', filter.column_name;
        end if;

        if filter.op = 'in'::realtime.equality_op then
            in_val = realtime.cast(filter.value, (col_type::text || '[]')::regtype);
            if coalesce(jsonb_array_length(in_val), 0) > 100 then
                raise exception 'too many values for `in` filter. Maximum 100';
            end if;
        elsif filter.op = 'is'::realtime.equality_op then
            -- `is` requires a keyword RHS rather than a typed literal
            if filter.value not in ('null', 'true', 'false', 'unknown') then
                raise exception 'invalid value for is filter: must be null, true, false, or unknown';
            end if;
            -- IS NULL works for any type, but IS TRUE/FALSE/UNKNOWN require a boolean
            -- operand. Reject the non-null keywords on non-boolean columns here so they
            -- don't abort apply_rls at WAL time.
            if filter.value <> 'null' and col_type <> 'boolean'::regtype then
                raise exception 'is % filter requires a boolean column, got %', filter.value, col_type::text;
            end if;
        elsif filter.op in ('like'::realtime.equality_op, 'ilike'::realtime.equality_op) then
            -- like/ilike apply the text pattern operator (~~); reject column types that
            -- have no such operator instead of failing at WAL time
            if not exists (
                select 1 from pg_catalog.pg_operator
                where oprname = '~~' and oprleft = col_type
            ) then
                raise exception 'operator % requires a text-compatible column type, got %', filter.op::text, col_type::text;
            end if;
        elsif filter.op in ('match'::realtime.equality_op, 'imatch'::realtime.equality_op) then
            -- match/imatch apply the regex operators ~ / ~*; reject column types that have
            -- no such operator (e.g. integer) instead of failing at WAL time, mirroring the
            -- like/ilike guard above.
            if not exists (
                select 1 from pg_catalog.pg_operator
                where oprname = case when filter.op = 'imatch'::realtime.equality_op then '~*' else '~' end
                  and oprleft = col_type
                  and oprright = col_type
                  and oprresult = 'boolean'::regtype
            ) then
                raise exception 'operator % requires a text-compatible column type, got %', filter.op::text, col_type::text;
            end if;
            -- validate the regex eagerly so a bad pattern is rejected here, not inside
            -- apply_rls where it would abort the WAL stream for the entity
            begin
                perform '' ~ filter.value;
            exception when others then
                raise exception 'invalid regular expression for % filter: %', filter.op::text, sqlerrm;
            end;
        else
            -- eq/neq/lt/lte/gt/gte: value must be coercable to the type
            perform realtime.cast(filter.value, col_type);
        end if;
    end loop;

    if new.selected_columns is not null then
        for selected_col in select * from unnest(new.selected_columns) loop
            if not selected_col = any(col_names) then
                raise exception 'invalid column for select %', selected_col;
            end if;
        end loop;
    end if;

    -- Apply consistent order to filters so the unique constraint can't be tricked by a
    -- different filter order. negate is part of the sort key.
    new.filters = coalesce(
        array_agg(f order by f.column_name, f.op, f.value, f.negate),
        '{}'
    ) from unnest(new.filters) f;

    new.selected_columns = (
        select array_agg(c order by c)
        from unnest(new.selected_columns) c
    );

    return new;
end;
$$;


ALTER FUNCTION realtime.subscription_check_filters() OWNER TO supabase_realtime_admin;

--
-- Name: to_regrole(text); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.to_regrole(role_name text) RETURNS regrole
    LANGUAGE sql IMMUTABLE
    AS $$ select role_name::regrole $$;


ALTER FUNCTION realtime.to_regrole(role_name text) OWNER TO supabase_realtime_admin;

--
-- Name: topic(); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.topic() RETURNS text
    LANGUAGE sql STABLE
    AS $$
select nullif(current_setting('realtime.topic', true), '')::text;
$$;


ALTER FUNCTION realtime.topic() OWNER TO supabase_realtime_admin;

--
-- Name: wal2json_escape_identifier(text); Type: FUNCTION; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE FUNCTION realtime.wal2json_escape_identifier(name text) RETURNS text
    LANGUAGE sql IMMUTABLE STRICT
    AS $$
  -- Prefix `\`, `,`, `.`, and any whitespace with `\`
  SELECT regexp_replace(name, '([\\,.[:space:]])', '\\\1', 'g')
$$;


ALTER FUNCTION realtime.wal2json_escape_identifier(name text) OWNER TO supabase_realtime_admin;

--
-- Name: allow_any_operation(text[]); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.allow_any_operation(expected_operations text[]) RETURNS boolean
    LANGUAGE sql STABLE
    AS $$
  WITH current_operation AS (
    SELECT storage.operation() AS raw_operation
  ),
  normalized AS (
    SELECT CASE
      WHEN raw_operation LIKE 'storage.%' THEN substr(raw_operation, 9)
      ELSE raw_operation
    END AS current_operation
    FROM current_operation
  )
  SELECT EXISTS (
    SELECT 1
    FROM normalized n
    CROSS JOIN LATERAL unnest(expected_operations) AS expected_operation
    WHERE expected_operation IS NOT NULL
      AND expected_operation <> ''
      AND n.current_operation = CASE
        WHEN expected_operation LIKE 'storage.%' THEN substr(expected_operation, 9)
        ELSE expected_operation
      END
  );
$$;


ALTER FUNCTION storage.allow_any_operation(expected_operations text[]) OWNER TO supabase_storage_admin;

--
-- Name: allow_only_operation(text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.allow_only_operation(expected_operation text) RETURNS boolean
    LANGUAGE sql STABLE
    AS $$
  WITH current_operation AS (
    SELECT storage.operation() AS raw_operation
  ),
  normalized AS (
    SELECT
      CASE
        WHEN raw_operation LIKE 'storage.%' THEN substr(raw_operation, 9)
        ELSE raw_operation
      END AS current_operation,
      CASE
        WHEN expected_operation LIKE 'storage.%' THEN substr(expected_operation, 9)
        ELSE expected_operation
      END AS requested_operation
    FROM current_operation
  )
  SELECT CASE
    WHEN requested_operation IS NULL OR requested_operation = '' THEN FALSE
    ELSE COALESCE(current_operation = requested_operation, FALSE)
  END
  FROM normalized;
$$;


ALTER FUNCTION storage.allow_only_operation(expected_operation text) OWNER TO supabase_storage_admin;

--
-- Name: can_insert_object(text, text, uuid, jsonb); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.can_insert_object(bucketid text, name text, owner uuid, metadata jsonb) RETURNS void
    LANGUAGE plpgsql
    AS $$
BEGIN
  INSERT INTO "storage"."objects" ("bucket_id", "name", "owner", "metadata") VALUES (bucketid, name, owner, metadata);
  -- hack to rollback the successful insert
  RAISE sqlstate 'PT200' using
  message = 'ROLLBACK',
  detail = 'rollback successful insert';
END
$$;


ALTER FUNCTION storage.can_insert_object(bucketid text, name text, owner uuid, metadata jsonb) OWNER TO supabase_storage_admin;

--
-- Name: enforce_bucket_name_length(); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.enforce_bucket_name_length() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
begin
    if length(new.name) > 100 then
        raise exception 'bucket name "%" is too long (% characters). Max is 100.', new.name, length(new.name);
    end if;
    return new;
end;
$$;


ALTER FUNCTION storage.enforce_bucket_name_length() OWNER TO supabase_storage_admin;

--
-- Name: extension(text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.extension(name text) RETURNS text
    LANGUAGE plpgsql IMMUTABLE
    AS $$
DECLARE
    _parts text[];
    _filename text;
BEGIN
    -- Split on "/" to get path segments
    SELECT string_to_array(name, '/') INTO _parts;
    -- Get the last path segment (the actual filename)
    SELECT _parts[array_length(_parts, 1)] INTO _filename;
    -- Extract extension: reverse, split on '.', then reverse again
    RETURN reverse(split_part(reverse(_filename), '.', 1));
END
$$;


ALTER FUNCTION storage.extension(name text) OWNER TO supabase_storage_admin;

--
-- Name: filename(text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.filename(name text) RETURNS text
    LANGUAGE plpgsql IMMUTABLE
    AS $$
DECLARE
    _parts text[];
BEGIN
    SELECT string_to_array(name, '/') INTO _parts;
    RETURN _parts[array_length(_parts, 1)];
END
$$;


ALTER FUNCTION storage.filename(name text) OWNER TO supabase_storage_admin;

--
-- Name: foldername(text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.foldername(name text) RETURNS text[]
    LANGUAGE plpgsql IMMUTABLE
    AS $$
DECLARE
    _parts text[];
BEGIN
    -- Split on "/" to get path segments
    SELECT string_to_array(name, '/') INTO _parts;
    -- Return everything except the last segment
    RETURN _parts[1 : array_length(_parts,1) - 1];
END
$$;


ALTER FUNCTION storage.foldername(name text) OWNER TO supabase_storage_admin;

--
-- Name: get_common_prefix(text, text, text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.get_common_prefix(p_key text, p_prefix text, p_delimiter text) RETURNS text
    LANGUAGE sql IMMUTABLE
    AS $$
SELECT CASE
    WHEN position(p_delimiter IN substring(p_key FROM length(p_prefix) + 1)) > 0
    THEN left(p_key, length(p_prefix) + position(p_delimiter IN substring(p_key FROM length(p_prefix) + 1)))
    ELSE NULL
END;
$$;


ALTER FUNCTION storage.get_common_prefix(p_key text, p_prefix text, p_delimiter text) OWNER TO supabase_storage_admin;

--
-- Name: get_size_by_bucket(); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.get_size_by_bucket() RETURNS TABLE(size bigint, bucket_id text)
    LANGUAGE plpgsql STABLE
    AS $$
BEGIN
    return query
        select sum((metadata->>'size')::bigint)::bigint as size, obj.bucket_id
        from "storage".objects as obj
        group by obj.bucket_id;
END
$$;


ALTER FUNCTION storage.get_size_by_bucket() OWNER TO supabase_storage_admin;

--
-- Name: list_multipart_uploads_with_delimiter(text, text, text, integer, text, text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.list_multipart_uploads_with_delimiter(bucket_id text, prefix_param text, delimiter_param text, max_keys integer DEFAULT 100, next_key_token text DEFAULT ''::text, next_upload_token text DEFAULT ''::text) RETURNS TABLE(key text, id text, created_at timestamp with time zone)
    LANGUAGE plpgsql
    AS $_$
BEGIN
    RETURN QUERY EXECUTE
        'SELECT DISTINCT ON(key COLLATE "C") * from (
            SELECT
                CASE
                    WHEN position($2 IN substring(key from length($1) + 1)) > 0 THEN
                        substring(key from 1 for length($1) + position($2 IN substring(key from length($1) + 1)))
                    ELSE
                        key
                END AS key, id, created_at
            FROM
                storage.s3_multipart_uploads
            WHERE
                bucket_id = $5 AND
                key ILIKE $1 || ''%'' AND
                CASE
                    WHEN $4 != '''' AND $6 = '''' THEN
                        CASE
                            WHEN position($2 IN substring(key from length($1) + 1)) > 0 THEN
                                substring(key from 1 for length($1) + position($2 IN substring(key from length($1) + 1))) COLLATE "C" > $4
                            ELSE
                                key COLLATE "C" > $4
                            END
                    ELSE
                        true
                END AND
                CASE
                    WHEN $6 != '''' THEN
                        id COLLATE "C" > $6
                    ELSE
                        true
                    END
            ORDER BY
                key COLLATE "C" ASC, created_at ASC) as e order by key COLLATE "C" LIMIT $3'
        USING prefix_param, delimiter_param, max_keys, next_key_token, bucket_id, next_upload_token;
END;
$_$;


ALTER FUNCTION storage.list_multipart_uploads_with_delimiter(bucket_id text, prefix_param text, delimiter_param text, max_keys integer, next_key_token text, next_upload_token text) OWNER TO supabase_storage_admin;

--
-- Name: list_objects_with_delimiter(text, text, text, integer, text, text, text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.list_objects_with_delimiter(_bucket_id text, prefix_param text, delimiter_param text, max_keys integer DEFAULT 100, start_after text DEFAULT ''::text, next_token text DEFAULT ''::text, sort_order text DEFAULT 'asc'::text) RETURNS TABLE(name text, id uuid, metadata jsonb, updated_at timestamp with time zone, created_at timestamp with time zone, last_accessed_at timestamp with time zone)
    LANGUAGE plpgsql STABLE
    AS $_$
DECLARE
    v_peek_name TEXT;
    v_current RECORD;
    v_common_prefix TEXT;

    -- Configuration
    v_is_asc BOOLEAN;
    v_prefix TEXT;
    v_start TEXT;
    v_upper_bound TEXT;
    v_file_batch_size INT;

    -- Seek state
    v_next_seek TEXT;
    v_count INT := 0;

    -- Dynamic SQL for batch query only
    v_batch_query TEXT;

BEGIN
    -- ========================================================================
    -- INITIALIZATION
    -- ========================================================================
    v_is_asc := lower(coalesce(sort_order, 'asc')) = 'asc';
    v_prefix := coalesce(prefix_param, '');
    v_start := CASE WHEN coalesce(next_token, '') <> '' THEN next_token ELSE coalesce(start_after, '') END;
    v_file_batch_size := LEAST(GREATEST(max_keys * 2, 100), 1000);

    -- Calculate upper bound for prefix filtering (bytewise, using COLLATE "C")
    IF v_prefix = '' THEN
        v_upper_bound := NULL;
    ELSIF right(v_prefix, 1) = delimiter_param THEN
        v_upper_bound := left(v_prefix, -1) || chr(ascii(delimiter_param) + 1);
    ELSE
        v_upper_bound := left(v_prefix, -1) || chr(ascii(right(v_prefix, 1)) + 1);
    END IF;

    -- Build batch query (dynamic SQL - called infrequently, amortized over many rows)
    IF v_is_asc THEN
        IF v_upper_bound IS NOT NULL THEN
            v_batch_query := 'SELECT o.name, o.id, o.updated_at, o.created_at, o.last_accessed_at, o.metadata ' ||
                'FROM storage.objects o WHERE o.bucket_id = $1 AND o.name COLLATE "C" >= $2 ' ||
                'AND o.name COLLATE "C" < $3 ORDER BY o.name COLLATE "C" ASC LIMIT $4';
        ELSE
            v_batch_query := 'SELECT o.name, o.id, o.updated_at, o.created_at, o.last_accessed_at, o.metadata ' ||
                'FROM storage.objects o WHERE o.bucket_id = $1 AND o.name COLLATE "C" >= $2 ' ||
                'ORDER BY o.name COLLATE "C" ASC LIMIT $4';
        END IF;
    ELSE
        IF v_upper_bound IS NOT NULL THEN
            v_batch_query := 'SELECT o.name, o.id, o.updated_at, o.created_at, o.last_accessed_at, o.metadata ' ||
                'FROM storage.objects o WHERE o.bucket_id = $1 AND o.name COLLATE "C" < $2 ' ||
                'AND o.name COLLATE "C" >= $3 ORDER BY o.name COLLATE "C" DESC LIMIT $4';
        ELSE
            v_batch_query := 'SELECT o.name, o.id, o.updated_at, o.created_at, o.last_accessed_at, o.metadata ' ||
                'FROM storage.objects o WHERE o.bucket_id = $1 AND o.name COLLATE "C" < $2 ' ||
                'ORDER BY o.name COLLATE "C" DESC LIMIT $4';
        END IF;
    END IF;

    -- ========================================================================
    -- SEEK INITIALIZATION: Determine starting position
    -- ========================================================================
    IF v_start = '' THEN
        IF v_is_asc THEN
            v_next_seek := v_prefix;
        ELSE
            -- DESC without cursor: find the last item in range
            IF v_upper_bound IS NOT NULL THEN
                SELECT o.name INTO v_next_seek FROM storage.objects o
                WHERE o.bucket_id = _bucket_id AND o.name COLLATE "C" >= v_prefix AND o.name COLLATE "C" < v_upper_bound
                ORDER BY o.name COLLATE "C" DESC LIMIT 1;
            ELSIF v_prefix <> '' THEN
                SELECT o.name INTO v_next_seek FROM storage.objects o
                WHERE o.bucket_id = _bucket_id AND o.name COLLATE "C" >= v_prefix
                ORDER BY o.name COLLATE "C" DESC LIMIT 1;
            ELSE
                SELECT o.name INTO v_next_seek FROM storage.objects o
                WHERE o.bucket_id = _bucket_id
                ORDER BY o.name COLLATE "C" DESC LIMIT 1;
            END IF;

            IF v_next_seek IS NOT NULL THEN
                v_next_seek := v_next_seek || delimiter_param;
            ELSE
                RETURN;
            END IF;
        END IF;
    ELSE
        -- Cursor provided: determine if it refers to a folder or leaf
        IF EXISTS (
            SELECT 1 FROM storage.objects o
            WHERE o.bucket_id = _bucket_id
              AND o.name COLLATE "C" LIKE v_start || delimiter_param || '%'
            LIMIT 1
        ) THEN
            -- Cursor refers to a folder
            IF v_is_asc THEN
                v_next_seek := v_start || chr(ascii(delimiter_param) + 1);
            ELSE
                v_next_seek := v_start || delimiter_param;
            END IF;
        ELSE
            -- Cursor refers to a leaf object
            IF v_is_asc THEN
                v_next_seek := v_start || delimiter_param;
            ELSE
                v_next_seek := v_start;
            END IF;
        END IF;
    END IF;

    -- ========================================================================
    -- MAIN LOOP: Hybrid peek-then-batch algorithm
    -- Uses STATIC SQL for peek (hot path) and DYNAMIC SQL for batch
    -- ========================================================================
    LOOP
        EXIT WHEN v_count >= max_keys;

        -- STEP 1: PEEK using STATIC SQL (plan cached, very fast)
        IF v_is_asc THEN
            IF v_upper_bound IS NOT NULL THEN
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = _bucket_id AND o.name COLLATE "C" >= v_next_seek AND o.name COLLATE "C" < v_upper_bound
                ORDER BY o.name COLLATE "C" ASC LIMIT 1;
            ELSE
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = _bucket_id AND o.name COLLATE "C" >= v_next_seek
                ORDER BY o.name COLLATE "C" ASC LIMIT 1;
            END IF;
        ELSE
            IF v_upper_bound IS NOT NULL THEN
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = _bucket_id AND o.name COLLATE "C" < v_next_seek AND o.name COLLATE "C" >= v_prefix
                ORDER BY o.name COLLATE "C" DESC LIMIT 1;
            ELSIF v_prefix <> '' THEN
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = _bucket_id AND o.name COLLATE "C" < v_next_seek AND o.name COLLATE "C" >= v_prefix
                ORDER BY o.name COLLATE "C" DESC LIMIT 1;
            ELSE
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = _bucket_id AND o.name COLLATE "C" < v_next_seek
                ORDER BY o.name COLLATE "C" DESC LIMIT 1;
            END IF;
        END IF;

        EXIT WHEN v_peek_name IS NULL;

        -- STEP 2: Check if this is a FOLDER or FILE
        v_common_prefix := storage.get_common_prefix(v_peek_name, v_prefix, delimiter_param);

        IF v_common_prefix IS NOT NULL THEN
            -- FOLDER: Emit and skip to next folder (no heap access needed)
            name := rtrim(v_common_prefix, delimiter_param);
            id := NULL;
            updated_at := NULL;
            created_at := NULL;
            last_accessed_at := NULL;
            metadata := NULL;
            RETURN NEXT;
            v_count := v_count + 1;

            -- Advance seek past the folder range
            IF v_is_asc THEN
                v_next_seek := left(v_common_prefix, -1) || chr(ascii(delimiter_param) + 1);
            ELSE
                v_next_seek := v_common_prefix;
            END IF;
        ELSE
            -- FILE: Batch fetch using DYNAMIC SQL (overhead amortized over many rows)
            -- For ASC: upper_bound is the exclusive upper limit (< condition)
            -- For DESC: prefix is the inclusive lower limit (>= condition)
            FOR v_current IN EXECUTE v_batch_query USING _bucket_id, v_next_seek,
                CASE WHEN v_is_asc THEN COALESCE(v_upper_bound, v_prefix) ELSE v_prefix END, v_file_batch_size
            LOOP
                v_common_prefix := storage.get_common_prefix(v_current.name, v_prefix, delimiter_param);

                IF v_common_prefix IS NOT NULL THEN
                    -- Hit a folder: exit batch, let peek handle it
                    v_next_seek := v_current.name;
                    EXIT;
                END IF;

                -- Emit file
                name := v_current.name;
                id := v_current.id;
                updated_at := v_current.updated_at;
                created_at := v_current.created_at;
                last_accessed_at := v_current.last_accessed_at;
                metadata := v_current.metadata;
                RETURN NEXT;
                v_count := v_count + 1;

                -- Advance seek past this file
                IF v_is_asc THEN
                    v_next_seek := v_current.name || delimiter_param;
                ELSE
                    v_next_seek := v_current.name;
                END IF;

                EXIT WHEN v_count >= max_keys;
            END LOOP;
        END IF;
    END LOOP;
END;
$_$;


ALTER FUNCTION storage.list_objects_with_delimiter(_bucket_id text, prefix_param text, delimiter_param text, max_keys integer, start_after text, next_token text, sort_order text) OWNER TO supabase_storage_admin;

--
-- Name: operation(); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.operation() RETURNS text
    LANGUAGE plpgsql STABLE
    AS $$
BEGIN
    RETURN current_setting('storage.operation', true);
END;
$$;


ALTER FUNCTION storage.operation() OWNER TO supabase_storage_admin;

--
-- Name: protect_delete(); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.protect_delete() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    -- Check if storage.allow_delete_query is set to 'true'
    IF COALESCE(current_setting('storage.allow_delete_query', true), 'false') != 'true' THEN
        RAISE EXCEPTION 'Direct deletion from storage tables is not allowed. Use the Storage API instead.'
            USING HINT = 'This prevents accidental data loss from orphaned objects.',
                  ERRCODE = '42501';
    END IF;
    RETURN NULL;
END;
$$;


ALTER FUNCTION storage.protect_delete() OWNER TO supabase_storage_admin;

--
-- Name: search(text, text, integer, integer, integer, text, text, text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.search(prefix text, bucketname text, limits integer DEFAULT 100, levels integer DEFAULT 1, offsets integer DEFAULT 0, search text DEFAULT ''::text, sortcolumn text DEFAULT 'name'::text, sortorder text DEFAULT 'asc'::text) RETURNS TABLE(name text, id uuid, updated_at timestamp with time zone, created_at timestamp with time zone, last_accessed_at timestamp with time zone, metadata jsonb)
    LANGUAGE plpgsql STABLE
    AS $_$
DECLARE
    v_peek_name TEXT;
    v_current RECORD;
    v_common_prefix TEXT;
    v_delimiter CONSTANT TEXT := '/';

    -- Configuration
    v_limit INT;
    v_prefix TEXT;
    v_prefix_lower TEXT;
    v_prefix_len INT;
    v_prefix_start INT;
    v_combined_levels INT;
    v_is_asc BOOLEAN;
    v_order_by TEXT;
    v_sort_order TEXT;
    v_upper_bound TEXT;
    v_file_batch_size INT;

    -- Dynamic SQL for batch query only
    v_batch_query TEXT;

    -- Seek state
    v_next_seek TEXT;
    v_count INT := 0;
    v_skipped INT := 0;
BEGIN
    -- ========================================================================
    -- INITIALIZATION
    -- ========================================================================
    v_limit := LEAST(coalesce(limits, 100), 1500);
    v_prefix := coalesce(prefix, '') || coalesce(search, '');
    v_prefix_lower := lower(v_prefix);
    v_prefix_len := length(coalesce(prefix, ''));
    v_prefix_start := coalesce(array_length(string_to_array(coalesce(prefix, ''), v_delimiter), 1), 1);
    v_combined_levels := coalesce(array_length(string_to_array(v_prefix, v_delimiter), 1), 1);
    v_is_asc := lower(coalesce(sortorder, 'asc')) = 'asc';
    v_file_batch_size := LEAST(GREATEST(v_limit * 2, 100), 1000);

    -- Validate sort column
    CASE lower(coalesce(sortcolumn, 'name'))
        WHEN 'name' THEN v_order_by := 'name';
        WHEN 'updated_at' THEN v_order_by := 'updated_at';
        WHEN 'created_at' THEN v_order_by := 'created_at';
        WHEN 'last_accessed_at' THEN v_order_by := 'last_accessed_at';
        ELSE v_order_by := 'name';
    END CASE;

    v_sort_order := CASE WHEN v_is_asc THEN 'asc' ELSE 'desc' END;

    -- ========================================================================
    -- NON-NAME SORTING: Use path_tokens approach
    -- ========================================================================
    IF v_order_by != 'name' THEN
        RETURN QUERY EXECUTE format(
            $sql$
            WITH folders AS (
                SELECT array_to_string(path_tokens[$1:$2], '/') AS folder
                FROM storage.objects
                WHERE objects.name ILIKE $3 || '%%'
                  AND bucket_id = $4
                  AND array_length(objects.path_tokens, 1) <> $2
                GROUP BY folder
                ORDER BY folder %s
            )
            (SELECT folder AS "name",
                   NULL::uuid AS id,
                   NULL::timestamptz AS updated_at,
                   NULL::timestamptz AS created_at,
                   NULL::timestamptz AS last_accessed_at,
                   NULL::jsonb AS metadata FROM folders)
            UNION ALL
            (SELECT array_to_string(path_tokens[$1:$2], '/') AS "name",
                   id, updated_at, created_at, last_accessed_at, metadata
             FROM storage.objects
             WHERE objects.name ILIKE $3 || '%%'
               AND bucket_id = $4
               AND array_length(objects.path_tokens, 1) = $2
             ORDER BY %I %s)
            LIMIT $5 OFFSET $6
            $sql$, v_sort_order, v_order_by, v_sort_order
        ) USING v_prefix_start, v_combined_levels, v_prefix, bucketname, v_limit, offsets;
        RETURN;
    END IF;

    -- ========================================================================
    -- NAME SORTING: Hybrid skip-scan with batch optimization
    -- ========================================================================

    -- Calculate upper bound for prefix filtering
    IF v_prefix_lower = '' THEN
        v_upper_bound := NULL;
    ELSIF right(v_prefix_lower, 1) = v_delimiter THEN
        v_upper_bound := left(v_prefix_lower, -1) || chr(ascii(v_delimiter) + 1);
    ELSE
        v_upper_bound := left(v_prefix_lower, -1) || chr(ascii(right(v_prefix_lower, 1)) + 1);
    END IF;

    -- Build batch query (dynamic SQL - called infrequently, amortized over many rows)
    IF v_is_asc THEN
        IF v_upper_bound IS NOT NULL THEN
            v_batch_query := 'SELECT o.name, o.id, o.updated_at, o.created_at, o.last_accessed_at, o.metadata ' ||
                'FROM storage.objects o WHERE o.bucket_id = $1 AND lower(o.name) COLLATE "C" >= $2 ' ||
                'AND lower(o.name) COLLATE "C" < $3 ORDER BY lower(o.name) COLLATE "C" ASC LIMIT $4';
        ELSE
            v_batch_query := 'SELECT o.name, o.id, o.updated_at, o.created_at, o.last_accessed_at, o.metadata ' ||
                'FROM storage.objects o WHERE o.bucket_id = $1 AND lower(o.name) COLLATE "C" >= $2 ' ||
                'ORDER BY lower(o.name) COLLATE "C" ASC LIMIT $4';
        END IF;
    ELSE
        IF v_upper_bound IS NOT NULL THEN
            v_batch_query := 'SELECT o.name, o.id, o.updated_at, o.created_at, o.last_accessed_at, o.metadata ' ||
                'FROM storage.objects o WHERE o.bucket_id = $1 AND lower(o.name) COLLATE "C" < $2 ' ||
                'AND lower(o.name) COLLATE "C" >= $3 ORDER BY lower(o.name) COLLATE "C" DESC LIMIT $4';
        ELSE
            v_batch_query := 'SELECT o.name, o.id, o.updated_at, o.created_at, o.last_accessed_at, o.metadata ' ||
                'FROM storage.objects o WHERE o.bucket_id = $1 AND lower(o.name) COLLATE "C" < $2 ' ||
                'ORDER BY lower(o.name) COLLATE "C" DESC LIMIT $4';
        END IF;
    END IF;

    -- Initialize seek position
    IF v_is_asc THEN
        v_next_seek := v_prefix_lower;
    ELSE
        -- DESC: find the last item in range first (static SQL)
        IF v_upper_bound IS NOT NULL THEN
            SELECT o.name INTO v_peek_name FROM storage.objects o
            WHERE o.bucket_id = bucketname AND lower(o.name) COLLATE "C" >= v_prefix_lower AND lower(o.name) COLLATE "C" < v_upper_bound
            ORDER BY lower(o.name) COLLATE "C" DESC LIMIT 1;
        ELSIF v_prefix_lower <> '' THEN
            SELECT o.name INTO v_peek_name FROM storage.objects o
            WHERE o.bucket_id = bucketname AND lower(o.name) COLLATE "C" >= v_prefix_lower
            ORDER BY lower(o.name) COLLATE "C" DESC LIMIT 1;
        ELSE
            SELECT o.name INTO v_peek_name FROM storage.objects o
            WHERE o.bucket_id = bucketname
            ORDER BY lower(o.name) COLLATE "C" DESC LIMIT 1;
        END IF;

        IF v_peek_name IS NOT NULL THEN
            v_next_seek := lower(v_peek_name) || v_delimiter;
        ELSE
            RETURN;
        END IF;
    END IF;

    -- ========================================================================
    -- MAIN LOOP: Hybrid peek-then-batch algorithm
    -- Uses STATIC SQL for peek (hot path) and DYNAMIC SQL for batch
    -- ========================================================================
    LOOP
        EXIT WHEN v_count >= v_limit;

        -- STEP 1: PEEK using STATIC SQL (plan cached, very fast)
        IF v_is_asc THEN
            IF v_upper_bound IS NOT NULL THEN
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = bucketname AND lower(o.name) COLLATE "C" >= v_next_seek AND lower(o.name) COLLATE "C" < v_upper_bound
                ORDER BY lower(o.name) COLLATE "C" ASC LIMIT 1;
            ELSE
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = bucketname AND lower(o.name) COLLATE "C" >= v_next_seek
                ORDER BY lower(o.name) COLLATE "C" ASC LIMIT 1;
            END IF;
        ELSE
            IF v_upper_bound IS NOT NULL THEN
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = bucketname AND lower(o.name) COLLATE "C" < v_next_seek AND lower(o.name) COLLATE "C" >= v_prefix_lower
                ORDER BY lower(o.name) COLLATE "C" DESC LIMIT 1;
            ELSIF v_prefix_lower <> '' THEN
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = bucketname AND lower(o.name) COLLATE "C" < v_next_seek AND lower(o.name) COLLATE "C" >= v_prefix_lower
                ORDER BY lower(o.name) COLLATE "C" DESC LIMIT 1;
            ELSE
                SELECT o.name INTO v_peek_name FROM storage.objects o
                WHERE o.bucket_id = bucketname AND lower(o.name) COLLATE "C" < v_next_seek
                ORDER BY lower(o.name) COLLATE "C" DESC LIMIT 1;
            END IF;
        END IF;

        EXIT WHEN v_peek_name IS NULL;

        -- STEP 2: Check if this is a FOLDER or FILE
        v_common_prefix := storage.get_common_prefix(lower(v_peek_name), v_prefix_lower, v_delimiter);

        IF v_common_prefix IS NOT NULL THEN
            -- FOLDER: Handle offset, emit if needed, skip to next folder
            IF v_skipped < offsets THEN
                v_skipped := v_skipped + 1;
            ELSE
                name := substring(rtrim(storage.get_common_prefix(v_peek_name, v_prefix, v_delimiter), v_delimiter) from v_prefix_len + 1);
                id := NULL;
                updated_at := NULL;
                created_at := NULL;
                last_accessed_at := NULL;
                metadata := NULL;
                RETURN NEXT;
                v_count := v_count + 1;
            END IF;

            -- Advance seek past the folder range
            IF v_is_asc THEN
                v_next_seek := lower(left(v_common_prefix, -1)) || chr(ascii(v_delimiter) + 1);
            ELSE
                v_next_seek := lower(v_common_prefix);
            END IF;
        ELSE
            -- FILE: Batch fetch using DYNAMIC SQL (overhead amortized over many rows)
            -- For ASC: upper_bound is the exclusive upper limit (< condition)
            -- For DESC: prefix_lower is the inclusive lower limit (>= condition)
            FOR v_current IN EXECUTE v_batch_query
                USING bucketname, v_next_seek,
                    CASE WHEN v_is_asc THEN COALESCE(v_upper_bound, v_prefix_lower) ELSE v_prefix_lower END, v_file_batch_size
            LOOP
                v_common_prefix := storage.get_common_prefix(lower(v_current.name), v_prefix_lower, v_delimiter);

                IF v_common_prefix IS NOT NULL THEN
                    -- Hit a folder: exit batch, let peek handle it
                    v_next_seek := lower(v_current.name);
                    EXIT;
                END IF;

                -- Handle offset skipping
                IF v_skipped < offsets THEN
                    v_skipped := v_skipped + 1;
                ELSE
                    -- Emit file
                    name := substring(v_current.name from v_prefix_len + 1);
                    id := v_current.id;
                    updated_at := v_current.updated_at;
                    created_at := v_current.created_at;
                    last_accessed_at := v_current.last_accessed_at;
                    metadata := v_current.metadata;
                    RETURN NEXT;
                    v_count := v_count + 1;
                END IF;

                -- Advance seek past this file
                IF v_is_asc THEN
                    v_next_seek := lower(v_current.name) || v_delimiter;
                ELSE
                    v_next_seek := lower(v_current.name);
                END IF;

                EXIT WHEN v_count >= v_limit;
            END LOOP;
        END IF;
    END LOOP;
END;
$_$;


ALTER FUNCTION storage.search(prefix text, bucketname text, limits integer, levels integer, offsets integer, search text, sortcolumn text, sortorder text) OWNER TO supabase_storage_admin;

--
-- Name: search_by_timestamp(text, text, integer, integer, text, text, text, text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.search_by_timestamp(p_prefix text, p_bucket_id text, p_limit integer, p_level integer, p_start_after text, p_sort_order text, p_sort_column text, p_sort_column_after text) RETURNS TABLE(key text, name text, id uuid, updated_at timestamp with time zone, created_at timestamp with time zone, last_accessed_at timestamp with time zone, metadata jsonb)
    LANGUAGE plpgsql STABLE
    AS $_$
DECLARE
    v_cursor_op text;
    v_query text;
    v_prefix text;
    v_sort_order text;
    v_sort_column text;
BEGIN
    v_prefix := coalesce(p_prefix, '');

    -- Defense-in-depth: this function is independently reachable and must
    -- not trust p_sort_order/p_sort_column to already be validated by a
    -- caller. Normalize to the same strict allow-list storage.search_v2
    -- uses before interpolating anything into dynamic SQL below.
    v_sort_order := lower(coalesce(p_sort_order, 'asc'));
    IF v_sort_order NOT IN ('asc', 'desc') THEN
        v_sort_order := 'asc';
    END IF;

    v_sort_column := lower(coalesce(p_sort_column, 'updated_at'));
    IF v_sort_column NOT IN ('updated_at', 'created_at') THEN
        v_sort_column := 'updated_at';
    END IF;

    IF v_sort_order = 'asc' THEN
        v_cursor_op := '>';
    ELSE
        v_cursor_op := '<';
    END IF;

    v_query := format($sql$
        WITH raw_objects AS (
            SELECT
                o.name AS obj_name,
                o.id AS obj_id,
                o.updated_at AS obj_updated_at,
                o.created_at AS obj_created_at,
                o.last_accessed_at AS obj_last_accessed_at,
                o.metadata AS obj_metadata,
                storage.get_common_prefix(o.name, $1, '/') AS common_prefix
            FROM storage.objects o
            WHERE o.bucket_id = $2
              AND o.name COLLATE "C" LIKE $1 || '%%'
        ),
        -- Aggregate common prefixes (folders)
        -- Both created_at and updated_at use MIN(obj_created_at) to match the old prefixes table behavior
        aggregated_prefixes AS (
            SELECT
                rtrim(common_prefix, '/') AS name,
                NULL::uuid AS id,
                MIN(obj_created_at) AS updated_at,
                MIN(obj_created_at) AS created_at,
                NULL::timestamptz AS last_accessed_at,
                NULL::jsonb AS metadata,
                TRUE AS is_prefix
            FROM raw_objects
            WHERE common_prefix IS NOT NULL
            GROUP BY common_prefix
        ),
        leaf_objects AS (
            SELECT
                obj_name AS name,
                obj_id AS id,
                obj_updated_at AS updated_at,
                obj_created_at AS created_at,
                obj_last_accessed_at AS last_accessed_at,
                obj_metadata AS metadata,
                FALSE AS is_prefix
            FROM raw_objects
            WHERE common_prefix IS NULL
        ),
        combined AS (
            SELECT * FROM aggregated_prefixes
            UNION ALL
            SELECT * FROM leaf_objects
        ),
        filtered AS (
            SELECT *
            FROM combined
            WHERE (
                $5 = ''
                OR ROW(
                    date_trunc('milliseconds', %I),
                    name COLLATE "C"
                ) %s ROW(
                    COALESCE(NULLIF($6, '')::timestamptz, 'epoch'::timestamptz),
                    $5
                )
            )
        )
        SELECT
            split_part(name, '/', $3) AS key,
            name,
            id,
            updated_at,
            created_at,
            last_accessed_at,
            metadata
        FROM filtered
        ORDER BY
            COALESCE(date_trunc('milliseconds', %I), 'epoch'::timestamptz) %s,
            name COLLATE "C" %s
        LIMIT $4
    $sql$,
        v_sort_column,
        v_cursor_op,
        v_sort_column,
        v_sort_order,
        v_sort_order
    );

    RETURN QUERY EXECUTE v_query
    USING v_prefix, p_bucket_id, p_level, p_limit, p_start_after, p_sort_column_after;
END;
$_$;


ALTER FUNCTION storage.search_by_timestamp(p_prefix text, p_bucket_id text, p_limit integer, p_level integer, p_start_after text, p_sort_order text, p_sort_column text, p_sort_column_after text) OWNER TO supabase_storage_admin;

--
-- Name: search_v2(text, text, integer, integer, text, text, text, text); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.search_v2(prefix text, bucket_name text, limits integer DEFAULT 100, levels integer DEFAULT 1, start_after text DEFAULT ''::text, sort_order text DEFAULT 'asc'::text, sort_column text DEFAULT 'name'::text, sort_column_after text DEFAULT ''::text) RETURNS TABLE(key text, name text, id uuid, updated_at timestamp with time zone, created_at timestamp with time zone, last_accessed_at timestamp with time zone, metadata jsonb)
    LANGUAGE plpgsql STABLE
    AS $$
DECLARE
    v_sort_col text;
    v_sort_ord text;
    v_limit int;
BEGIN
    -- Cap limit to maximum of 1500 records
    v_limit := LEAST(coalesce(limits, 100), 1500);

    -- Validate and normalize sort_order
    v_sort_ord := lower(coalesce(sort_order, 'asc'));
    IF v_sort_ord NOT IN ('asc', 'desc') THEN
        v_sort_ord := 'asc';
    END IF;

    -- Validate and normalize sort_column
    v_sort_col := lower(coalesce(sort_column, 'name'));
    IF v_sort_col NOT IN ('name', 'updated_at', 'created_at') THEN
        v_sort_col := 'name';
    END IF;

    -- Route to appropriate implementation
    IF v_sort_col = 'name' THEN
        -- Use list_objects_with_delimiter for name sorting (most efficient: O(k * log n))
        RETURN QUERY
        SELECT
            split_part(l.name, '/', levels) AS key,
            l.name AS name,
            l.id,
            l.updated_at,
            l.created_at,
            l.last_accessed_at,
            l.metadata
        FROM storage.list_objects_with_delimiter(
            bucket_name,
            coalesce(prefix, ''),
            '/',
            v_limit,
            start_after,
            '',
            v_sort_ord
        ) l;
    ELSE
        -- Use aggregation approach for timestamp sorting
        -- Not efficient for large datasets but supports correct pagination
        RETURN QUERY SELECT * FROM storage.search_by_timestamp(
            prefix, bucket_name, v_limit, levels, start_after,
            v_sort_ord, v_sort_col, sort_column_after
        );
    END IF;
END;
$$;


ALTER FUNCTION storage.search_v2(prefix text, bucket_name text, limits integer, levels integer, start_after text, sort_order text, sort_column text, sort_column_after text) OWNER TO supabase_storage_admin;

--
-- Name: update_updated_at_column(); Type: FUNCTION; Schema: storage; Owner: supabase_storage_admin
--

CREATE FUNCTION storage.update_updated_at_column() RETURNS trigger
    LANGUAGE plpgsql
    AS $$
BEGIN
    NEW.updated_at = now();
    RETURN NEW; 
END;
$$;


ALTER FUNCTION storage.update_updated_at_column() OWNER TO supabase_storage_admin;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: audit_log_entries; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.audit_log_entries (
    instance_id uuid,
    id uuid NOT NULL,
    payload json,
    created_at timestamp with time zone,
    ip_address character varying(64) DEFAULT ''::character varying NOT NULL
);


ALTER TABLE auth.audit_log_entries OWNER TO supabase_auth_admin;

--
-- Name: TABLE audit_log_entries; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.audit_log_entries IS 'Auth: Audit trail for user actions.';


--
-- Name: custom_oauth_providers; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.custom_oauth_providers (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    provider_type text NOT NULL,
    identifier text NOT NULL,
    name text NOT NULL,
    client_id text NOT NULL,
    client_secret text NOT NULL,
    acceptable_client_ids text[] DEFAULT '{}'::text[] NOT NULL,
    scopes text[] DEFAULT '{}'::text[] NOT NULL,
    pkce_enabled boolean DEFAULT true NOT NULL,
    attribute_mapping jsonb DEFAULT '{}'::jsonb NOT NULL,
    authorization_params jsonb DEFAULT '{}'::jsonb NOT NULL,
    enabled boolean DEFAULT true NOT NULL,
    email_optional boolean DEFAULT false NOT NULL,
    issuer text,
    discovery_url text,
    skip_nonce_check boolean DEFAULT false NOT NULL,
    cached_discovery jsonb,
    discovery_cached_at timestamp with time zone,
    authorization_url text,
    token_url text,
    userinfo_url text,
    jwks_uri text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    custom_claims_allowlist text[] DEFAULT '{}'::text[] NOT NULL,
    CONSTRAINT custom_oauth_providers_authorization_url_https CHECK (((authorization_url IS NULL) OR (authorization_url ~~ 'https://%'::text))),
    CONSTRAINT custom_oauth_providers_authorization_url_length CHECK (((authorization_url IS NULL) OR (char_length(authorization_url) <= 2048))),
    CONSTRAINT custom_oauth_providers_client_id_length CHECK (((char_length(client_id) >= 1) AND (char_length(client_id) <= 512))),
    CONSTRAINT custom_oauth_providers_discovery_url_length CHECK (((discovery_url IS NULL) OR (char_length(discovery_url) <= 2048))),
    CONSTRAINT custom_oauth_providers_identifier_format CHECK ((identifier ~ '^[a-z0-9][a-z0-9:-]{0,48}[a-z0-9]$'::text)),
    CONSTRAINT custom_oauth_providers_issuer_length CHECK (((issuer IS NULL) OR ((char_length(issuer) >= 1) AND (char_length(issuer) <= 2048)))),
    CONSTRAINT custom_oauth_providers_jwks_uri_https CHECK (((jwks_uri IS NULL) OR (jwks_uri ~~ 'https://%'::text))),
    CONSTRAINT custom_oauth_providers_jwks_uri_length CHECK (((jwks_uri IS NULL) OR (char_length(jwks_uri) <= 2048))),
    CONSTRAINT custom_oauth_providers_name_length CHECK (((char_length(name) >= 1) AND (char_length(name) <= 100))),
    CONSTRAINT custom_oauth_providers_oauth2_requires_endpoints CHECK (((provider_type <> 'oauth2'::text) OR ((authorization_url IS NOT NULL) AND (token_url IS NOT NULL) AND (userinfo_url IS NOT NULL)))),
    CONSTRAINT custom_oauth_providers_oidc_discovery_url_https CHECK (((provider_type <> 'oidc'::text) OR (discovery_url IS NULL) OR (discovery_url ~~ 'https://%'::text))),
    CONSTRAINT custom_oauth_providers_oidc_issuer_https CHECK (((provider_type <> 'oidc'::text) OR (issuer IS NULL) OR (issuer ~~ 'https://%'::text))),
    CONSTRAINT custom_oauth_providers_oidc_requires_issuer CHECK (((provider_type <> 'oidc'::text) OR (issuer IS NOT NULL))),
    CONSTRAINT custom_oauth_providers_provider_type_check CHECK ((provider_type = ANY (ARRAY['oauth2'::text, 'oidc'::text]))),
    CONSTRAINT custom_oauth_providers_token_url_https CHECK (((token_url IS NULL) OR (token_url ~~ 'https://%'::text))),
    CONSTRAINT custom_oauth_providers_token_url_length CHECK (((token_url IS NULL) OR (char_length(token_url) <= 2048))),
    CONSTRAINT custom_oauth_providers_userinfo_url_https CHECK (((userinfo_url IS NULL) OR (userinfo_url ~~ 'https://%'::text))),
    CONSTRAINT custom_oauth_providers_userinfo_url_length CHECK (((userinfo_url IS NULL) OR (char_length(userinfo_url) <= 2048)))
);


ALTER TABLE auth.custom_oauth_providers OWNER TO supabase_auth_admin;

--
-- Name: flow_state; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.flow_state (
    id uuid NOT NULL,
    user_id uuid,
    auth_code text,
    code_challenge_method auth.code_challenge_method,
    code_challenge text,
    provider_type text NOT NULL,
    provider_access_token text,
    provider_refresh_token text,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    authentication_method text NOT NULL,
    auth_code_issued_at timestamp with time zone,
    invite_token text,
    referrer text,
    oauth_client_state_id uuid,
    linking_target_id uuid,
    email_optional boolean DEFAULT false NOT NULL
);


ALTER TABLE auth.flow_state OWNER TO supabase_auth_admin;

--
-- Name: TABLE flow_state; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.flow_state IS 'Stores metadata for all OAuth/SSO login flows';


--
-- Name: identities; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.identities (
    provider_id text NOT NULL,
    user_id uuid NOT NULL,
    identity_data jsonb NOT NULL,
    provider text NOT NULL,
    last_sign_in_at timestamp with time zone,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    email text GENERATED ALWAYS AS (lower((identity_data ->> 'email'::text))) STORED,
    id uuid DEFAULT gen_random_uuid() NOT NULL
);


ALTER TABLE auth.identities OWNER TO supabase_auth_admin;

--
-- Name: TABLE identities; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.identities IS 'Auth: Stores identities associated to a user.';


--
-- Name: COLUMN identities.email; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON COLUMN auth.identities.email IS 'Auth: Email is a generated column that references the optional email property in the identity_data';


--
-- Name: instances; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.instances (
    id uuid NOT NULL,
    uuid uuid,
    raw_base_config text,
    created_at timestamp with time zone,
    updated_at timestamp with time zone
);


ALTER TABLE auth.instances OWNER TO supabase_auth_admin;

--
-- Name: TABLE instances; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.instances IS 'Auth: Manages users across multiple sites.';


--
-- Name: mfa_amr_claims; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.mfa_amr_claims (
    session_id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    authentication_method text NOT NULL,
    id uuid NOT NULL
);


ALTER TABLE auth.mfa_amr_claims OWNER TO supabase_auth_admin;

--
-- Name: TABLE mfa_amr_claims; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.mfa_amr_claims IS 'auth: stores authenticator method reference claims for multi factor authentication';


--
-- Name: mfa_challenges; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.mfa_challenges (
    id uuid NOT NULL,
    factor_id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    verified_at timestamp with time zone,
    ip_address inet NOT NULL,
    otp_code text,
    web_authn_session_data jsonb
);


ALTER TABLE auth.mfa_challenges OWNER TO supabase_auth_admin;

--
-- Name: TABLE mfa_challenges; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.mfa_challenges IS 'auth: stores metadata about challenge requests made';


--
-- Name: mfa_factors; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.mfa_factors (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    friendly_name text,
    factor_type auth.factor_type NOT NULL,
    status auth.factor_status NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    secret text,
    phone text,
    last_challenged_at timestamp with time zone,
    web_authn_credential jsonb,
    web_authn_aaguid uuid,
    last_webauthn_challenge_data jsonb
);


ALTER TABLE auth.mfa_factors OWNER TO supabase_auth_admin;

--
-- Name: TABLE mfa_factors; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.mfa_factors IS 'auth: stores metadata about factors';


--
-- Name: COLUMN mfa_factors.last_webauthn_challenge_data; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON COLUMN auth.mfa_factors.last_webauthn_challenge_data IS 'Stores the latest WebAuthn challenge data including attestation/assertion for customer verification';


--
-- Name: oauth_authorizations; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.oauth_authorizations (
    id uuid NOT NULL,
    authorization_id text NOT NULL,
    client_id uuid NOT NULL,
    user_id uuid,
    redirect_uri text NOT NULL,
    scope text NOT NULL,
    state text,
    resource text,
    code_challenge text,
    code_challenge_method auth.code_challenge_method,
    response_type auth.oauth_response_type DEFAULT 'code'::auth.oauth_response_type NOT NULL,
    status auth.oauth_authorization_status DEFAULT 'pending'::auth.oauth_authorization_status NOT NULL,
    authorization_code text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone DEFAULT (now() + '00:03:00'::interval) NOT NULL,
    approved_at timestamp with time zone,
    nonce text,
    CONSTRAINT oauth_authorizations_authorization_code_length CHECK ((char_length(authorization_code) <= 255)),
    CONSTRAINT oauth_authorizations_code_challenge_length CHECK ((char_length(code_challenge) <= 128)),
    CONSTRAINT oauth_authorizations_expires_at_future CHECK ((expires_at > created_at)),
    CONSTRAINT oauth_authorizations_nonce_length CHECK ((char_length(nonce) <= 255)),
    CONSTRAINT oauth_authorizations_redirect_uri_length CHECK ((char_length(redirect_uri) <= 2048)),
    CONSTRAINT oauth_authorizations_resource_length CHECK ((char_length(resource) <= 2048)),
    CONSTRAINT oauth_authorizations_scope_length CHECK ((char_length(scope) <= 4096)),
    CONSTRAINT oauth_authorizations_state_length CHECK ((char_length(state) <= 4096))
);


ALTER TABLE auth.oauth_authorizations OWNER TO supabase_auth_admin;

--
-- Name: oauth_client_states; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.oauth_client_states (
    id uuid NOT NULL,
    provider_type text NOT NULL,
    code_verifier text,
    created_at timestamp with time zone NOT NULL
);


ALTER TABLE auth.oauth_client_states OWNER TO supabase_auth_admin;

--
-- Name: TABLE oauth_client_states; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.oauth_client_states IS 'Stores OAuth states for third-party provider authentication flows where Supabase acts as the OAuth client.';


--
-- Name: oauth_clients; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.oauth_clients (
    id uuid NOT NULL,
    client_secret_hash text,
    registration_type auth.oauth_registration_type NOT NULL,
    redirect_uris text NOT NULL,
    grant_types text NOT NULL,
    client_name text,
    client_uri text,
    logo_uri text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    deleted_at timestamp with time zone,
    client_type auth.oauth_client_type DEFAULT 'confidential'::auth.oauth_client_type NOT NULL,
    token_endpoint_auth_method text NOT NULL,
    CONSTRAINT oauth_clients_client_name_length CHECK ((char_length(client_name) <= 1024)),
    CONSTRAINT oauth_clients_client_uri_length CHECK ((char_length(client_uri) <= 2048)),
    CONSTRAINT oauth_clients_logo_uri_length CHECK ((char_length(logo_uri) <= 2048)),
    CONSTRAINT oauth_clients_token_endpoint_auth_method_check CHECK ((token_endpoint_auth_method = ANY (ARRAY['client_secret_basic'::text, 'client_secret_post'::text, 'none'::text])))
);


ALTER TABLE auth.oauth_clients OWNER TO supabase_auth_admin;

--
-- Name: oauth_consents; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.oauth_consents (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    client_id uuid NOT NULL,
    scopes text NOT NULL,
    granted_at timestamp with time zone DEFAULT now() NOT NULL,
    revoked_at timestamp with time zone,
    CONSTRAINT oauth_consents_revoked_after_granted CHECK (((revoked_at IS NULL) OR (revoked_at >= granted_at))),
    CONSTRAINT oauth_consents_scopes_length CHECK ((char_length(scopes) <= 2048)),
    CONSTRAINT oauth_consents_scopes_not_empty CHECK ((char_length(TRIM(BOTH FROM scopes)) > 0))
);


ALTER TABLE auth.oauth_consents OWNER TO supabase_auth_admin;

--
-- Name: one_time_tokens; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.one_time_tokens (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    token_type auth.one_time_token_type NOT NULL,
    token_hash text NOT NULL,
    relates_to text NOT NULL,
    created_at timestamp without time zone DEFAULT now() NOT NULL,
    updated_at timestamp without time zone DEFAULT now() NOT NULL,
    CONSTRAINT one_time_tokens_token_hash_check CHECK ((char_length(token_hash) > 0))
);


ALTER TABLE auth.one_time_tokens OWNER TO supabase_auth_admin;

--
-- Name: refresh_tokens; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.refresh_tokens (
    instance_id uuid,
    id bigint NOT NULL,
    token character varying(255),
    user_id character varying(255),
    revoked boolean,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    parent character varying(255),
    session_id uuid
);


ALTER TABLE auth.refresh_tokens OWNER TO supabase_auth_admin;

--
-- Name: TABLE refresh_tokens; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.refresh_tokens IS 'Auth: Store of tokens used to refresh JWT tokens once they expire.';


--
-- Name: refresh_tokens_id_seq; Type: SEQUENCE; Schema: auth; Owner: supabase_auth_admin
--

CREATE SEQUENCE auth.refresh_tokens_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1;


ALTER SEQUENCE auth.refresh_tokens_id_seq OWNER TO supabase_auth_admin;

--
-- Name: refresh_tokens_id_seq; Type: SEQUENCE OWNED BY; Schema: auth; Owner: supabase_auth_admin
--

ALTER SEQUENCE auth.refresh_tokens_id_seq OWNED BY auth.refresh_tokens.id;


--
-- Name: saml_providers; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.saml_providers (
    id uuid NOT NULL,
    sso_provider_id uuid NOT NULL,
    entity_id text NOT NULL,
    metadata_xml text NOT NULL,
    metadata_url text,
    attribute_mapping jsonb,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    name_id_format text,
    CONSTRAINT "entity_id not empty" CHECK ((char_length(entity_id) > 0)),
    CONSTRAINT "metadata_url not empty" CHECK (((metadata_url = NULL::text) OR (char_length(metadata_url) > 0))),
    CONSTRAINT "metadata_xml not empty" CHECK ((char_length(metadata_xml) > 0))
);


ALTER TABLE auth.saml_providers OWNER TO supabase_auth_admin;

--
-- Name: TABLE saml_providers; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.saml_providers IS 'Auth: Manages SAML Identity Provider connections.';


--
-- Name: saml_relay_states; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.saml_relay_states (
    id uuid NOT NULL,
    sso_provider_id uuid NOT NULL,
    request_id text NOT NULL,
    for_email text,
    redirect_to text,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    flow_state_id uuid,
    CONSTRAINT "request_id not empty" CHECK ((char_length(request_id) > 0))
);


ALTER TABLE auth.saml_relay_states OWNER TO supabase_auth_admin;

--
-- Name: TABLE saml_relay_states; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.saml_relay_states IS 'Auth: Contains SAML Relay State information for each Service Provider initiated login.';


--
-- Name: schema_migrations; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.schema_migrations (
    version character varying(255) NOT NULL
);


ALTER TABLE auth.schema_migrations OWNER TO supabase_auth_admin;

--
-- Name: TABLE schema_migrations; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.schema_migrations IS 'Auth: Manages updates to the auth system.';


--
-- Name: sessions; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.sessions (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    factor_id uuid,
    aal auth.aal_level,
    not_after timestamp with time zone,
    refreshed_at timestamp without time zone,
    user_agent text,
    ip inet,
    tag text,
    oauth_client_id uuid,
    refresh_token_hmac_key text,
    refresh_token_counter bigint,
    scopes text,
    CONSTRAINT sessions_scopes_length CHECK ((char_length(scopes) <= 4096))
);


ALTER TABLE auth.sessions OWNER TO supabase_auth_admin;

--
-- Name: TABLE sessions; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.sessions IS 'Auth: Stores session data associated to a user.';


--
-- Name: COLUMN sessions.not_after; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON COLUMN auth.sessions.not_after IS 'Auth: Not after is a nullable column that contains a timestamp after which the session should be regarded as expired.';


--
-- Name: COLUMN sessions.refresh_token_hmac_key; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON COLUMN auth.sessions.refresh_token_hmac_key IS 'Holds a HMAC-SHA256 key used to sign refresh tokens for this session.';


--
-- Name: COLUMN sessions.refresh_token_counter; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON COLUMN auth.sessions.refresh_token_counter IS 'Holds the ID (counter) of the last issued refresh token.';


--
-- Name: sso_domains; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.sso_domains (
    id uuid NOT NULL,
    sso_provider_id uuid NOT NULL,
    domain text NOT NULL,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    CONSTRAINT "domain not empty" CHECK ((char_length(domain) > 0))
);


ALTER TABLE auth.sso_domains OWNER TO supabase_auth_admin;

--
-- Name: TABLE sso_domains; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.sso_domains IS 'Auth: Manages SSO email address domain mapping to an SSO Identity Provider.';


--
-- Name: sso_providers; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.sso_providers (
    id uuid NOT NULL,
    resource_id text,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    disabled boolean,
    CONSTRAINT "resource_id not empty" CHECK (((resource_id = NULL::text) OR (char_length(resource_id) > 0)))
);


ALTER TABLE auth.sso_providers OWNER TO supabase_auth_admin;

--
-- Name: TABLE sso_providers; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.sso_providers IS 'Auth: Manages SSO identity provider information; see saml_providers for SAML.';


--
-- Name: COLUMN sso_providers.resource_id; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON COLUMN auth.sso_providers.resource_id IS 'Auth: Uniquely identifies a SSO provider according to a user-chosen resource ID (case insensitive), useful in infrastructure as code.';


--
-- Name: users; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.users (
    instance_id uuid,
    id uuid NOT NULL,
    aud character varying(255),
    role character varying(255),
    email character varying(255),
    encrypted_password character varying(255),
    email_confirmed_at timestamp with time zone,
    invited_at timestamp with time zone,
    confirmation_token character varying(255),
    confirmation_sent_at timestamp with time zone,
    recovery_token character varying(255),
    recovery_sent_at timestamp with time zone,
    email_change_token_new character varying(255),
    email_change character varying(255),
    email_change_sent_at timestamp with time zone,
    last_sign_in_at timestamp with time zone,
    raw_app_meta_data jsonb,
    raw_user_meta_data jsonb,
    is_super_admin boolean,
    created_at timestamp with time zone,
    updated_at timestamp with time zone,
    phone text DEFAULT NULL::character varying,
    phone_confirmed_at timestamp with time zone,
    phone_change text DEFAULT ''::character varying,
    phone_change_token character varying(255) DEFAULT ''::character varying,
    phone_change_sent_at timestamp with time zone,
    confirmed_at timestamp with time zone GENERATED ALWAYS AS (LEAST(email_confirmed_at, phone_confirmed_at)) STORED,
    email_change_token_current character varying(255) DEFAULT ''::character varying,
    email_change_confirm_status smallint DEFAULT 0,
    banned_until timestamp with time zone,
    reauthentication_token character varying(255) DEFAULT ''::character varying,
    reauthentication_sent_at timestamp with time zone,
    is_sso_user boolean DEFAULT false NOT NULL,
    deleted_at timestamp with time zone,
    is_anonymous boolean DEFAULT false NOT NULL,
    CONSTRAINT users_email_change_confirm_status_check CHECK (((email_change_confirm_status >= 0) AND (email_change_confirm_status <= 2)))
);


ALTER TABLE auth.users OWNER TO supabase_auth_admin;

--
-- Name: TABLE users; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON TABLE auth.users IS 'Auth: Stores user login data within a secure schema.';


--
-- Name: COLUMN users.is_sso_user; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON COLUMN auth.users.is_sso_user IS 'Auth: Set this column to true when the account comes from SSO. These accounts can have duplicate emails.';


--
-- Name: webauthn_challenges; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.webauthn_challenges (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid,
    challenge_type text NOT NULL,
    session_data jsonb NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    CONSTRAINT webauthn_challenges_challenge_type_check CHECK ((challenge_type = ANY (ARRAY['signup'::text, 'registration'::text, 'authentication'::text])))
);


ALTER TABLE auth.webauthn_challenges OWNER TO supabase_auth_admin;

--
-- Name: webauthn_credentials; Type: TABLE; Schema: auth; Owner: supabase_auth_admin
--

CREATE TABLE auth.webauthn_credentials (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    user_id uuid NOT NULL,
    credential_id bytea NOT NULL,
    public_key bytea NOT NULL,
    attestation_type text DEFAULT ''::text NOT NULL,
    aaguid uuid,
    sign_count bigint DEFAULT 0 NOT NULL,
    transports jsonb DEFAULT '[]'::jsonb NOT NULL,
    backup_eligible boolean DEFAULT false NOT NULL,
    backed_up boolean DEFAULT false NOT NULL,
    friendly_name text DEFAULT ''::text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    last_used_at timestamp with time zone
);


ALTER TABLE auth.webauthn_credentials OWNER TO supabase_auth_admin;

--
-- Name: audit_logs; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.audit_logs (
    id uuid NOT NULL,
    action_type character varying(10) NOT NULL,
    entity_table character varying(100) NOT NULL,
    entity_id uuid NOT NULL,
    before_value jsonb,
    after_value jsonb NOT NULL,
    reason text NOT NULL,
    ip_address inet,
    created_at timestamp with time zone NOT NULL,
    actor_id uuid NOT NULL,
    organization_id uuid NOT NULL
);


ALTER TABLE public.audit_logs OWNER TO postgres;

--
-- Name: auth_group; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.auth_group (
    id integer NOT NULL,
    name character varying(150) NOT NULL
);


ALTER TABLE public.auth_group OWNER TO postgres;

--
-- Name: auth_group_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.auth_group ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.auth_group_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: auth_group_permissions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.auth_group_permissions (
    id bigint NOT NULL,
    group_id integer NOT NULL,
    permission_id integer NOT NULL
);


ALTER TABLE public.auth_group_permissions OWNER TO postgres;

--
-- Name: auth_group_permissions_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.auth_group_permissions ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.auth_group_permissions_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: auth_permission; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.auth_permission (
    id integer NOT NULL,
    name character varying(255) NOT NULL,
    content_type_id integer NOT NULL,
    codename character varying(100) NOT NULL
);


ALTER TABLE public.auth_permission OWNER TO postgres;

--
-- Name: auth_permission_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.auth_permission ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.auth_permission_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: customers; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.customers (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    is_deleted boolean NOT NULL,
    deleted_at timestamp with time zone,
    name character varying(255) NOT NULL,
    customer_type character varying(20) NOT NULL,
    phone character varying(20) NOT NULL,
    alternate_phone character varying(20) NOT NULL,
    email character varying(254),
    address text NOT NULL,
    city character varying(100) NOT NULL,
    credit_limit numeric(12,2) NOT NULL,
    opening_balance numeric(12,2) NOT NULL,
    notes text NOT NULL,
    is_active boolean NOT NULL,
    created_by_id uuid,
    deleted_by_id uuid,
    organization_id uuid NOT NULL,
    customer_code character varying(20) NOT NULL,
    company_name character varying(255) NOT NULL,
    whatsapp character varying(20) NOT NULL,
    cnic character varying(20) NOT NULL,
    ntn character varying(20) NOT NULL,
    province character varying(100) NOT NULL,
    postal_code character varying(20) NOT NULL,
    category character varying(20) NOT NULL,
    payment_terms character varying(20) NOT NULL,
    opening_balance_type character varying(20) NOT NULL
);


ALTER TABLE public.customers OWNER TO postgres;

--
-- Name: django_admin_log; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.django_admin_log (
    id integer NOT NULL,
    action_time timestamp with time zone NOT NULL,
    object_id text,
    object_repr character varying(200) NOT NULL,
    action_flag smallint NOT NULL,
    change_message text NOT NULL,
    content_type_id integer,
    user_id uuid NOT NULL,
    CONSTRAINT django_admin_log_action_flag_check CHECK ((action_flag >= 0))
);


ALTER TABLE public.django_admin_log OWNER TO postgres;

--
-- Name: django_admin_log_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.django_admin_log ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.django_admin_log_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: django_content_type; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.django_content_type (
    id integer NOT NULL,
    app_label character varying(100) NOT NULL,
    model character varying(100) NOT NULL
);


ALTER TABLE public.django_content_type OWNER TO postgres;

--
-- Name: django_content_type_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.django_content_type ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.django_content_type_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: django_migrations; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.django_migrations (
    id bigint NOT NULL,
    app character varying(255) NOT NULL,
    name character varying(255) NOT NULL,
    applied timestamp with time zone NOT NULL
);


ALTER TABLE public.django_migrations OWNER TO postgres;

--
-- Name: django_migrations_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.django_migrations ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.django_migrations_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: django_session; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.django_session (
    session_key character varying(40) NOT NULL,
    session_data text NOT NULL,
    expire_date timestamp with time zone NOT NULL
);


ALTER TABLE public.django_session OWNER TO postgres;

--
-- Name: drafts; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.drafts (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    module character varying(20) NOT NULL,
    form_type character varying(50) NOT NULL,
    record_id character varying(64) NOT NULL,
    title character varying(255) NOT NULL,
    data jsonb NOT NULL,
    organization_id uuid NOT NULL,
    user_id uuid NOT NULL
);


ALTER TABLE public.drafts OWNER TO postgres;

--
-- Name: employee_advances; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.employee_advances (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    amount numeric(12,2) NOT NULL,
    remaining_amount numeric(12,2) NOT NULL,
    status character varying(20) NOT NULL,
    advance_date date NOT NULL,
    payment_method character varying(20) NOT NULL,
    reference character varying(100) NOT NULL,
    notes text NOT NULL,
    cancelled_at timestamp with time zone,
    cancel_reason text NOT NULL,
    cancelled_by_id uuid,
    employee_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    recorded_by_id uuid
);


ALTER TABLE public.employee_advances OWNER TO postgres;

--
-- Name: employee_attendance; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.employee_attendance (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    date date NOT NULL,
    check_in time without time zone,
    check_out time without time zone,
    status character varying(20) NOT NULL,
    notes text NOT NULL,
    created_by_id uuid,
    organization_id uuid NOT NULL,
    employee_id uuid NOT NULL
);


ALTER TABLE public.employee_attendance OWNER TO postgres;

--
-- Name: employee_departments; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.employee_departments (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    name character varying(100) NOT NULL,
    description text NOT NULL,
    is_active boolean NOT NULL,
    organization_id uuid NOT NULL
);


ALTER TABLE public.employee_departments OWNER TO postgres;

--
-- Name: employee_designations; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.employee_designations (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    name character varying(100) NOT NULL,
    description text NOT NULL,
    is_active boolean NOT NULL,
    organization_id uuid NOT NULL
);


ALTER TABLE public.employee_designations OWNER TO postgres;

--
-- Name: employee_documents; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.employee_documents (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    document_type character varying(30) NOT NULL,
    file character varying(100) NOT NULL,
    notes text NOT NULL,
    employee_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    uploaded_by_id uuid
);


ALTER TABLE public.employee_documents OWNER TO postgres;

--
-- Name: employee_ledger_entries; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.employee_ledger_entries (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    entry_type character varying(20) NOT NULL,
    direction character varying(10) NOT NULL,
    amount numeric(12,2) NOT NULL,
    gross_amount numeric(12,2) NOT NULL,
    balance_after numeric(14,2) NOT NULL,
    payment_method character varying(20) NOT NULL,
    reference character varying(100) NOT NULL,
    notes text NOT NULL,
    transaction_date date NOT NULL,
    period_label character varying(100) NOT NULL,
    advance_settlement_amount numeric(12,2) NOT NULL,
    is_cancelled boolean NOT NULL,
    cancelled_at timestamp with time zone,
    cancel_reason text NOT NULL,
    advance_id uuid,
    cancelled_by_id uuid,
    employee_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    recorded_by_id uuid
);


ALTER TABLE public.employee_ledger_entries OWNER TO postgres;

--
-- Name: employees; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.employees (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    is_deleted boolean NOT NULL,
    deleted_at timestamp with time zone,
    employee_code character varying(20) NOT NULL,
    full_name character varying(255) NOT NULL,
    photo character varying(100),
    cnic character varying(20) NOT NULL,
    mobile character varying(20) NOT NULL,
    whatsapp character varying(20) NOT NULL,
    email character varying(254),
    address text NOT NULL,
    city character varying(100) NOT NULL,
    joining_date date,
    employment_type character varying(20) NOT NULL,
    status character varying(20) NOT NULL,
    notes text NOT NULL,
    created_by_id uuid,
    deleted_by_id uuid,
    department_id uuid,
    designation_id uuid,
    organization_id uuid NOT NULL,
    supervisor_id uuid,
    current_balance numeric(14,2) NOT NULL,
    custom_payment_amount numeric(12,2),
    custom_payment_notes text NOT NULL,
    daily_rate numeric(12,2),
    last_payment_date date,
    monthly_salary numeric(12,2),
    outstanding_advance_total numeric(14,2) NOT NULL,
    payment_frequency character varying(10) NOT NULL,
    weekly_rate numeric(12,2)
);


ALTER TABLE public.employees OWNER TO postgres;

--
-- Name: goods_receipt_items; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.goods_receipt_items (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    received_quantity numeric(14,2) NOT NULL,
    notes text NOT NULL,
    goods_receipt_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    purchase_item_id uuid NOT NULL,
    stock_movement_id uuid
);


ALTER TABLE public.goods_receipt_items OWNER TO postgres;

--
-- Name: goods_receipts; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.goods_receipts (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    receipt_number character varying(30) NOT NULL,
    receipt_date date NOT NULL,
    status character varying(20) NOT NULL,
    notes text NOT NULL,
    organization_id uuid NOT NULL,
    purchase_id uuid NOT NULL,
    received_by_id uuid,
    supplier_id uuid NOT NULL
);


ALTER TABLE public.goods_receipts OWNER TO postgres;

--
-- Name: inventory_items; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.inventory_items (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    is_deleted boolean NOT NULL,
    deleted_at timestamp with time zone,
    item_code character varying(20) NOT NULL,
    name character varying(255) NOT NULL,
    description text NOT NULL,
    unit character varying(20) NOT NULL,
    barcode character varying(64) NOT NULL,
    purchase_price numeric(16,6) NOT NULL,
    selling_price numeric(14,2) NOT NULL,
    minimum_stock_level numeric(14,2) NOT NULL,
    maximum_stock_level numeric(14,2),
    reorder_level numeric(14,2) NOT NULL,
    is_active boolean NOT NULL,
    category_id uuid,
    created_by_id uuid,
    deleted_by_id uuid,
    organization_id uuid NOT NULL,
    measurement_family character varying(20) NOT NULL
);


ALTER TABLE public.inventory_items OWNER TO postgres;

--
-- Name: inventory_stock; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.inventory_stock (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    quantity numeric(14,2) NOT NULL,
    reserved_quantity numeric(14,2) NOT NULL,
    average_cost numeric(16,6) NOT NULL,
    item_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    warehouse_id uuid NOT NULL
);


ALTER TABLE public.inventory_stock OWNER TO postgres;

--
-- Name: inventory_stock_movements; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.inventory_stock_movements (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    movement_type character varying(20) NOT NULL,
    quantity numeric(14,2) NOT NULL,
    before_quantity numeric(14,2) NOT NULL,
    after_quantity numeric(14,2) NOT NULL,
    unit_cost numeric(16,6),
    reference character varying(100) NOT NULL,
    reason character varying(255) NOT NULL,
    created_by_id uuid,
    item_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    related_movement_id uuid,
    warehouse_id uuid NOT NULL
);


ALTER TABLE public.inventory_stock_movements OWNER TO postgres;

--
-- Name: inventory_stock_transfers; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.inventory_stock_transfers (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    quantity numeric(14,2) NOT NULL,
    status character varying(20) NOT NULL,
    reference character varying(100) NOT NULL,
    reason character varying(255) NOT NULL,
    completed_at timestamp with time zone,
    cancelled_at timestamp with time zone,
    cancelled_by_id uuid,
    completed_by_id uuid,
    created_by_id uuid,
    destination_warehouse_id uuid NOT NULL,
    in_movement_id uuid,
    item_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    out_movement_id uuid,
    source_warehouse_id uuid NOT NULL,
    CONSTRAINT transfer_source_ne_destination CHECK ((NOT (source_warehouse_id = destination_warehouse_id)))
);


ALTER TABLE public.inventory_stock_transfers OWNER TO postgres;

--
-- Name: khata_adjustments; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.khata_adjustments (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    adjustment_number character varying(30) NOT NULL,
    party_type character varying(20) NOT NULL,
    party_id uuid NOT NULL,
    party_display_name character varying(255) NOT NULL,
    adjustment_type character varying(25) NOT NULL,
    amount numeric(15,2) NOT NULL,
    adjustment_date date NOT NULL,
    reason text NOT NULL,
    reference character varying(100) NOT NULL,
    notes text NOT NULL,
    is_reversed boolean NOT NULL,
    reversed_at timestamp with time zone,
    reversal_reason text NOT NULL,
    created_by_id uuid,
    organization_id uuid NOT NULL,
    reversed_by_id uuid,
    reverses_id uuid
);


ALTER TABLE public.khata_adjustments OWNER TO postgres;

--
-- Name: khata_loan_documents; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.khata_loan_documents (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    document_type character varying(20) NOT NULL,
    file character varying(100) NOT NULL,
    notes text NOT NULL,
    loan_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    uploaded_by_id uuid
);


ALTER TABLE public.khata_loan_documents OWNER TO postgres;

--
-- Name: khata_loan_repayments; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.khata_loan_repayments (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    amount numeric(15,2) NOT NULL,
    payment_method character varying(20) NOT NULL,
    payment_date date NOT NULL,
    reference character varying(100) NOT NULL,
    notes text NOT NULL,
    is_cancelled boolean NOT NULL,
    cancelled_at timestamp with time zone,
    cancel_reason text NOT NULL,
    cancelled_by_id uuid,
    loan_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    recorded_by_id uuid
);


ALTER TABLE public.khata_loan_repayments OWNER TO postgres;

--
-- Name: khata_loans; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.khata_loans (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    loan_number character varying(30) NOT NULL,
    direction character varying(10) NOT NULL,
    counterparty_name character varying(255) NOT NULL,
    counterparty_type character varying(20) NOT NULL,
    counterparty_phone character varying(20) NOT NULL,
    counterparty_address text NOT NULL,
    principal_amount numeric(15,2) NOT NULL,
    loan_date date NOT NULL,
    due_date date,
    interest_type character varying(20) NOT NULL,
    interest_value numeric(15,2) NOT NULL,
    purpose character varying(255) NOT NULL,
    reference character varying(100) NOT NULL,
    notes text NOT NULL,
    status character varying(20) NOT NULL,
    cancelled_at timestamp with time zone,
    cancel_reason text NOT NULL,
    cancelled_by_id uuid,
    created_by_id uuid,
    organization_id uuid NOT NULL
);


ALTER TABLE public.khata_loans OWNER TO postgres;

--
-- Name: khata_payments; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.khata_payments (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    payment_number character varying(30) NOT NULL,
    direction character varying(10) NOT NULL,
    payment_type character varying(20) NOT NULL,
    account_name character varying(255) NOT NULL,
    amount numeric(15,2) NOT NULL,
    payment_method character varying(20) NOT NULL,
    payment_date date NOT NULL,
    reference character varying(100) NOT NULL,
    notes text NOT NULL,
    is_cancelled boolean NOT NULL,
    cancelled_at timestamp with time zone,
    cancel_reason text NOT NULL,
    cancelled_by_id uuid,
    organization_id uuid NOT NULL,
    recorded_by_id uuid
);


ALTER TABLE public.khata_payments OWNER TO postgres;

--
-- Name: login_history; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.login_history (
    id uuid NOT NULL,
    phone_attempted character varying(32) NOT NULL,
    was_successful boolean NOT NULL,
    failure_reason character varying(32) NOT NULL,
    used_two_factor boolean NOT NULL,
    browser character varying(64) NOT NULL,
    device character varying(64) NOT NULL,
    user_agent text NOT NULL,
    ip_address inet,
    login_at timestamp with time zone NOT NULL,
    logout_at timestamp with time zone,
    session_id uuid,
    user_id uuid
);


ALTER TABLE public.login_history OWNER TO postgres;

--
-- Name: organizations; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.organizations (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    name character varying(255) NOT NULL,
    business_type character varying(100) NOT NULL,
    default_currency character varying(3) NOT NULL,
    timezone character varying(50) NOT NULL,
    is_active boolean NOT NULL,
    address text NOT NULL,
    phone character varying(30) NOT NULL,
    email character varying(254) NOT NULL,
    logo character varying(100)
);


ALTER TABLE public.organizations OWNER TO postgres;

--
-- Name: owner_action_otps; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.owner_action_otps (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    action_code character varying(100) NOT NULL,
    target_id character varying(500) NOT NULL,
    code_hash character varying(64) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone,
    attempts smallint NOT NULL,
    requested_by_id uuid NOT NULL,
    security_owner_id uuid NOT NULL,
    CONSTRAINT owner_action_otps_attempts_check CHECK ((attempts >= 0))
);


ALTER TABLE public.owner_action_otps OWNER TO postgres;

--
-- Name: owner_verification_log; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.owner_verification_log (
    id uuid NOT NULL,
    action_code character varying(100) NOT NULL,
    target_id character varying(500) NOT NULL,
    result character varying(10) NOT NULL,
    created_at timestamp with time zone NOT NULL,
    requested_by_id uuid,
    security_owner_id uuid
);


ALTER TABLE public.owner_verification_log OWNER TO postgres;

--
-- Name: password_reset_tokens; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.password_reset_tokens (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    token_hash character varying(64) NOT NULL,
    channel character varying(10) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone,
    requested_ip inet,
    user_id uuid NOT NULL
);


ALTER TABLE public.password_reset_tokens OWNER TO postgres;

--
-- Name: permissions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.permissions (
    id uuid NOT NULL,
    code character varying(100) NOT NULL,
    description character varying(255) NOT NULL
);


ALTER TABLE public.permissions OWNER TO postgres;

--
-- Name: purchase_items; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.purchase_items (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    quantity numeric(14,2) NOT NULL,
    unit character varying(20) NOT NULL,
    rate numeric(14,2) NOT NULL,
    discount_amount numeric(14,2) NOT NULL,
    tax_amount numeric(14,2) NOT NULL,
    line_total numeric(15,2) NOT NULL,
    received_quantity numeric(14,2) NOT NULL,
    returned_quantity numeric(14,2) NOT NULL,
    notes text NOT NULL,
    item_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    purchase_id uuid NOT NULL,
    allocated_charges numeric(15,2) NOT NULL,
    landed_unit_cost numeric(16,6) NOT NULL
);


ALTER TABLE public.purchase_items OWNER TO postgres;

--
-- Name: purchase_orders; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.purchase_orders (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    purchase_number character varying(30) NOT NULL,
    order_date date NOT NULL,
    expected_delivery_date date,
    status character varying(20) NOT NULL,
    payment_status character varying(20) NOT NULL,
    payment_method character varying(20) NOT NULL,
    payment_terms_days integer NOT NULL,
    due_date date,
    subtotal numeric(15,2) NOT NULL,
    discount_amount numeric(15,2) NOT NULL,
    tax_amount numeric(15,2) NOT NULL,
    transport_charges numeric(15,2) NOT NULL,
    other_charges numeric(15,2) NOT NULL,
    grand_total numeric(15,2) NOT NULL,
    amount_paid numeric(15,2) NOT NULL,
    notes text NOT NULL,
    internal_remarks text NOT NULL,
    cancelled_at timestamp with time zone,
    cancel_reason text NOT NULL,
    cancelled_by_id uuid,
    created_by_id uuid,
    organization_id uuid NOT NULL,
    supplier_id uuid NOT NULL,
    warehouse_id uuid NOT NULL,
    CONSTRAINT purchase_orders_payment_terms_days_check CHECK ((payment_terms_days >= 0))
);


ALTER TABLE public.purchase_orders OWNER TO postgres;

--
-- Name: purchase_payments; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.purchase_payments (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    amount numeric(15,2) NOT NULL,
    method character varying(20) NOT NULL,
    payment_date date NOT NULL,
    reference character varying(100) NOT NULL,
    notes text NOT NULL,
    organization_id uuid NOT NULL,
    purchase_id uuid NOT NULL,
    recorded_by_id uuid
);


ALTER TABLE public.purchase_payments OWNER TO postgres;

--
-- Name: purchase_return_items; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.purchase_return_items (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    returned_quantity numeric(14,2) NOT NULL,
    rate numeric(14,2) NOT NULL,
    return_amount numeric(15,2) NOT NULL,
    condition character varying(20) NOT NULL,
    notes text NOT NULL,
    organization_id uuid NOT NULL,
    purchase_item_id uuid NOT NULL,
    purchase_return_id uuid NOT NULL,
    stock_movement_id uuid
);


ALTER TABLE public.purchase_return_items OWNER TO postgres;

--
-- Name: purchase_returns; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.purchase_returns (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    return_number character varying(30) NOT NULL,
    return_date date NOT NULL,
    reason text NOT NULL,
    status character varying(20) NOT NULL,
    total_return_amount numeric(15,2) NOT NULL,
    notes text NOT NULL,
    approved_at timestamp with time zone,
    processed_at timestamp with time zone,
    cancelled_at timestamp with time zone,
    approved_by_id uuid,
    cancelled_by_id uuid,
    created_by_id uuid,
    organization_id uuid NOT NULL,
    processed_by_id uuid,
    purchase_id uuid NOT NULL,
    supplier_id uuid NOT NULL,
    deduction_amount numeric(15,2) NOT NULL,
    transport_charges numeric(15,2) NOT NULL
);


ALTER TABLE public.purchase_returns OWNER TO postgres;

--
-- Name: purchase_supplier_bills; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.purchase_supplier_bills (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    file character varying(100) NOT NULL,
    original_filename character varying(255) NOT NULL,
    is_active boolean NOT NULL,
    deleted_at timestamp with time zone,
    deleted_by_id uuid,
    organization_id uuid NOT NULL,
    purchase_id uuid NOT NULL,
    replaced_by_id uuid,
    uploaded_by_id uuid
);


ALTER TABLE public.purchase_supplier_bills OWNER TO postgres;

--
-- Name: role_permissions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.role_permissions (
    id uuid NOT NULL,
    permission_id uuid NOT NULL,
    role_id uuid NOT NULL
);


ALTER TABLE public.role_permissions OWNER TO postgres;

--
-- Name: roles; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.roles (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    name character varying(100) NOT NULL,
    is_system_default boolean NOT NULL,
    organization_id uuid NOT NULL
);


ALTER TABLE public.roles OWNER TO postgres;

--
-- Name: sales_deliveries; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.sales_deliveries (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    delivery_number character varying(20) NOT NULL,
    delivery_date date NOT NULL,
    delivery_notes text NOT NULL,
    delivered_by_id uuid,
    organization_id uuid NOT NULL,
    sale_id uuid NOT NULL,
    warehouse_id uuid NOT NULL
);


ALTER TABLE public.sales_deliveries OWNER TO postgres;

--
-- Name: sales_delivery_items; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.sales_delivery_items (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    quantity_delivered numeric(14,3) NOT NULL,
    delivery_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    sales_item_id uuid NOT NULL
);


ALTER TABLE public.sales_delivery_items OWNER TO postgres;

--
-- Name: sales_documents; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.sales_documents (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    document_type character varying(20) NOT NULL,
    file character varying(100) NOT NULL,
    notes text NOT NULL,
    organization_id uuid NOT NULL,
    sale_id uuid NOT NULL,
    uploaded_by_id uuid,
    sales_return_id uuid
);


ALTER TABLE public.sales_documents OWNER TO postgres;

--
-- Name: sales_items; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.sales_items (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    unit character varying(20) NOT NULL,
    quantity_ordered numeric(14,3) NOT NULL,
    rate numeric(14,2) NOT NULL,
    discount numeric(14,2) NOT NULL,
    tax numeric(14,2) NOT NULL,
    line_total numeric(14,2) NOT NULL,
    delivered_quantity numeric(14,3) NOT NULL,
    returned_quantity numeric(14,3) NOT NULL,
    item_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    sale_id uuid NOT NULL
);


ALTER TABLE public.sales_items OWNER TO postgres;

--
-- Name: sales_orders; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.sales_orders (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    sale_number character varying(20) NOT NULL,
    sale_date date NOT NULL,
    status character varying(20) NOT NULL,
    payment_status character varying(20) NOT NULL,
    payment_terms character varying(20) NOT NULL,
    due_date date,
    subtotal numeric(14,2) NOT NULL,
    discount numeric(14,2) NOT NULL,
    tax numeric(14,2) NOT NULL,
    transport_charges numeric(14,2) NOT NULL,
    other_charges numeric(14,2) NOT NULL,
    grand_total numeric(14,2) NOT NULL,
    amount_paid numeric(14,2) NOT NULL,
    amount_due numeric(14,2) NOT NULL,
    notes text NOT NULL,
    internal_remarks text NOT NULL,
    confirmed_at timestamp with time zone,
    cancelled_at timestamp with time zone,
    cancel_reason text NOT NULL,
    cancelled_by_id uuid,
    confirmed_by_id uuid,
    created_by_id uuid,
    customer_id uuid,
    organization_id uuid NOT NULL,
    warehouse_id uuid NOT NULL,
    walk_in_customer_name character varying(150) NOT NULL,
    walk_in_customer_phone character varying(30) NOT NULL
);


ALTER TABLE public.sales_orders OWNER TO postgres;

--
-- Name: sales_payments; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.sales_payments (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    amount numeric(14,2) NOT NULL,
    payment_method character varying(20) NOT NULL,
    payment_date date NOT NULL,
    reference_number character varying(100) NOT NULL,
    notes text NOT NULL,
    is_cancelled boolean NOT NULL,
    cancelled_at timestamp with time zone,
    cancel_reason text NOT NULL,
    cancelled_by_id uuid,
    organization_id uuid NOT NULL,
    recorded_by_id uuid,
    sale_id uuid NOT NULL,
    is_refund boolean NOT NULL,
    related_return_id uuid
);


ALTER TABLE public.sales_payments OWNER TO postgres;

--
-- Name: sales_return_items; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.sales_return_items (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    quantity_returned numeric(14,3) NOT NULL,
    condition character varying(20) NOT NULL,
    notes text NOT NULL,
    item_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    sales_item_id uuid NOT NULL,
    sales_return_id uuid NOT NULL
);


ALTER TABLE public.sales_return_items OWNER TO postgres;

--
-- Name: sales_returns; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.sales_returns (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    return_number character varying(20) NOT NULL,
    return_date date NOT NULL,
    reason text NOT NULL,
    condition character varying(20) NOT NULL,
    status character varying(20) NOT NULL,
    notes text NOT NULL,
    approved_at timestamp with time zone,
    processed_at timestamp with time zone,
    cancelled_at timestamp with time zone,
    cancel_reason text NOT NULL,
    approved_by_id uuid,
    cancelled_by_id uuid,
    created_by_id uuid,
    customer_id uuid,
    organization_id uuid NOT NULL,
    processed_by_id uuid,
    sale_id uuid NOT NULL,
    deduction_amount numeric(14,2) NOT NULL,
    deduction_notes text NOT NULL
);


ALTER TABLE public.sales_returns OWNER TO postgres;

--
-- Name: settings; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.settings (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    key character varying(100) NOT NULL,
    value jsonb NOT NULL,
    organization_id uuid NOT NULL
);


ALTER TABLE public.settings OWNER TO postgres;

--
-- Name: suppliers_materialcategory; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.suppliers_materialcategory (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    name character varying(100) NOT NULL,
    code character varying(20) NOT NULL,
    description text NOT NULL,
    is_active boolean NOT NULL,
    organization_id uuid NOT NULL,
    parent_id uuid
);


ALTER TABLE public.suppliers_materialcategory OWNER TO postgres;

--
-- Name: suppliers_supplier; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.suppliers_supplier (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    is_deleted boolean NOT NULL,
    deleted_at timestamp with time zone,
    supplier_code character varying(20) NOT NULL,
    company_name character varying(255) NOT NULL,
    contact_person character varying(100) NOT NULL,
    mobile_primary character varying(20) NOT NULL,
    mobile_whatsapp character varying(20) NOT NULL,
    email character varying(254) NOT NULL,
    ntn_number character varying(50) NOT NULL,
    cnic character varying(20) NOT NULL,
    business_type character varying(50) NOT NULL,
    status character varying(20) NOT NULL,
    blocked_reason text NOT NULL,
    blocked_at timestamp with time zone,
    rating numeric(3,1) NOT NULL,
    preferred_material_grade character varying(100) NOT NULL,
    credit_limit numeric(15,2) NOT NULL,
    opening_balance numeric(15,2) NOT NULL,
    current_balance numeric(15,2) NOT NULL,
    payment_terms_days integer NOT NULL,
    preferred_payment_method character varying(50) NOT NULL,
    bank_name character varying(100) NOT NULL,
    bank_account_no character varying(50) NOT NULL,
    iban character varying(50) NOT NULL,
    preferred_currency character varying(3) NOT NULL,
    is_tax_deductible boolean NOT NULL,
    tax_rate numeric(5,2) NOT NULL,
    transport_charge_policy character varying(20) NOT NULL,
    default_transporter character varying(255) NOT NULL,
    vehicle_number character varying(20) NOT NULL,
    weighbridge_preference character varying(30) NOT NULL,
    avg_moisture_deduction numeric(5,2) NOT NULL,
    quality_notes text NOT NULL,
    contract_type character varying(30) NOT NULL,
    license_number character varying(50) NOT NULL,
    country character varying(100) NOT NULL,
    province character varying(100) NOT NULL,
    city character varying(100) NOT NULL,
    postal_code character varying(20) NOT NULL,
    full_address text NOT NULL,
    pickup_location character varying(255) NOT NULL,
    internal_notes text NOT NULL,
    remarks text NOT NULL,
    blocked_by_id uuid,
    created_by_id uuid,
    deleted_by_id uuid,
    organization_id uuid NOT NULL,
    category_id uuid,
    is_walk_in boolean NOT NULL,
    CONSTRAINT suppliers_supplier_payment_terms_days_check CHECK ((payment_terms_days >= 0))
);


ALTER TABLE public.suppliers_supplier OWNER TO postgres;

--
-- Name: suppliers_suppliercategory; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.suppliers_suppliercategory (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    name character varying(100) NOT NULL,
    code character varying(20) NOT NULL,
    description text NOT NULL,
    is_active boolean NOT NULL,
    organization_id uuid NOT NULL
);


ALTER TABLE public.suppliers_suppliercategory OWNER TO postgres;

--
-- Name: suppliers_supplierdocument; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.suppliers_supplierdocument (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    document_type character varying(50) NOT NULL,
    file character varying(100) NOT NULL,
    expiry_date date,
    verified_at timestamp with time zone,
    notes text NOT NULL,
    organization_id uuid NOT NULL,
    supplier_id uuid NOT NULL,
    verified_by_id uuid
);


ALTER TABLE public.suppliers_supplierdocument OWNER TO postgres;

--
-- Name: suppliers_suppliermaterial; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.suppliers_suppliermaterial (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    is_primary boolean NOT NULL,
    estimated_monthly_volume numeric(10,2) NOT NULL,
    quality_grade character varying(20) NOT NULL,
    material_id uuid NOT NULL,
    organization_id uuid NOT NULL,
    supplier_id uuid NOT NULL
);


ALTER TABLE public.suppliers_suppliermaterial OWNER TO postgres;

--
-- Name: token_blacklist_blacklistedtoken; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.token_blacklist_blacklistedtoken (
    id bigint NOT NULL,
    blacklisted_at timestamp with time zone NOT NULL,
    token_id bigint NOT NULL
);


ALTER TABLE public.token_blacklist_blacklistedtoken OWNER TO postgres;

--
-- Name: token_blacklist_blacklistedtoken_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.token_blacklist_blacklistedtoken ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.token_blacklist_blacklistedtoken_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: token_blacklist_outstandingtoken; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.token_blacklist_outstandingtoken (
    id bigint NOT NULL,
    token text NOT NULL,
    created_at timestamp with time zone,
    expires_at timestamp with time zone NOT NULL,
    user_id uuid,
    jti character varying(255) NOT NULL
);


ALTER TABLE public.token_blacklist_outstandingtoken OWNER TO postgres;

--
-- Name: token_blacklist_outstandingtoken_id_seq; Type: SEQUENCE; Schema: public; Owner: postgres
--

ALTER TABLE public.token_blacklist_outstandingtoken ALTER COLUMN id ADD GENERATED BY DEFAULT AS IDENTITY (
    SEQUENCE NAME public.token_blacklist_outstandingtoken_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: two_factor_auth; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.two_factor_auth (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    is_enabled boolean NOT NULL,
    preferred_method character varying(10) NOT NULL,
    totp_secret character varying(32) NOT NULL,
    enabled_at timestamp with time zone,
    user_id uuid NOT NULL
);


ALTER TABLE public.two_factor_auth OWNER TO postgres;

--
-- Name: two_factor_backup_codes; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.two_factor_backup_codes (
    id uuid NOT NULL,
    code_hash character varying(64) NOT NULL,
    created_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone,
    user_id uuid NOT NULL
);


ALTER TABLE public.two_factor_backup_codes OWNER TO postgres;

--
-- Name: two_factor_otps; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.two_factor_otps (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    purpose character varying(15) NOT NULL,
    code_hash character varying(64) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    used_at timestamp with time zone,
    attempts smallint NOT NULL,
    user_id uuid NOT NULL,
    CONSTRAINT two_factor_otps_attempts_check CHECK ((attempts >= 0))
);


ALTER TABLE public.two_factor_otps OWNER TO postgres;

--
-- Name: two_factor_trusted_devices; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.two_factor_trusted_devices (
    id uuid NOT NULL,
    token_hash character varying(64) NOT NULL,
    label character varying(255) NOT NULL,
    created_at timestamp with time zone NOT NULL,
    last_used_at timestamp with time zone,
    expires_at timestamp with time zone NOT NULL,
    user_id uuid NOT NULL
);


ALTER TABLE public.two_factor_trusted_devices OWNER TO postgres;

--
-- Name: user_roles; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.user_roles (
    id uuid NOT NULL,
    assigned_at timestamp with time zone NOT NULL,
    role_id uuid NOT NULL,
    user_id uuid NOT NULL
);


ALTER TABLE public.user_roles OWNER TO postgres;

--
-- Name: user_sessions; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.user_sessions (
    id uuid NOT NULL,
    refresh_token_jti character varying(255) NOT NULL,
    user_agent text NOT NULL,
    device_label character varying(255) NOT NULL,
    ip_address inet,
    created_at timestamp with time zone NOT NULL,
    last_seen_at timestamp with time zone NOT NULL,
    revoked_at timestamp with time zone,
    user_id uuid NOT NULL
);


ALTER TABLE public.user_sessions OWNER TO postgres;

--
-- Name: users; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.users (
    password character varying(128) NOT NULL,
    last_login timestamp with time zone,
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    full_name character varying(255) NOT NULL,
    phone character varying(20) NOT NULL,
    email character varying(254),
    is_active boolean NOT NULL,
    is_staff boolean NOT NULL,
    is_superuser boolean NOT NULL,
    last_login_at timestamp with time zone,
    organization_id uuid NOT NULL,
    avatar character varying(100)
);


ALTER TABLE public.users OWNER TO postgres;

--
-- Name: warehouses; Type: TABLE; Schema: public; Owner: postgres
--

CREATE TABLE public.warehouses (
    id uuid NOT NULL,
    created_at timestamp with time zone NOT NULL,
    updated_at timestamp with time zone NOT NULL,
    name character varying(255) NOT NULL,
    address text NOT NULL,
    is_main boolean NOT NULL,
    is_active boolean NOT NULL,
    organization_id uuid NOT NULL
);


ALTER TABLE public.warehouses OWNER TO postgres;

--
-- Name: messages; Type: TABLE; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE TABLE realtime.messages (
    topic text NOT NULL,
    extension text NOT NULL,
    payload jsonb,
    event text,
    private boolean DEFAULT false,
    updated_at timestamp without time zone DEFAULT now() NOT NULL,
    inserted_at timestamp without time zone DEFAULT now() NOT NULL,
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    binary_payload bytea
)
PARTITION BY RANGE (inserted_at);


ALTER TABLE realtime.messages OWNER TO supabase_realtime_admin;

--
-- Name: schema_migrations; Type: TABLE; Schema: realtime; Owner: supabase_admin
--

CREATE TABLE realtime.schema_migrations (
    version bigint NOT NULL,
    inserted_at timestamp(0) without time zone DEFAULT now()
);


ALTER TABLE realtime.schema_migrations OWNER TO supabase_admin;

--
-- Name: subscription; Type: TABLE; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE TABLE realtime.subscription (
    id bigint NOT NULL,
    subscription_id uuid NOT NULL,
    entity regclass NOT NULL,
    filters realtime.user_defined_filter[] DEFAULT '{}'::realtime.user_defined_filter[] NOT NULL,
    claims jsonb NOT NULL,
    claims_role regrole GENERATED ALWAYS AS (realtime.to_regrole((claims ->> 'role'::text))) STORED NOT NULL,
    created_at timestamp without time zone DEFAULT timezone('utc'::text, now()) NOT NULL,
    action_filter text DEFAULT '*'::text,
    selected_columns text[],
    CONSTRAINT subscription_action_filter_check CHECK ((action_filter = ANY (ARRAY['*'::text, 'INSERT'::text, 'UPDATE'::text, 'DELETE'::text])))
);


ALTER TABLE realtime.subscription OWNER TO supabase_realtime_admin;

--
-- Name: subscription_id_seq; Type: SEQUENCE; Schema: realtime; Owner: supabase_realtime_admin
--

ALTER TABLE realtime.subscription ALTER COLUMN id ADD GENERATED ALWAYS AS IDENTITY (
    SEQUENCE NAME realtime.subscription_id_seq
    START WITH 1
    INCREMENT BY 1
    NO MINVALUE
    NO MAXVALUE
    CACHE 1
);


--
-- Name: buckets; Type: TABLE; Schema: storage; Owner: supabase_storage_admin
--

CREATE TABLE storage.buckets (
    id text NOT NULL,
    name text NOT NULL,
    owner uuid,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now(),
    public boolean DEFAULT false,
    avif_autodetection boolean DEFAULT false,
    file_size_limit bigint,
    allowed_mime_types text[],
    owner_id text,
    type storage.buckettype DEFAULT 'STANDARD'::storage.buckettype NOT NULL,
    versioning_status text DEFAULT 'DISABLED'::text NOT NULL,
    CONSTRAINT buckets_versioning_dark_check CHECK ((versioning_status = 'DISABLED'::text)),
    CONSTRAINT buckets_versioning_standard_only_check CHECK (((type = 'STANDARD'::storage.buckettype) OR (versioning_status = 'DISABLED'::text))),
    CONSTRAINT buckets_versioning_status_check CHECK ((versioning_status = ANY (ARRAY['DISABLED'::text, 'ENABLED'::text, 'SUSPENDED'::text])))
);


ALTER TABLE storage.buckets OWNER TO supabase_storage_admin;

--
-- Name: COLUMN buckets.owner; Type: COMMENT; Schema: storage; Owner: supabase_storage_admin
--

COMMENT ON COLUMN storage.buckets.owner IS 'Field is deprecated, use owner_id instead';


--
-- Name: buckets_analytics; Type: TABLE; Schema: storage; Owner: supabase_storage_admin
--

CREATE TABLE storage.buckets_analytics (
    name text NOT NULL,
    type storage.buckettype DEFAULT 'ANALYTICS'::storage.buckettype NOT NULL,
    format text DEFAULT 'ICEBERG'::text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    deleted_at timestamp with time zone
);


ALTER TABLE storage.buckets_analytics OWNER TO supabase_storage_admin;

--
-- Name: buckets_vectors; Type: TABLE; Schema: storage; Owner: supabase_storage_admin
--

CREATE TABLE storage.buckets_vectors (
    id text NOT NULL,
    type storage.buckettype DEFAULT 'VECTOR'::storage.buckettype NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE storage.buckets_vectors OWNER TO supabase_storage_admin;

--
-- Name: migrations; Type: TABLE; Schema: storage; Owner: supabase_storage_admin
--

CREATE TABLE storage.migrations (
    id integer NOT NULL,
    name character varying(100) NOT NULL,
    hash character varying(40) NOT NULL,
    executed_at timestamp without time zone DEFAULT CURRENT_TIMESTAMP
);


ALTER TABLE storage.migrations OWNER TO supabase_storage_admin;

--
-- Name: objects; Type: TABLE; Schema: storage; Owner: supabase_storage_admin
--

CREATE TABLE storage.objects (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    bucket_id text,
    name text,
    owner uuid,
    created_at timestamp with time zone DEFAULT now(),
    updated_at timestamp with time zone DEFAULT now(),
    last_accessed_at timestamp with time zone DEFAULT now(),
    metadata jsonb,
    path_tokens text[] GENERATED ALWAYS AS (string_to_array(name, '/'::text)) STORED,
    version text,
    owner_id text,
    user_metadata jsonb,
    archived_at timestamp with time zone,
    is_delete_marker boolean DEFAULT false NOT NULL,
    is_versioned boolean DEFAULT false NOT NULL
);


ALTER TABLE storage.objects OWNER TO supabase_storage_admin;

--
-- Name: COLUMN objects.owner; Type: COMMENT; Schema: storage; Owner: supabase_storage_admin
--

COMMENT ON COLUMN storage.objects.owner IS 'Field is deprecated, use owner_id instead';


--
-- Name: s3_multipart_uploads; Type: TABLE; Schema: storage; Owner: supabase_storage_admin
--

CREATE TABLE storage.s3_multipart_uploads (
    id text NOT NULL,
    in_progress_size bigint DEFAULT 0 NOT NULL,
    upload_signature text NOT NULL,
    bucket_id text NOT NULL,
    key text NOT NULL COLLATE pg_catalog."C",
    version text NOT NULL,
    owner_id text,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    user_metadata jsonb,
    metadata jsonb
);


ALTER TABLE storage.s3_multipart_uploads OWNER TO supabase_storage_admin;

--
-- Name: s3_multipart_uploads_parts; Type: TABLE; Schema: storage; Owner: supabase_storage_admin
--

CREATE TABLE storage.s3_multipart_uploads_parts (
    id uuid DEFAULT gen_random_uuid() NOT NULL,
    upload_id text NOT NULL,
    size bigint DEFAULT 0 NOT NULL,
    part_number integer NOT NULL,
    bucket_id text NOT NULL,
    key text NOT NULL COLLATE pg_catalog."C",
    etag text NOT NULL,
    owner_id text,
    version text NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE storage.s3_multipart_uploads_parts OWNER TO supabase_storage_admin;

--
-- Name: vector_indexes; Type: TABLE; Schema: storage; Owner: supabase_storage_admin
--

CREATE TABLE storage.vector_indexes (
    id text DEFAULT gen_random_uuid() NOT NULL,
    name text NOT NULL COLLATE pg_catalog."C",
    bucket_id text NOT NULL,
    data_type text NOT NULL,
    dimension integer NOT NULL,
    distance_metric text NOT NULL,
    metadata_configuration jsonb,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE storage.vector_indexes OWNER TO supabase_storage_admin;

--
-- Name: refresh_tokens id; Type: DEFAULT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.refresh_tokens ALTER COLUMN id SET DEFAULT nextval('auth.refresh_tokens_id_seq'::regclass);


--
-- Data for Name: audit_log_entries; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.audit_log_entries (instance_id, id, payload, created_at, ip_address) FROM stdin;
\.


--
-- Data for Name: custom_oauth_providers; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.custom_oauth_providers (id, provider_type, identifier, name, client_id, client_secret, acceptable_client_ids, scopes, pkce_enabled, attribute_mapping, authorization_params, enabled, email_optional, issuer, discovery_url, skip_nonce_check, cached_discovery, discovery_cached_at, authorization_url, token_url, userinfo_url, jwks_uri, created_at, updated_at, custom_claims_allowlist) FROM stdin;
\.


--
-- Data for Name: flow_state; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.flow_state (id, user_id, auth_code, code_challenge_method, code_challenge, provider_type, provider_access_token, provider_refresh_token, created_at, updated_at, authentication_method, auth_code_issued_at, invite_token, referrer, oauth_client_state_id, linking_target_id, email_optional) FROM stdin;
\.


--
-- Data for Name: identities; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.identities (provider_id, user_id, identity_data, provider, last_sign_in_at, created_at, updated_at, id) FROM stdin;
\.


--
-- Data for Name: instances; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.instances (id, uuid, raw_base_config, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: mfa_amr_claims; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.mfa_amr_claims (session_id, created_at, updated_at, authentication_method, id) FROM stdin;
\.


--
-- Data for Name: mfa_challenges; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.mfa_challenges (id, factor_id, created_at, verified_at, ip_address, otp_code, web_authn_session_data) FROM stdin;
\.


--
-- Data for Name: mfa_factors; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.mfa_factors (id, user_id, friendly_name, factor_type, status, created_at, updated_at, secret, phone, last_challenged_at, web_authn_credential, web_authn_aaguid, last_webauthn_challenge_data) FROM stdin;
\.


--
-- Data for Name: oauth_authorizations; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.oauth_authorizations (id, authorization_id, client_id, user_id, redirect_uri, scope, state, resource, code_challenge, code_challenge_method, response_type, status, authorization_code, created_at, expires_at, approved_at, nonce) FROM stdin;
\.


--
-- Data for Name: oauth_client_states; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.oauth_client_states (id, provider_type, code_verifier, created_at) FROM stdin;
\.


--
-- Data for Name: oauth_clients; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.oauth_clients (id, client_secret_hash, registration_type, redirect_uris, grant_types, client_name, client_uri, logo_uri, created_at, updated_at, deleted_at, client_type, token_endpoint_auth_method) FROM stdin;
\.


--
-- Data for Name: oauth_consents; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.oauth_consents (id, user_id, client_id, scopes, granted_at, revoked_at) FROM stdin;
\.


--
-- Data for Name: one_time_tokens; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.one_time_tokens (id, user_id, token_type, token_hash, relates_to, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: refresh_tokens; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.refresh_tokens (instance_id, id, token, user_id, revoked, created_at, updated_at, parent, session_id) FROM stdin;
\.


--
-- Data for Name: saml_providers; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.saml_providers (id, sso_provider_id, entity_id, metadata_xml, metadata_url, attribute_mapping, created_at, updated_at, name_id_format) FROM stdin;
\.


--
-- Data for Name: saml_relay_states; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.saml_relay_states (id, sso_provider_id, request_id, for_email, redirect_to, created_at, updated_at, flow_state_id) FROM stdin;
\.


--
-- Data for Name: schema_migrations; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.schema_migrations (version) FROM stdin;
20171026211738
20171026211808
20171026211834
20180103212743
20180108183307
20180119214651
20180125194653
00
20210710035447
20210722035447
20210730183235
20210909172000
20210927181326
20211122151130
20211124214934
20211202183645
20220114185221
20220114185340
20220224000811
20220323170000
20220429102000
20220531120530
20220614074223
20220811173540
20221003041349
20221003041400
20221011041400
20221020193600
20221021073300
20221021082433
20221027105023
20221114143122
20221114143410
20221125140132
20221208132122
20221215195500
20221215195800
20221215195900
20230116124310
20230116124412
20230131181311
20230322519590
20230402418590
20230411005111
20230508135423
20230523124323
20230818113222
20230914180801
20231027141322
20231114161723
20231117164230
20240115144230
20240214120130
20240306115329
20240314092811
20240427152123
20240612123726
20240729123726
20240802193726
20240806073726
20241009103726
20250717082212
20250731150234
20250804100000
20250901200500
20250903112500
20250904133000
20250925093508
20251007112900
20251104100000
20251111201300
20251201000000
20260115000000
20260121000000
20260219120000
20260302000000
20260625000000
\.


--
-- Data for Name: sessions; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.sessions (id, user_id, created_at, updated_at, factor_id, aal, not_after, refreshed_at, user_agent, ip, tag, oauth_client_id, refresh_token_hmac_key, refresh_token_counter, scopes) FROM stdin;
\.


--
-- Data for Name: sso_domains; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.sso_domains (id, sso_provider_id, domain, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: sso_providers; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.sso_providers (id, resource_id, created_at, updated_at, disabled) FROM stdin;
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.users (instance_id, id, aud, role, email, encrypted_password, email_confirmed_at, invited_at, confirmation_token, confirmation_sent_at, recovery_token, recovery_sent_at, email_change_token_new, email_change, email_change_sent_at, last_sign_in_at, raw_app_meta_data, raw_user_meta_data, is_super_admin, created_at, updated_at, phone, phone_confirmed_at, phone_change, phone_change_token, phone_change_sent_at, email_change_token_current, email_change_confirm_status, banned_until, reauthentication_token, reauthentication_sent_at, is_sso_user, deleted_at, is_anonymous) FROM stdin;
\.


--
-- Data for Name: webauthn_challenges; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.webauthn_challenges (id, user_id, challenge_type, session_data, created_at, expires_at) FROM stdin;
\.


--
-- Data for Name: webauthn_credentials; Type: TABLE DATA; Schema: auth; Owner: supabase_auth_admin
--

COPY auth.webauthn_credentials (id, user_id, credential_id, public_key, attestation_type, aaguid, sign_count, transports, backup_eligible, backed_up, friendly_name, created_at, updated_at, last_used_at) FROM stdin;
\.


--
-- Data for Name: audit_logs; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.audit_logs (id, action_type, entity_table, entity_id, before_value, after_value, reason, ip_address, created_at, actor_id, organization_id) FROM stdin;
\.


--
-- Data for Name: auth_group; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.auth_group (id, name) FROM stdin;
\.


--
-- Data for Name: auth_group_permissions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.auth_group_permissions (id, group_id, permission_id) FROM stdin;
\.


--
-- Data for Name: auth_permission; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.auth_permission (id, name, content_type_id, codename) FROM stdin;
1	Can add log entry	1	add_logentry
2	Can change log entry	1	change_logentry
3	Can delete log entry	1	delete_logentry
4	Can view log entry	1	view_logentry
5	Can add permission	2	add_permission
6	Can change permission	2	change_permission
7	Can delete permission	2	delete_permission
8	Can view permission	2	view_permission
9	Can add group	3	add_group
10	Can change group	3	change_group
11	Can delete group	3	delete_group
12	Can view group	3	view_group
13	Can add content type	4	add_contenttype
14	Can change content type	4	change_contenttype
15	Can delete content type	4	delete_contenttype
16	Can view content type	4	view_contenttype
17	Can add session	5	add_session
18	Can change session	5	change_session
19	Can delete session	5	delete_session
20	Can view session	5	view_session
21	Can add Blacklisted Token	6	add_blacklistedtoken
22	Can change Blacklisted Token	6	change_blacklistedtoken
23	Can delete Blacklisted Token	6	delete_blacklistedtoken
24	Can view Blacklisted Token	6	view_blacklistedtoken
25	Can add Outstanding Token	7	add_outstandingtoken
26	Can change Outstanding Token	7	change_outstandingtoken
27	Can delete Outstanding Token	7	delete_outstandingtoken
28	Can view Outstanding Token	7	view_outstandingtoken
29	Can add Organization	8	add_organization
30	Can change Organization	8	change_organization
31	Can delete Organization	8	delete_organization
32	Can view Organization	8	view_organization
33	Can add Setting	9	add_systemsetting
34	Can change Setting	9	change_systemsetting
35	Can delete Setting	9	delete_systemsetting
36	Can view Setting	9	view_systemsetting
37	Can add Warehouse	10	add_warehouse
38	Can change Warehouse	10	change_warehouse
39	Can delete Warehouse	10	delete_warehouse
40	Can view Warehouse	10	view_warehouse
41	Can add Audit Log	11	add_auditlog
42	Can change Audit Log	11	change_auditlog
43	Can delete Audit Log	11	delete_auditlog
44	Can view Audit Log	11	view_auditlog
45	Can add User	12	add_user
46	Can change User	12	change_user
47	Can delete User	12	delete_user
48	Can view User	12	view_user
49	Can add Permission	13	add_permission
50	Can change Permission	13	change_permission
51	Can delete Permission	13	delete_permission
52	Can view Permission	13	view_permission
53	Can add Role	14	add_role
54	Can change Role	14	change_role
55	Can delete Role	14	delete_role
56	Can view Role	14	view_role
57	Can add Role Permission	15	add_rolepermission
58	Can change Role Permission	15	change_rolepermission
59	Can delete Role Permission	15	delete_rolepermission
60	Can view Role Permission	15	view_rolepermission
61	Can add User Role	16	add_userrole
62	Can change User Role	16	change_userrole
63	Can delete User Role	16	delete_userrole
64	Can view User Role	16	view_userrole
65	Can add Password Reset Token	17	add_passwordresettoken
66	Can change Password Reset Token	17	change_passwordresettoken
67	Can delete Password Reset Token	17	delete_passwordresettoken
68	Can view Password Reset Token	17	view_passwordresettoken
69	Can add Two-Factor Auth Setting	18	add_twofactorauth
70	Can change Two-Factor Auth Setting	18	change_twofactorauth
71	Can delete Two-Factor Auth Setting	18	delete_twofactorauth
72	Can view Two-Factor Auth Setting	18	view_twofactorauth
73	Can add Two-Factor OTP	19	add_twofactorotp
74	Can change Two-Factor OTP	19	change_twofactorotp
75	Can delete Two-Factor OTP	19	delete_twofactorotp
76	Can view Two-Factor OTP	19	view_twofactorotp
77	Can add Backup Code	20	add_backupcode
78	Can change Backup Code	20	change_backupcode
79	Can delete Backup Code	20	delete_backupcode
80	Can view Backup Code	20	view_backupcode
81	Can add Trusted Device	21	add_trusteddevice
82	Can change Trusted Device	21	change_trusteddevice
83	Can delete Trusted Device	21	delete_trusteddevice
84	Can view Trusted Device	21	view_trusteddevice
85	Can add User Session	22	add_usersession
86	Can change User Session	22	change_usersession
87	Can delete User Session	22	delete_usersession
88	Can view User Session	22	view_usersession
89	Can add Login History Entry	23	add_loginhistory
90	Can change Login History Entry	23	change_loginhistory
91	Can delete Login History Entry	23	delete_loginhistory
92	Can view Login History Entry	23	view_loginhistory
93	Can add Owner Action OTP	24	add_owneractionotp
94	Can change Owner Action OTP	24	change_owneractionotp
95	Can delete Owner Action OTP	24	delete_owneractionotp
96	Can view Owner Action OTP	24	view_owneractionotp
97	Can add Owner Verification Log Entry	25	add_ownerverificationlog
98	Can change Owner Verification Log Entry	25	change_ownerverificationlog
99	Can delete Owner Verification Log Entry	25	delete_ownerverificationlog
100	Can view Owner Verification Log Entry	25	view_ownerverificationlog
101	Can add Customer	26	add_customer
102	Can change Customer	26	change_customer
103	Can delete Customer	26	delete_customer
104	Can view Customer	26	view_customer
105	Can add Material Category	27	add_materialcategory
106	Can change Material Category	27	change_materialcategory
107	Can delete Material Category	27	delete_materialcategory
108	Can view Material Category	27	view_materialcategory
109	Can add Supplier Category	28	add_suppliercategory
110	Can change Supplier Category	28	change_suppliercategory
111	Can delete Supplier Category	28	delete_suppliercategory
112	Can view Supplier Category	28	view_suppliercategory
113	Can add Supplier	29	add_supplier
114	Can change Supplier	29	change_supplier
115	Can delete Supplier	29	delete_supplier
116	Can view Supplier	29	view_supplier
117	Can add Supplier Document	30	add_supplierdocument
118	Can change Supplier Document	30	change_supplierdocument
119	Can delete Supplier Document	30	delete_supplierdocument
120	Can view Supplier Document	30	view_supplierdocument
121	Can add Supplier Material	31	add_suppliermaterial
122	Can change Supplier Material	31	change_suppliermaterial
123	Can delete Supplier Material	31	delete_suppliermaterial
124	Can view Supplier Material	31	view_suppliermaterial
125	Can add Item	32	add_item
126	Can change Item	32	change_item
127	Can delete Item	32	delete_item
128	Can view Item	32	view_item
129	Can add Stock	33	add_stock
130	Can change Stock	33	change_stock
131	Can delete Stock	33	delete_stock
132	Can view Stock	33	view_stock
133	Can add Stock Movement	34	add_stockmovement
134	Can change Stock Movement	34	change_stockmovement
135	Can delete Stock Movement	34	delete_stockmovement
136	Can view Stock Movement	34	view_stockmovement
137	Can add Stock Transfer	35	add_stocktransfer
138	Can change Stock Transfer	35	change_stocktransfer
139	Can delete Stock Transfer	35	delete_stocktransfer
140	Can view Stock Transfer	35	view_stocktransfer
141	Can add Department	36	add_department
142	Can change Department	36	change_department
143	Can delete Department	36	delete_department
144	Can view Department	36	view_department
145	Can add Designation	37	add_designation
146	Can change Designation	37	change_designation
147	Can delete Designation	37	delete_designation
148	Can view Designation	37	view_designation
149	Can add Employee	38	add_employee
150	Can change Employee	38	change_employee
151	Can delete Employee	38	delete_employee
152	Can view Employee	38	view_employee
153	Can add Attendance Record	39	add_attendance
154	Can change Attendance Record	39	change_attendance
155	Can delete Attendance Record	39	delete_attendance
156	Can view Attendance Record	39	view_attendance
157	Can add Employee Document	40	add_employeedocument
158	Can change Employee Document	40	change_employeedocument
159	Can delete Employee Document	40	delete_employeedocument
160	Can view Employee Document	40	view_employeedocument
161	Can add Employee Advance	41	add_employeeadvance
162	Can change Employee Advance	41	change_employeeadvance
163	Can delete Employee Advance	41	delete_employeeadvance
164	Can view Employee Advance	41	view_employeeadvance
165	Can add Employee Ledger Entry	42	add_employeeledgerentry
166	Can change Employee Ledger Entry	42	change_employeeledgerentry
167	Can delete Employee Ledger Entry	42	delete_employeeledgerentry
168	Can view Employee Ledger Entry	42	view_employeeledgerentry
169	Can add Purchase Order	43	add_purchaseorder
170	Can change Purchase Order	43	change_purchaseorder
171	Can delete Purchase Order	43	delete_purchaseorder
172	Can view Purchase Order	43	view_purchaseorder
173	Can add Purchase Item	44	add_purchaseitem
174	Can change Purchase Item	44	change_purchaseitem
175	Can delete Purchase Item	44	delete_purchaseitem
176	Can view Purchase Item	44	view_purchaseitem
177	Can add Goods Receipt	45	add_goodsreceipt
178	Can change Goods Receipt	45	change_goodsreceipt
179	Can delete Goods Receipt	45	delete_goodsreceipt
180	Can view Goods Receipt	45	view_goodsreceipt
181	Can add Goods Receipt Item	46	add_goodsreceiptitem
182	Can change Goods Receipt Item	46	change_goodsreceiptitem
183	Can delete Goods Receipt Item	46	delete_goodsreceiptitem
184	Can view Goods Receipt Item	46	view_goodsreceiptitem
185	Can add Purchase Return	47	add_purchasereturn
186	Can change Purchase Return	47	change_purchasereturn
187	Can delete Purchase Return	47	delete_purchasereturn
188	Can view Purchase Return	47	view_purchasereturn
189	Can add Purchase Return Item	48	add_purchasereturnitem
190	Can change Purchase Return Item	48	change_purchasereturnitem
191	Can delete Purchase Return Item	48	delete_purchasereturnitem
192	Can view Purchase Return Item	48	view_purchasereturnitem
193	Can add Purchase Payment	49	add_purchasepayment
194	Can change Purchase Payment	49	change_purchasepayment
195	Can delete Purchase Payment	49	delete_purchasepayment
196	Can view Purchase Payment	49	view_purchasepayment
197	Can add Supplier Bill	50	add_supplierbill
198	Can change Supplier Bill	50	change_supplierbill
199	Can delete Supplier Bill	50	delete_supplierbill
200	Can view Supplier Bill	50	view_supplierbill
201	Can add Sales Delivery	51	add_salesdelivery
202	Can change Sales Delivery	51	change_salesdelivery
203	Can delete Sales Delivery	51	delete_salesdelivery
204	Can view Sales Delivery	51	view_salesdelivery
205	Can add Sales Item	52	add_salesitem
206	Can change Sales Item	52	change_salesitem
207	Can delete Sales Item	52	delete_salesitem
208	Can view Sales Item	52	view_salesitem
209	Can add Sales Order	53	add_salesorder
210	Can change Sales Order	53	change_salesorder
211	Can delete Sales Order	53	delete_salesorder
212	Can view Sales Order	53	view_salesorder
213	Can add Sales Return	54	add_salesreturn
214	Can change Sales Return	54	change_salesreturn
215	Can delete Sales Return	54	delete_salesreturn
216	Can view Sales Return	54	view_salesreturn
217	Can add Sales Return Item	55	add_salesreturnitem
218	Can change Sales Return Item	55	change_salesreturnitem
219	Can delete Sales Return Item	55	delete_salesreturnitem
220	Can view Sales Return Item	55	view_salesreturnitem
221	Can add Sales Payment	56	add_salespayment
222	Can change Sales Payment	56	change_salespayment
223	Can delete Sales Payment	56	delete_salespayment
224	Can view Sales Payment	56	view_salespayment
225	Can add Sales Document	57	add_salesdocument
226	Can change Sales Document	57	change_salesdocument
227	Can delete Sales Document	57	delete_salesdocument
228	Can view Sales Document	57	view_salesdocument
229	Can add Sales Delivery Item	58	add_salesdeliveryitem
230	Can change Sales Delivery Item	58	change_salesdeliveryitem
231	Can delete Sales Delivery Item	58	delete_salesdeliveryitem
232	Can view Sales Delivery Item	58	view_salesdeliveryitem
233	Can add Khata Adjustment	59	add_khataadjustment
234	Can change Khata Adjustment	59	change_khataadjustment
235	Can delete Khata Adjustment	59	delete_khataadjustment
236	Can view Khata Adjustment	59	view_khataadjustment
237	Can add Khata Payment	60	add_khatapayment
238	Can change Khata Payment	60	change_khatapayment
239	Can delete Khata Payment	60	delete_khatapayment
240	Can view Khata Payment	60	view_khatapayment
241	Can add Loan	61	add_loan
242	Can change Loan	61	change_loan
243	Can delete Loan	61	delete_loan
244	Can view Loan	61	view_loan
245	Can add Loan Document	62	add_loandocument
246	Can change Loan Document	62	change_loandocument
247	Can delete Loan Document	62	delete_loandocument
248	Can view Loan Document	62	view_loandocument
249	Can add Loan Repayment	63	add_loanrepayment
250	Can change Loan Repayment	63	change_loanrepayment
251	Can delete Loan Repayment	63	delete_loanrepayment
252	Can view Loan Repayment	63	view_loanrepayment
253	Can add draft	64	add_draft
254	Can change draft	64	change_draft
255	Can delete draft	64	delete_draft
256	Can view draft	64	view_draft
\.


--
-- Data for Name: customers; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.customers (id, created_at, updated_at, is_deleted, deleted_at, name, customer_type, phone, alternate_phone, email, address, city, credit_limit, opening_balance, notes, is_active, created_by_id, deleted_by_id, organization_id, customer_code, company_name, whatsapp, cnic, ntn, province, postal_code, category, payment_terms, opening_balance_type) FROM stdin;
\.


--
-- Data for Name: django_admin_log; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.django_admin_log (id, action_time, object_id, object_repr, action_flag, change_message, content_type_id, user_id) FROM stdin;
\.


--
-- Data for Name: django_content_type; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.django_content_type (id, app_label, model) FROM stdin;
1	admin	logentry
2	auth	permission
3	auth	group
4	contenttypes	contenttype
5	sessions	session
6	token_blacklist	blacklistedtoken
7	token_blacklist	outstandingtoken
8	core	organization
9	core	systemsetting
10	core	warehouse
11	core	auditlog
12	accounts	user
13	accounts	permission
14	accounts	role
15	accounts	rolepermission
16	accounts	userrole
17	accounts	passwordresettoken
18	accounts	twofactorauth
19	accounts	twofactorotp
20	accounts	backupcode
21	accounts	trusteddevice
22	accounts	usersession
23	accounts	loginhistory
24	accounts	owneractionotp
25	accounts	ownerverificationlog
26	customers	customer
27	suppliers	materialcategory
28	suppliers	suppliercategory
29	suppliers	supplier
30	suppliers	supplierdocument
31	suppliers	suppliermaterial
32	inventory	item
33	inventory	stock
34	inventory	stockmovement
35	inventory	stocktransfer
36	employees	department
37	employees	designation
38	employees	employee
39	employees	attendance
40	employees	employeedocument
41	employees	employeeadvance
42	employees	employeeledgerentry
43	purchases	purchaseorder
44	purchases	purchaseitem
45	purchases	goodsreceipt
46	purchases	goodsreceiptitem
47	purchases	purchasereturn
48	purchases	purchasereturnitem
49	purchases	purchasepayment
50	purchases	supplierbill
51	sales	salesdelivery
52	sales	salesitem
53	sales	salesorder
54	sales	salesreturn
55	sales	salesreturnitem
56	sales	salespayment
57	sales	salesdocument
58	sales	salesdeliveryitem
59	khata	khataadjustment
60	khata	khatapayment
61	khata	loan
62	khata	loandocument
63	khata	loanrepayment
64	drafts	draft
\.


--
-- Data for Name: django_migrations; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.django_migrations (id, app, name, applied) FROM stdin;
1	accounts	0001_initial	2026-08-29 02:53:34.715+00
2	core	0001_initial	2026-08-29 02:53:37.038926+00
3	customers	0001_initial	2026-08-29 02:53:39.027492+00
4	accounts	0002_initial	2026-08-29 02:53:41.992898+00
5	customers	0002_seed_permissions	2026-08-29 02:53:44.591687+00
6	accounts	0003_passwordresettoken	2026-08-29 02:53:45.729003+00
7	accounts	0004_two_factor_auth	2026-08-29 02:53:47.793753+00
8	accounts	0005_seed_default_roles	2026-08-29 02:53:51.052645+00
9	accounts	0006_user_session	2026-08-29 02:53:52.179122+00
10	accounts	0007_login_history	2026-08-29 02:53:53.911633+00
11	accounts	0005_rename_password_re_user_id_18f2a1_idx_password_re_user_id_9530b9_idx	2026-08-29 02:53:54.2761+00
12	accounts	0008_merge_20260809_0930	2026-08-29 02:53:54.506573+00
13	accounts	0009_rename_login_histo_user_id_5f8b3d_idx_login_histo_user_id_dc65a1_idx_and_more	2026-08-29 02:53:55.377923+00
14	accounts	0010_user_avatar	2026-08-29 02:53:55.879458+00
15	accounts	0011_alter_twofactorotp_purpose_owneractionotp_and_more	2026-08-29 02:53:57.958643+00
16	accounts	0012_widen_owner_action_target_id	2026-08-29 02:53:58.497695+00
17	contenttypes	0001_initial	2026-08-29 02:53:59.089783+00
18	admin	0001_initial	2026-08-29 02:54:00.213145+00
19	admin	0002_logentry_remove_auto_add	2026-08-29 02:54:00.349603+00
20	admin	0003_logentry_add_action_flag_choices	2026-08-29 02:54:00.759165+00
21	contenttypes	0002_remove_content_type_name	2026-08-29 02:54:01.590838+00
22	auth	0001_initial	2026-08-29 02:54:03.597718+00
23	auth	0002_alter_permission_name_max_length	2026-08-29 02:54:04.032975+00
24	auth	0003_alter_user_email_max_length	2026-08-29 02:54:04.278849+00
25	auth	0004_alter_user_username_opts	2026-08-29 02:54:04.652555+00
26	auth	0005_alter_user_last_login_null	2026-08-29 02:54:05.010877+00
27	auth	0006_require_contenttypes_0002	2026-08-29 02:54:05.368366+00
28	auth	0007_alter_validators_add_error_messages	2026-08-29 02:54:05.742764+00
29	auth	0008_alter_user_username_max_length	2026-08-29 02:54:06.118444+00
30	auth	0009_alter_user_last_name_max_length	2026-08-29 02:54:06.501205+00
31	auth	0010_alter_group_name_max_length	2026-08-29 02:54:07.194453+00
32	auth	0011_update_proxy_permissions	2026-08-29 02:54:07.531458+00
33	auth	0012_alter_user_first_name_max_length	2026-08-29 02:54:07.893459+00
34	core	0002_backfill_main_warehouse	2026-08-29 02:54:08.640132+00
35	core	0003_organization_letterhead_fields	2026-08-29 02:54:09.785008+00
36	core	0004_organization_logo	2026-08-29 02:54:10.262828+00
37	customers	0003_customer_add_fields	2026-08-29 02:54:13.574693+00
38	customers	0004_backfill_customer_data	2026-08-29 02:54:14.113769+00
39	customers	0005_customer_finalize_fields	2026-08-29 02:54:14.824133+00
40	customers	0006_rename_customers_org_category_idx_customers_organiz_f8a63b_idx_and_more	2026-08-29 02:54:15.620803+00
41	drafts	0001_initial	2026-08-29 02:54:16.960901+00
42	employees	0001_initial	2026-08-29 02:54:24.054366+00
43	employees	0002_seed_permissions	2026-08-29 02:54:28.216546+00
44	employees	0003_employee_salary_khata	2026-08-29 02:54:33.973909+00
45	employees	0004_seed_salary_permissions	2026-08-29 02:54:37.096422+00
46	employees	0005_backfill_role_permissions	2026-08-29 02:54:37.695874+00
47	suppliers	0001_initial	2026-08-29 02:54:47.24185+00
48	suppliers	0002_seed_permissions	2026-08-29 02:54:50.776811+00
49	suppliers	0003_alter_supplier_supplier_code	2026-08-29 02:54:51.109719+00
50	inventory	0001_initial	2026-08-29 02:54:55.542819+00
51	inventory	0002_seed_permissions	2026-08-29 02:54:59.29956+00
52	inventory	0003_backfill_role_permissions	2026-08-29 02:54:59.881044+00
53	inventory	0004_stockmovement	2026-08-29 02:55:02.204118+00
54	inventory	0005_stocktransfer	2026-08-29 02:55:05.15107+00
55	inventory	0006_item_measurement_family	2026-08-29 02:55:07.12324+00
56	inventory	0007_widen_cost_precision	2026-08-29 02:55:08.092276+00
57	khata	0001_initial	2026-08-29 02:55:20.511578+00
58	khata	0002_seed_permissions	2026-08-29 02:55:25.215003+00
59	khata	0003_backfill_role_permissions	2026-08-29 02:55:25.77813+00
60	khata	0004_employeeledgerentry_adjustment_increases_payable	2026-08-29 02:55:26.305628+00
61	khata	0005_employee_khata_moved_to_apps_employees	2026-08-29 02:55:30.524887+00
62	purchases	0001_initial	2026-08-29 02:55:46.610798+00
63	purchases	0002_seed_permissions	2026-08-29 02:55:51.592985+00
64	purchases	0003_backfill_role_permissions	2026-08-29 02:55:52.209478+00
65	purchases	0004_rename_goods_recei_organiz_182f22_idx_goods_recei_organiz_c3e5ac_idx_and_more	2026-08-29 02:55:59.617161+00
66	purchases	0005_purchasereturn_deductions	2026-08-29 02:56:00.870149+00
67	purchases	0006_purchaseitem_allocated_charges_and_more	2026-08-29 02:56:02.256143+00
68	purchases	0007_backfill_landed_cost	2026-08-29 02:56:03.062458+00
69	purchases	0008_alter_purchaseitem_unit	2026-08-29 02:56:03.371469+00
70	purchases	0009_alter_purchaseitem_landed_unit_cost	2026-08-29 02:56:04.063152+00
71	reports	0001_seed_permissions	2026-08-29 02:56:05.925421+00
72	reports	0002_backfill_role_permissions	2026-08-29 02:56:06.500289+00
73	sales	0001_initial	2026-08-29 02:56:22.336929+00
74	sales	0002_seed_permissions	2026-08-29 02:56:26.979786+00
75	sales	0003_backfill_role_permissions	2026-08-29 02:56:27.621631+00
76	sales	0004_walk_in_customer	2026-08-29 02:56:30.051662+00
77	sales	0005_refunds_and_return_documents	2026-08-29 02:56:32.974328+00
78	sales	0006_returned_payment_status	2026-08-29 02:56:33.249904+00
79	sales	0007_alter_salesitem_unit	2026-08-29 02:56:33.710959+00
80	sessions	0001_initial	2026-08-29 02:56:34.65258+00
81	suppliers	0004_supplier_is_walk_in	2026-08-29 02:56:35.314451+00
82	token_blacklist	0001_initial	2026-08-29 02:56:36.686193+00
83	token_blacklist	0002_outstandingtoken_jti_hex	2026-08-29 02:56:37.206073+00
84	token_blacklist	0003_auto_20171017_2007	2026-08-29 02:56:37.805705+00
85	token_blacklist	0004_auto_20171017_2013	2026-08-29 02:56:38.622239+00
86	token_blacklist	0005_remove_outstandingtoken_jti	2026-08-29 02:56:39.195681+00
87	token_blacklist	0006_auto_20171017_2113	2026-08-29 02:56:39.867485+00
88	token_blacklist	0007_auto_20171017_2214	2026-08-29 02:56:41.504821+00
89	token_blacklist	0008_migrate_to_bigautofield	2026-08-29 02:56:43.356351+00
90	token_blacklist	0010_fix_migrate_to_bigautofield	2026-08-29 02:56:43.774184+00
91	token_blacklist	0011_linearizes_history	2026-08-29 02:56:44.122718+00
92	token_blacklist	0012_alter_outstandingtoken_user	2026-08-29 02:56:44.599077+00
93	token_blacklist	0013_alter_blacklistedtoken_options_and_more	2026-08-29 02:56:45.097877+00
\.


--
-- Data for Name: django_session; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.django_session (session_key, session_data, expire_date) FROM stdin;
\.


--
-- Data for Name: drafts; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.drafts (id, created_at, updated_at, module, form_type, record_id, title, data, organization_id, user_id) FROM stdin;
eb697946-afc5-474f-aac8-2d7a03ef529d	2026-08-29 04:45:59.208299+00	2026-08-29 04:46:01.217745+00	sales	new_sale		New sale	{"form": {"tax": "0", "notes": "", "customer": "", "discount": "0", "due_date": "", "sale_date": "2026-08-29", "warehouse": "e0decd39-23f0-45eb-be64-538f5b5abd59", "customerType": "registered", "other_charges": "0", "payment_terms": "cash", "internal_remarks": "", "transport_charges": "0", "walk_in_customer_name": "", "walk_in_customer_phone": ""}, "lines": [{"tax": "0", "item": "", "rate": "", "unit": "", "discount": "0", "quantity_ordered": ""}]}	872ee9ee-c6fc-434d-b697-b7cd92e1e43b	d0508241-f0c7-4322-b251-74e8d87b2e44
\.


--
-- Data for Name: employee_advances; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.employee_advances (id, created_at, updated_at, amount, remaining_amount, status, advance_date, payment_method, reference, notes, cancelled_at, cancel_reason, cancelled_by_id, employee_id, organization_id, recorded_by_id) FROM stdin;
\.


--
-- Data for Name: employee_attendance; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.employee_attendance (id, created_at, updated_at, date, check_in, check_out, status, notes, created_by_id, organization_id, employee_id) FROM stdin;
\.


--
-- Data for Name: employee_departments; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.employee_departments (id, created_at, updated_at, name, description, is_active, organization_id) FROM stdin;
\.


--
-- Data for Name: employee_designations; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.employee_designations (id, created_at, updated_at, name, description, is_active, organization_id) FROM stdin;
\.


--
-- Data for Name: employee_documents; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.employee_documents (id, created_at, updated_at, document_type, file, notes, employee_id, organization_id, uploaded_by_id) FROM stdin;
\.


--
-- Data for Name: employee_ledger_entries; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.employee_ledger_entries (id, created_at, updated_at, entry_type, direction, amount, gross_amount, balance_after, payment_method, reference, notes, transaction_date, period_label, advance_settlement_amount, is_cancelled, cancelled_at, cancel_reason, advance_id, cancelled_by_id, employee_id, organization_id, recorded_by_id) FROM stdin;
\.


--
-- Data for Name: employees; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.employees (id, created_at, updated_at, is_deleted, deleted_at, employee_code, full_name, photo, cnic, mobile, whatsapp, email, address, city, joining_date, employment_type, status, notes, created_by_id, deleted_by_id, department_id, designation_id, organization_id, supervisor_id, current_balance, custom_payment_amount, custom_payment_notes, daily_rate, last_payment_date, monthly_salary, outstanding_advance_total, payment_frequency, weekly_rate) FROM stdin;
\.


--
-- Data for Name: goods_receipt_items; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.goods_receipt_items (id, created_at, updated_at, received_quantity, notes, goods_receipt_id, organization_id, purchase_item_id, stock_movement_id) FROM stdin;
\.


--
-- Data for Name: goods_receipts; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.goods_receipts (id, created_at, updated_at, receipt_number, receipt_date, status, notes, organization_id, purchase_id, received_by_id, supplier_id) FROM stdin;
\.


--
-- Data for Name: inventory_items; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.inventory_items (id, created_at, updated_at, is_deleted, deleted_at, item_code, name, description, unit, barcode, purchase_price, selling_price, minimum_stock_level, maximum_stock_level, reorder_level, is_active, category_id, created_by_id, deleted_by_id, organization_id, measurement_family) FROM stdin;
\.


--
-- Data for Name: inventory_stock; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.inventory_stock (id, created_at, updated_at, quantity, reserved_quantity, average_cost, item_id, organization_id, warehouse_id) FROM stdin;
\.


--
-- Data for Name: inventory_stock_movements; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.inventory_stock_movements (id, created_at, updated_at, movement_type, quantity, before_quantity, after_quantity, unit_cost, reference, reason, created_by_id, item_id, organization_id, related_movement_id, warehouse_id) FROM stdin;
\.


--
-- Data for Name: inventory_stock_transfers; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.inventory_stock_transfers (id, created_at, updated_at, quantity, status, reference, reason, completed_at, cancelled_at, cancelled_by_id, completed_by_id, created_by_id, destination_warehouse_id, in_movement_id, item_id, organization_id, out_movement_id, source_warehouse_id) FROM stdin;
\.


--
-- Data for Name: khata_adjustments; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.khata_adjustments (id, created_at, updated_at, adjustment_number, party_type, party_id, party_display_name, adjustment_type, amount, adjustment_date, reason, reference, notes, is_reversed, reversed_at, reversal_reason, created_by_id, organization_id, reversed_by_id, reverses_id) FROM stdin;
\.


--
-- Data for Name: khata_loan_documents; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.khata_loan_documents (id, created_at, updated_at, document_type, file, notes, loan_id, organization_id, uploaded_by_id) FROM stdin;
\.


--
-- Data for Name: khata_loan_repayments; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.khata_loan_repayments (id, created_at, updated_at, amount, payment_method, payment_date, reference, notes, is_cancelled, cancelled_at, cancel_reason, cancelled_by_id, loan_id, organization_id, recorded_by_id) FROM stdin;
\.


--
-- Data for Name: khata_loans; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.khata_loans (id, created_at, updated_at, loan_number, direction, counterparty_name, counterparty_type, counterparty_phone, counterparty_address, principal_amount, loan_date, due_date, interest_type, interest_value, purpose, reference, notes, status, cancelled_at, cancel_reason, cancelled_by_id, created_by_id, organization_id) FROM stdin;
\.


--
-- Data for Name: khata_payments; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.khata_payments (id, created_at, updated_at, payment_number, direction, payment_type, account_name, amount, payment_method, payment_date, reference, notes, is_cancelled, cancelled_at, cancel_reason, cancelled_by_id, organization_id, recorded_by_id) FROM stdin;
\.


--
-- Data for Name: login_history; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.login_history (id, phone_attempted, was_successful, failure_reason, used_two_factor, browser, device, user_agent, ip_address, login_at, logout_at, session_id, user_id) FROM stdin;
b8dcb9e3-f295-4add-ba66-e2c7d1841538	talha123221@outlook.com	f	unknown_account	f	Chrome	Windows 10/11	Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36	127.0.0.1	2026-08-29 02:59:27.532184+00	\N	\N	\N
95a80474-24f0-4898-b3b0-abb2d373b198	03159079530	t		f	Chrome	Windows 10/11	Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36	127.0.0.1	2026-08-29 04:43:57.890759+00	\N	5c8b0185-f3eb-496c-a887-b06e97cbc632	d0508241-f0c7-4322-b251-74e8d87b2e44
\.


--
-- Data for Name: organizations; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.organizations (id, created_at, updated_at, name, business_type, default_currency, timezone, is_active, address, phone, email, logo) FROM stdin;
5ba927f8-b04b-477d-ad04-ed6546312bec	2026-08-29 03:07:02.690701+00	2026-08-29 03:07:02.690701+00	Shezad Enterprise	Wholesale	PKR	Asia/Karachi	t	Pakistan			
872ee9ee-c6fc-434d-b697-b7cd92e1e43b	2026-08-29 03:07:40.674948+00	2026-08-29 04:45:37.619866+00	Shezad Enterprise	Wholesale	PKR	Asia/Karachi	t	Pakistan			organization_logos/Untitled_design_1_LqaYzo4.png
\.


--
-- Data for Name: owner_action_otps; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.owner_action_otps (id, created_at, updated_at, action_code, target_id, code_hash, expires_at, used_at, attempts, requested_by_id, security_owner_id) FROM stdin;
\.


--
-- Data for Name: owner_verification_log; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.owner_verification_log (id, action_code, target_id, result, created_at, requested_by_id, security_owner_id) FROM stdin;
\.


--
-- Data for Name: password_reset_tokens; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.password_reset_tokens (id, created_at, updated_at, token_hash, channel, expires_at, used_at, requested_ip, user_id) FROM stdin;
\.


--
-- Data for Name: permissions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.permissions (id, code, description) FROM stdin;
128fa9d1-604d-4d0c-a6e0-ade9e1fbc628	customer.view	View customers
fdc8404e-20f7-43d2-976e-97369f8f5c4b	customer.create	Create customers
525d04cb-ae11-40c9-bd00-4a91468e024b	customer.update	Edit customers
cc559cfd-629c-465c-9399-8ebb546d5e0d	customer.delete	Archive / restore customers
f5a09d54-7e9e-4047-b8bf-879aa37fb34b	user.manage	Create, edit, and deactivate user accounts
8c0def6e-4d24-491b-8cc5-20475b5df41b	role.manage	Create roles and assign permissions to them
32224c65-2a6b-48a1-87a7-a055be5e5732	session.manage_own	View and revoke this user's own active sessions/devices
4ec82162-1bf3-4f6b-a68b-3424dbf2cc93	session.manage_others	View and revoke any user's active sessions/devices (SRS Phase 7)
3baeb220-50c3-4a12-b3bd-e24dad019fe2	security.audit_log.view	View the organization's security audit log (SRS Phase 10)
eb53800f-d26f-4fcc-9d0f-278c0007053d	security.owner_settings	Access Owner-only settings and financial/permission changes (SRS Phase 11)
f7232158-25ec-4dd8-98f9-b5ae72bfa83d	security.login_history.view_others	View other users' login history, not just your own (SRS Phase 8)
aded7415-569f-4a65-bc47-85c9489470b0	employee.view	View employees, departments, and designations
69bac389-1439-4fb3-8ed5-26566184e633	employee.create	Create employees
1ac0dcb1-b239-4cdf-ba3e-1aca118a4d74	employee.update	Edit employees, departments, and designations
056ddcdb-80aa-46fc-8bd4-93cbb13354ac	employee.delete	Archive / restore employees
76b16a90-0e58-4e4c-8339-01169b53a1ac	attendance.view	View attendance records
447216c4-b031-4fb6-a939-9f281698a854	attendance.create	Mark attendance
e7110938-8631-4126-918a-502ad55afa80	attendance.update	Edit attendance records
b5a9e3d0-7a83-4ea3-bc74-d7c044ef32cc	attendance.delete	Delete attendance records
8eee3025-78bc-408e-adcc-db9679c587a2	employee.salary.view	View employee salary/Khata data, ledger entries, and advances
c4780bdd-8adf-4939-96f1-0cb278ddfa8b	employee.salary.create	Record employee earnings and payments (salary, bonus, overtime, fine, deduction)
096746c0-76b9-4cd5-9a02-9fd896ba713f	employee.salary.update	Cancel/correct posted salary or advance transactions
f33e88c4-c801-4b23-9dd2-574c051ecfb8	employee.salary.advance	Record employee salary advances
fb500488-527b-4429-9c12-8ad593d2702e	employee.salary.adjust	Post manual salary adjustments
0254d939-cab1-45df-b4ab-97707d8bf31a	employee.salary.receipt	View/print employee payment receipts
c0105d6c-cdb4-423c-ad9d-3194dbb48100	supplier.view	View suppliers
d0bd2dc3-3019-4d1b-a3f7-0a4e83393c87	supplier.create	Create suppliers
8eaee416-f4f9-413e-84d9-af2a677a2ad0	supplier.update	Edit suppliers
466d5b85-3cce-4e12-805f-f95984cda6c6	supplier.delete	Archive / restore suppliers
aba656d3-8463-4b8f-8af0-df26216cac7e	supplier.block	Block suppliers
46fe43ec-9462-4c5a-a097-c7edea9e40e3	supplier.modify_financials	Modify supplier financial information
b61d1295-cf70-46cb-91d2-0f9e0f2dab72	supplier.verify_document	Verify supplier documents
51a03d03-d1b9-4a1b-a70f-12ed3a867b3f	inventory.view	View items and stock
85042245-898d-40c2-8f7d-95adb8825276	inventory.create	Create inventory items
f667e4f0-9f43-4db3-ad5f-73ea7e3bf7e1	inventory.update	Edit inventory items
77c37b93-e5ac-469c-9a5f-ddb22c06a8c2	inventory.delete	Archive / restore inventory items
a4568f95-996e-4902-b4f3-46f20fb6e4fe	inventory.adjust	Adjust stock quantities (Phase 2)
c4660ead-7f0a-4299-97c4-44f503a7a4c3	inventory.transfer	Transfer stock between warehouses (Phase 3)
7f8eb8a4-156b-437c-b86d-75f888fb8f66	inventory.manage	Directly manage stock records (opening stock, corrections)
9530847b-d05b-4d32-a493-964c941260d6	khata.view	View Khata ledgers, statements, and transactions
c1f97439-e8e2-4c45-8e08-62999b5a267b	khata.payment	Record Khata payments (employee, loan, other)
7251bc95-df2f-4849-a7a8-4295bc68eab3	khata.adjust	Create and reverse manual Khata adjustments
474ed3b9-8020-4505-9a45-5fa54d61de6d	khata.loan.create	Create loans (money lent / borrowed)
542a25ef-4ba1-48b1-a24f-98d84a25b282	khata.loan.repay	Record loan repayments
5bd364de-8abe-4b7a-b56a-3c824011e2df	khata.loan.update	Edit or cancel a loan
e9a30c1a-f9c3-46c5-b4e5-cb7130a4525f	khata.statement	View and print Customer/Supplier/Employee/Loan statements
ac3e03a2-a1cb-4683-aad4-ba5f12098604	khata.delete	Reverse/void Khata financial records (never a hard delete)
2bd80cd7-64d9-4aab-9615-00519570b6a6	purchase.view	View purchase orders
1c975f80-6f14-4015-bf67-ddc61a374bf7	purchase.create	Create purchase orders
3cea171c-ee86-4908-8378-658d848b7017	purchase.update	Edit purchase orders
381215a2-8b97-4e3a-8346-1b9233af0cd6	purchase.delete	Delete/cancel purchase orders
3b8ce6b8-f285-451f-a26b-be5c1fe60e4d	purchase.receive	Record goods receipts against a purchase order
7817ace5-969e-4d59-8138-9ac3e1349bac	purchase.return	Create purchase returns
fe37093f-f583-46f1-863e-68335451404a	purchase.return_approve	Approve/process purchase returns
ab9e2d12-c784-4fa1-a2bf-d44084ba6d46	purchase.payment	Record payments against a purchase order
6dfdcd0f-1935-40f6-9a86-d1d368000b5f	purchase.print	Print/download the ERP-generated purchase invoice
9ded29ea-187e-4704-9257-ee4363ac84e6	reports.view	View Reports section, Business Overview, Sales/Purchase/Inventory/Returns reports
477cf0ba-e9c5-42e1-9dc3-b3a156ce15ae	reports.financial.view	View Khata Report, Payment Report, and Customer/Supplier statements
e41badb8-52b6-4c73-9493-9d6ad16da923	reports.employee.view	View Employee Report and Employee salary statements
a48066e0-2aee-47f3-b249-3bd5363b9857	sale.view	View sales orders
cb696e50-d701-4053-8349-a25af05f9483	sale.create	Create sales orders
b54b128d-77b9-453c-ba14-faadbf24870b	sale.update	Edit draft sales orders
4beca681-9b81-41be-a9c0-694a61ea2ad3	sale.delete	Archive / restore sales orders
30f98b6b-45b4-4d15-a65b-941c53f70f16	sale.confirm	Confirm sales orders
caf4df5a-ab41-46ee-9635-dcf3a06d9103	sale.deliver	Record sales deliveries
b3e37dee-fabb-4e46-a1da-480af7080290	sale.return	Request, approve, and process sales returns
47ee3ca1-aa85-4d4c-9604-ae22bad8c628	sale.payment	Record sales payments
ab72d4a7-3c11-4d66-8619-a5b6b2ce8634	sale.cancel	Cancel sales orders
\.


--
-- Data for Name: purchase_items; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.purchase_items (id, created_at, updated_at, quantity, unit, rate, discount_amount, tax_amount, line_total, received_quantity, returned_quantity, notes, item_id, organization_id, purchase_id, allocated_charges, landed_unit_cost) FROM stdin;
\.


--
-- Data for Name: purchase_orders; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.purchase_orders (id, created_at, updated_at, purchase_number, order_date, expected_delivery_date, status, payment_status, payment_method, payment_terms_days, due_date, subtotal, discount_amount, tax_amount, transport_charges, other_charges, grand_total, amount_paid, notes, internal_remarks, cancelled_at, cancel_reason, cancelled_by_id, created_by_id, organization_id, supplier_id, warehouse_id) FROM stdin;
\.


--
-- Data for Name: purchase_payments; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.purchase_payments (id, created_at, updated_at, amount, method, payment_date, reference, notes, organization_id, purchase_id, recorded_by_id) FROM stdin;
\.


--
-- Data for Name: purchase_return_items; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.purchase_return_items (id, created_at, updated_at, returned_quantity, rate, return_amount, condition, notes, organization_id, purchase_item_id, purchase_return_id, stock_movement_id) FROM stdin;
\.


--
-- Data for Name: purchase_returns; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.purchase_returns (id, created_at, updated_at, return_number, return_date, reason, status, total_return_amount, notes, approved_at, processed_at, cancelled_at, approved_by_id, cancelled_by_id, created_by_id, organization_id, processed_by_id, purchase_id, supplier_id, deduction_amount, transport_charges) FROM stdin;
\.


--
-- Data for Name: purchase_supplier_bills; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.purchase_supplier_bills (id, created_at, updated_at, file, original_filename, is_active, deleted_at, deleted_by_id, organization_id, purchase_id, replaced_by_id, uploaded_by_id) FROM stdin;
\.


--
-- Data for Name: role_permissions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.role_permissions (id, permission_id, role_id) FROM stdin;
bd2d308e-0d32-472e-8ef1-65ab56e623ce	f5a09d54-7e9e-4047-b8bf-879aa37fb34b	d791e68d-db71-4fd1-871e-e7131834af8b
9410d65e-e3c9-4c77-843d-6cf6dc19d842	8c0def6e-4d24-491b-8cc5-20475b5df41b	d791e68d-db71-4fd1-871e-e7131834af8b
9da58e3c-4faa-459c-92ed-edf248e3727c	32224c65-2a6b-48a1-87a7-a055be5e5732	d791e68d-db71-4fd1-871e-e7131834af8b
32369f5e-6c8d-49cc-9556-4bc3ef8c2934	4ec82162-1bf3-4f6b-a68b-3424dbf2cc93	d791e68d-db71-4fd1-871e-e7131834af8b
bb22ba60-f9c0-435b-936f-f733c947edec	3baeb220-50c3-4a12-b3bd-e24dad019fe2	d791e68d-db71-4fd1-871e-e7131834af8b
f65410d3-3200-4b6d-a6e4-6e99dcf437db	eb53800f-d26f-4fcc-9d0f-278c0007053d	d791e68d-db71-4fd1-871e-e7131834af8b
c361d091-6ea5-4a8b-9730-85c8b455d715	f7232158-25ec-4dd8-98f9-b5ae72bfa83d	d791e68d-db71-4fd1-871e-e7131834af8b
28401022-12c5-49db-8076-b70492c1d040	128fa9d1-604d-4d0c-a6e0-ade9e1fbc628	d791e68d-db71-4fd1-871e-e7131834af8b
0f41b3e3-45ea-4e9d-92b2-60c583c63e5b	fdc8404e-20f7-43d2-976e-97369f8f5c4b	d791e68d-db71-4fd1-871e-e7131834af8b
1c41ca2f-3339-4607-83c1-db923cd437d7	525d04cb-ae11-40c9-bd00-4a91468e024b	d791e68d-db71-4fd1-871e-e7131834af8b
86783d26-5838-445a-a1bc-bcf79d7f32e4	cc559cfd-629c-465c-9399-8ebb546d5e0d	d791e68d-db71-4fd1-871e-e7131834af8b
8389d9c0-0ded-49df-8505-019d793091ae	c0105d6c-cdb4-423c-ad9d-3194dbb48100	d791e68d-db71-4fd1-871e-e7131834af8b
5ad3aa2f-457a-42c0-8cc5-05a345e7fd08	d0bd2dc3-3019-4d1b-a3f7-0a4e83393c87	d791e68d-db71-4fd1-871e-e7131834af8b
52bb9926-eff1-404e-9883-28f1a3cdee06	8eaee416-f4f9-413e-84d9-af2a677a2ad0	d791e68d-db71-4fd1-871e-e7131834af8b
1e5bd353-5753-47c0-857a-b98f2217fc8e	466d5b85-3cce-4e12-805f-f95984cda6c6	d791e68d-db71-4fd1-871e-e7131834af8b
5e7952b4-2af5-462d-b6ba-68dea2e03fb7	aba656d3-8463-4b8f-8af0-df26216cac7e	d791e68d-db71-4fd1-871e-e7131834af8b
b80c70c1-0083-4c36-8386-f91ade2711ce	46fe43ec-9462-4c5a-a097-c7edea9e40e3	d791e68d-db71-4fd1-871e-e7131834af8b
54ca2e4b-068a-492f-b482-d59580838d05	b61d1295-cf70-46cb-91d2-0f9e0f2dab72	d791e68d-db71-4fd1-871e-e7131834af8b
c15cb14f-c8f3-4d42-8d51-00f47b622a3a	51a03d03-d1b9-4a1b-a70f-12ed3a867b3f	d791e68d-db71-4fd1-871e-e7131834af8b
a619b731-c78b-4719-8565-b98e233babe4	85042245-898d-40c2-8f7d-95adb8825276	d791e68d-db71-4fd1-871e-e7131834af8b
311ce567-e9af-4ff5-bdb0-0474828260d6	f667e4f0-9f43-4db3-ad5f-73ea7e3bf7e1	d791e68d-db71-4fd1-871e-e7131834af8b
12032ced-67a8-414d-91f6-4ed8cdb1cb25	77c37b93-e5ac-469c-9a5f-ddb22c06a8c2	d791e68d-db71-4fd1-871e-e7131834af8b
0f132bc1-fa67-47e6-8544-3afceabb99b6	a4568f95-996e-4902-b4f3-46f20fb6e4fe	d791e68d-db71-4fd1-871e-e7131834af8b
6000b037-ff45-42c1-90f9-7ab575b9d474	c4660ead-7f0a-4299-97c4-44f503a7a4c3	d791e68d-db71-4fd1-871e-e7131834af8b
6c4983c4-f095-4ed3-882a-1a603287530d	7f8eb8a4-156b-437c-b86d-75f888fb8f66	d791e68d-db71-4fd1-871e-e7131834af8b
d8df02ed-2671-4d1b-b23c-c91a4dfdada6	a48066e0-2aee-47f3-b249-3bd5363b9857	d791e68d-db71-4fd1-871e-e7131834af8b
cb7d6fe8-f070-4c05-bc7a-c769a7adc05c	cb696e50-d701-4053-8349-a25af05f9483	d791e68d-db71-4fd1-871e-e7131834af8b
3194b907-044f-40d3-8c65-14ec6e063a4c	b54b128d-77b9-453c-ba14-faadbf24870b	d791e68d-db71-4fd1-871e-e7131834af8b
04ee0eff-fdbe-47a7-ad3d-69d16fea7481	4beca681-9b81-41be-a9c0-694a61ea2ad3	d791e68d-db71-4fd1-871e-e7131834af8b
921ec93c-e4c6-429a-8aed-ef761f44b693	30f98b6b-45b4-4d15-a65b-941c53f70f16	d791e68d-db71-4fd1-871e-e7131834af8b
78d41887-4665-429b-93ef-1feed66d6f24	caf4df5a-ab41-46ee-9635-dcf3a06d9103	d791e68d-db71-4fd1-871e-e7131834af8b
6ffde024-b7b4-41ec-aacd-ba1e52cc9d30	b3e37dee-fabb-4e46-a1da-480af7080290	d791e68d-db71-4fd1-871e-e7131834af8b
8960cf10-9163-4f80-a6b5-483974b49199	47ee3ca1-aa85-4d4c-9604-ae22bad8c628	d791e68d-db71-4fd1-871e-e7131834af8b
ae28e1f4-197d-494c-8445-561b2869d5dc	ab72d4a7-3c11-4d66-8619-a5b6b2ce8634	d791e68d-db71-4fd1-871e-e7131834af8b
de3a6c96-0128-4e8f-9147-830864eb1aad	f5a09d54-7e9e-4047-b8bf-879aa37fb34b	5b829b33-03b9-44a6-a0ad-e0ad78990880
d75ad5f3-b23c-4f15-b79b-b73473de8358	8c0def6e-4d24-491b-8cc5-20475b5df41b	5b829b33-03b9-44a6-a0ad-e0ad78990880
cca7246d-dab5-4494-af97-42d327691fa5	32224c65-2a6b-48a1-87a7-a055be5e5732	5b829b33-03b9-44a6-a0ad-e0ad78990880
28d98c74-1e67-42ea-bb16-89daae95f1d7	4ec82162-1bf3-4f6b-a68b-3424dbf2cc93	5b829b33-03b9-44a6-a0ad-e0ad78990880
bb853116-4217-48b9-be79-0266e29da572	3baeb220-50c3-4a12-b3bd-e24dad019fe2	5b829b33-03b9-44a6-a0ad-e0ad78990880
8c2ac565-4ee4-4645-a1a8-8c0de6489dc1	eb53800f-d26f-4fcc-9d0f-278c0007053d	5b829b33-03b9-44a6-a0ad-e0ad78990880
01d23343-6ad7-494e-8082-9b5510b51a28	f7232158-25ec-4dd8-98f9-b5ae72bfa83d	5b829b33-03b9-44a6-a0ad-e0ad78990880
a6d3af90-7047-4353-ae9b-c530d955d704	128fa9d1-604d-4d0c-a6e0-ade9e1fbc628	5b829b33-03b9-44a6-a0ad-e0ad78990880
bcbe94c3-526c-4787-9218-d15a3be7d32c	fdc8404e-20f7-43d2-976e-97369f8f5c4b	5b829b33-03b9-44a6-a0ad-e0ad78990880
7640319b-d89e-4335-b5a5-a9fdb2ae58ad	525d04cb-ae11-40c9-bd00-4a91468e024b	5b829b33-03b9-44a6-a0ad-e0ad78990880
880420de-6848-47d1-a1c5-67e317aa3f76	cc559cfd-629c-465c-9399-8ebb546d5e0d	5b829b33-03b9-44a6-a0ad-e0ad78990880
4ffa35ae-d688-459f-8fdd-a908567ab8d3	c0105d6c-cdb4-423c-ad9d-3194dbb48100	5b829b33-03b9-44a6-a0ad-e0ad78990880
39ef854b-72c9-4ac8-9a13-c8b2f38b7649	d0bd2dc3-3019-4d1b-a3f7-0a4e83393c87	5b829b33-03b9-44a6-a0ad-e0ad78990880
0e11865b-f317-4420-8579-98ff0e7d5a39	8eaee416-f4f9-413e-84d9-af2a677a2ad0	5b829b33-03b9-44a6-a0ad-e0ad78990880
1e426d21-18b0-42db-88f3-d299ba04c4a5	466d5b85-3cce-4e12-805f-f95984cda6c6	5b829b33-03b9-44a6-a0ad-e0ad78990880
0db6f2a1-9d57-4b1f-9e65-fcdadc81cafe	aba656d3-8463-4b8f-8af0-df26216cac7e	5b829b33-03b9-44a6-a0ad-e0ad78990880
9e9b69f1-b1ad-44c0-9b17-e42aa85d8f8f	46fe43ec-9462-4c5a-a097-c7edea9e40e3	5b829b33-03b9-44a6-a0ad-e0ad78990880
b83306cc-930f-41aa-b38d-c5cb1bff4c17	b61d1295-cf70-46cb-91d2-0f9e0f2dab72	5b829b33-03b9-44a6-a0ad-e0ad78990880
124599a0-9d1e-4a8d-b895-9ce27ddfe5ad	51a03d03-d1b9-4a1b-a70f-12ed3a867b3f	5b829b33-03b9-44a6-a0ad-e0ad78990880
2cbf0347-ede6-4081-9360-526cf5857d71	85042245-898d-40c2-8f7d-95adb8825276	5b829b33-03b9-44a6-a0ad-e0ad78990880
2dd7d7fd-992f-4eff-a3df-77eb26e90575	f667e4f0-9f43-4db3-ad5f-73ea7e3bf7e1	5b829b33-03b9-44a6-a0ad-e0ad78990880
996e43cb-9e1b-4eaa-8697-f83ff41d66d5	77c37b93-e5ac-469c-9a5f-ddb22c06a8c2	5b829b33-03b9-44a6-a0ad-e0ad78990880
d82b6e21-a6e9-43d0-9a19-9b04037ba3ca	a4568f95-996e-4902-b4f3-46f20fb6e4fe	5b829b33-03b9-44a6-a0ad-e0ad78990880
2120a480-ec86-4cf1-bf3b-3974bb27982f	c4660ead-7f0a-4299-97c4-44f503a7a4c3	5b829b33-03b9-44a6-a0ad-e0ad78990880
dda20d76-b776-4378-8686-7e14e6c8b64b	7f8eb8a4-156b-437c-b86d-75f888fb8f66	5b829b33-03b9-44a6-a0ad-e0ad78990880
4193f0d9-1334-4a99-b7b1-ed25dac97e9e	a48066e0-2aee-47f3-b249-3bd5363b9857	5b829b33-03b9-44a6-a0ad-e0ad78990880
e3b7f035-eb9e-41c7-90c3-1b30c2749509	cb696e50-d701-4053-8349-a25af05f9483	5b829b33-03b9-44a6-a0ad-e0ad78990880
6aad353f-31c4-4a0d-a24b-8981007fdf4d	b54b128d-77b9-453c-ba14-faadbf24870b	5b829b33-03b9-44a6-a0ad-e0ad78990880
2560c13f-ad2d-412b-8e13-1dccfd2a55a7	4beca681-9b81-41be-a9c0-694a61ea2ad3	5b829b33-03b9-44a6-a0ad-e0ad78990880
19c9def0-1c4c-4315-89fc-8f9a8b137fec	30f98b6b-45b4-4d15-a65b-941c53f70f16	5b829b33-03b9-44a6-a0ad-e0ad78990880
9e9995bc-b703-48ee-bf80-b06b2e2532e6	caf4df5a-ab41-46ee-9635-dcf3a06d9103	5b829b33-03b9-44a6-a0ad-e0ad78990880
2f8e4885-c5eb-490d-a2d5-c3d49be52a71	b3e37dee-fabb-4e46-a1da-480af7080290	5b829b33-03b9-44a6-a0ad-e0ad78990880
3c9ff9de-a053-4085-b245-4a97cba5cd7b	47ee3ca1-aa85-4d4c-9604-ae22bad8c628	5b829b33-03b9-44a6-a0ad-e0ad78990880
f3d26fb6-b15e-403c-a652-f7aa21f23852	ab72d4a7-3c11-4d66-8619-a5b6b2ce8634	5b829b33-03b9-44a6-a0ad-e0ad78990880
e379dfcd-caf1-4183-9d4f-f06c30d52136	2bd80cd7-64d9-4aab-9615-00519570b6a6	5b829b33-03b9-44a6-a0ad-e0ad78990880
9de0d1c5-dbed-4bef-9d9d-c63790036061	1c975f80-6f14-4015-bf67-ddc61a374bf7	5b829b33-03b9-44a6-a0ad-e0ad78990880
e25fd458-5f59-4b86-af23-d006bd0fe557	3cea171c-ee86-4908-8378-658d848b7017	5b829b33-03b9-44a6-a0ad-e0ad78990880
64012819-6cb7-49ae-9bef-018ca7f0264e	381215a2-8b97-4e3a-8346-1b9233af0cd6	5b829b33-03b9-44a6-a0ad-e0ad78990880
47c08b3a-c664-4ef3-bf30-2d552586b637	3b8ce6b8-f285-451f-a26b-be5c1fe60e4d	5b829b33-03b9-44a6-a0ad-e0ad78990880
c49cf7d3-7dab-41d4-a318-4118e05e87b9	7817ace5-969e-4d59-8138-9ac3e1349bac	5b829b33-03b9-44a6-a0ad-e0ad78990880
60e96752-eb34-4b91-89f9-6c78bd43508c	fe37093f-f583-46f1-863e-68335451404a	5b829b33-03b9-44a6-a0ad-e0ad78990880
dad1bb83-411f-41e8-9db1-d41b6f4e72ca	ab9e2d12-c784-4fa1-a2bf-d44084ba6d46	5b829b33-03b9-44a6-a0ad-e0ad78990880
4b363407-97a5-4364-bbbb-44e7f2999ad4	6dfdcd0f-1935-40f6-9a86-d1d368000b5f	5b829b33-03b9-44a6-a0ad-e0ad78990880
5e13cdee-517e-4823-b83e-d5a15a5c3af3	9530847b-d05b-4d32-a493-964c941260d6	5b829b33-03b9-44a6-a0ad-e0ad78990880
43820154-11f7-4549-acc7-2a32209d1115	c1f97439-e8e2-4c45-8e08-62999b5a267b	5b829b33-03b9-44a6-a0ad-e0ad78990880
ee2162ca-9db0-41bd-b1fc-763cc52e61b2	7251bc95-df2f-4849-a7a8-4295bc68eab3	5b829b33-03b9-44a6-a0ad-e0ad78990880
7b049500-e718-41f5-849f-69a2498bc321	474ed3b9-8020-4505-9a45-5fa54d61de6d	5b829b33-03b9-44a6-a0ad-e0ad78990880
58da7be0-7f5f-4dfd-bdb6-59f6f386a522	542a25ef-4ba1-48b1-a24f-98d84a25b282	5b829b33-03b9-44a6-a0ad-e0ad78990880
048a622f-17c6-42ad-becc-5253fceafd44	5bd364de-8abe-4b7a-b56a-3c824011e2df	5b829b33-03b9-44a6-a0ad-e0ad78990880
e7dfa68d-5918-4c09-bf42-f7973c5e448a	e9a30c1a-f9c3-46c5-b4e5-cb7130a4525f	5b829b33-03b9-44a6-a0ad-e0ad78990880
f2abe2a5-d0f1-4bd0-80b6-6636fa572d6d	ac3e03a2-a1cb-4683-aad4-ba5f12098604	5b829b33-03b9-44a6-a0ad-e0ad78990880
dafafe7a-259d-4108-b482-bd073b5b6a55	aded7415-569f-4a65-bc47-85c9489470b0	5b829b33-03b9-44a6-a0ad-e0ad78990880
6444f136-9c3e-4e56-960c-5910abf93238	69bac389-1439-4fb3-8ed5-26566184e633	5b829b33-03b9-44a6-a0ad-e0ad78990880
e9fe48b9-ea3d-4e82-8c3f-5cf70ee4666c	1ac0dcb1-b239-4cdf-ba3e-1aca118a4d74	5b829b33-03b9-44a6-a0ad-e0ad78990880
163c6cb3-2498-4511-b818-136a95f11195	056ddcdb-80aa-46fc-8bd4-93cbb13354ac	5b829b33-03b9-44a6-a0ad-e0ad78990880
0f4d435d-f666-4fa8-9364-563c6fcb1b54	76b16a90-0e58-4e4c-8339-01169b53a1ac	5b829b33-03b9-44a6-a0ad-e0ad78990880
4cac0ea4-1fa2-4f05-95cd-f879a7113b5e	447216c4-b031-4fb6-a939-9f281698a854	5b829b33-03b9-44a6-a0ad-e0ad78990880
ac2228e4-88e0-40fd-96d4-1f0ff9c5239d	e7110938-8631-4126-918a-502ad55afa80	5b829b33-03b9-44a6-a0ad-e0ad78990880
c6c0c06f-e736-4053-a1bd-e3479646bf84	b5a9e3d0-7a83-4ea3-bc74-d7c044ef32cc	5b829b33-03b9-44a6-a0ad-e0ad78990880
2d78f272-9472-4fbf-8abe-2c0f8f4a49d9	8eee3025-78bc-408e-adcc-db9679c587a2	5b829b33-03b9-44a6-a0ad-e0ad78990880
8143467b-afa3-4c17-b222-d01aa5a7420d	c4780bdd-8adf-4939-96f1-0cb278ddfa8b	5b829b33-03b9-44a6-a0ad-e0ad78990880
73ef9d9e-7dbd-4804-8e7a-ccb8b8af3269	096746c0-76b9-4cd5-9a02-9fd896ba713f	5b829b33-03b9-44a6-a0ad-e0ad78990880
778685ec-328a-4f7a-92af-197c4c869a0a	f33e88c4-c801-4b23-9dd2-574c051ecfb8	5b829b33-03b9-44a6-a0ad-e0ad78990880
6ab36c1a-9d75-4310-af91-6261e913d0f8	fb500488-527b-4429-9c12-8ad593d2702e	5b829b33-03b9-44a6-a0ad-e0ad78990880
77418ebd-7162-4a01-804b-146895ce2b79	0254d939-cab1-45df-b4ab-97707d8bf31a	5b829b33-03b9-44a6-a0ad-e0ad78990880
048d574a-d34b-4869-9b6d-376b53347c00	9ded29ea-187e-4704-9257-ee4363ac84e6	5b829b33-03b9-44a6-a0ad-e0ad78990880
485d797f-5fd7-421f-a151-9ba8543e0d23	477cf0ba-e9c5-42e1-9dc3-b3a156ce15ae	5b829b33-03b9-44a6-a0ad-e0ad78990880
fc7d9a23-a0c2-432f-9885-8fe9988b71a5	e41badb8-52b6-4c73-9493-9d6ad16da923	5b829b33-03b9-44a6-a0ad-e0ad78990880
\.


--
-- Data for Name: roles; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.roles (id, created_at, updated_at, name, is_system_default, organization_id) FROM stdin;
d791e68d-db71-4fd1-871e-e7131834af8b	2026-08-29 03:07:04.144563+00	2026-08-29 03:07:04.144563+00	Owner	t	5ba927f8-b04b-477d-ad04-ed6546312bec
5b829b33-03b9-44a6-a0ad-e0ad78990880	2026-08-29 03:07:41.823247+00	2026-08-29 03:07:41.823247+00	Owner	t	872ee9ee-c6fc-434d-b697-b7cd92e1e43b
2ae57b74-409a-414d-81de-cc5da61de23e	2026-08-29 03:08:33.977028+00	2026-08-29 03:08:33.977028+00	Manager	t	872ee9ee-c6fc-434d-b697-b7cd92e1e43b
\.


--
-- Data for Name: sales_deliveries; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.sales_deliveries (id, created_at, updated_at, delivery_number, delivery_date, delivery_notes, delivered_by_id, organization_id, sale_id, warehouse_id) FROM stdin;
\.


--
-- Data for Name: sales_delivery_items; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.sales_delivery_items (id, created_at, updated_at, quantity_delivered, delivery_id, organization_id, sales_item_id) FROM stdin;
\.


--
-- Data for Name: sales_documents; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.sales_documents (id, created_at, updated_at, document_type, file, notes, organization_id, sale_id, uploaded_by_id, sales_return_id) FROM stdin;
\.


--
-- Data for Name: sales_items; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.sales_items (id, created_at, updated_at, unit, quantity_ordered, rate, discount, tax, line_total, delivered_quantity, returned_quantity, item_id, organization_id, sale_id) FROM stdin;
\.


--
-- Data for Name: sales_orders; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.sales_orders (id, created_at, updated_at, sale_number, sale_date, status, payment_status, payment_terms, due_date, subtotal, discount, tax, transport_charges, other_charges, grand_total, amount_paid, amount_due, notes, internal_remarks, confirmed_at, cancelled_at, cancel_reason, cancelled_by_id, confirmed_by_id, created_by_id, customer_id, organization_id, warehouse_id, walk_in_customer_name, walk_in_customer_phone) FROM stdin;
\.


--
-- Data for Name: sales_payments; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.sales_payments (id, created_at, updated_at, amount, payment_method, payment_date, reference_number, notes, is_cancelled, cancelled_at, cancel_reason, cancelled_by_id, organization_id, recorded_by_id, sale_id, is_refund, related_return_id) FROM stdin;
\.


--
-- Data for Name: sales_return_items; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.sales_return_items (id, created_at, updated_at, quantity_returned, condition, notes, item_id, organization_id, sales_item_id, sales_return_id) FROM stdin;
\.


--
-- Data for Name: sales_returns; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.sales_returns (id, created_at, updated_at, return_number, return_date, reason, condition, status, notes, approved_at, processed_at, cancelled_at, cancel_reason, approved_by_id, cancelled_by_id, created_by_id, customer_id, organization_id, processed_by_id, sale_id, deduction_amount, deduction_notes) FROM stdin;
\.


--
-- Data for Name: settings; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.settings (id, created_at, updated_at, key, value, organization_id) FROM stdin;
\.


--
-- Data for Name: suppliers_materialcategory; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.suppliers_materialcategory (id, created_at, updated_at, name, code, description, is_active, organization_id, parent_id) FROM stdin;
\.


--
-- Data for Name: suppliers_supplier; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.suppliers_supplier (id, created_at, updated_at, is_deleted, deleted_at, supplier_code, company_name, contact_person, mobile_primary, mobile_whatsapp, email, ntn_number, cnic, business_type, status, blocked_reason, blocked_at, rating, preferred_material_grade, credit_limit, opening_balance, current_balance, payment_terms_days, preferred_payment_method, bank_name, bank_account_no, iban, preferred_currency, is_tax_deductible, tax_rate, transport_charge_policy, default_transporter, vehicle_number, weighbridge_preference, avg_moisture_deduction, quality_notes, contract_type, license_number, country, province, city, postal_code, full_address, pickup_location, internal_notes, remarks, blocked_by_id, created_by_id, deleted_by_id, organization_id, category_id, is_walk_in) FROM stdin;
\.


--
-- Data for Name: suppliers_suppliercategory; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.suppliers_suppliercategory (id, created_at, updated_at, name, code, description, is_active, organization_id) FROM stdin;
\.


--
-- Data for Name: suppliers_supplierdocument; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.suppliers_supplierdocument (id, created_at, updated_at, document_type, file, expiry_date, verified_at, notes, organization_id, supplier_id, verified_by_id) FROM stdin;
\.


--
-- Data for Name: suppliers_suppliermaterial; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.suppliers_suppliermaterial (id, created_at, updated_at, is_primary, estimated_monthly_volume, quality_grade, material_id, organization_id, supplier_id) FROM stdin;
\.


--
-- Data for Name: token_blacklist_blacklistedtoken; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.token_blacklist_blacklistedtoken (id, blacklisted_at, token_id) FROM stdin;
\.


--
-- Data for Name: token_blacklist_outstandingtoken; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.token_blacklist_outstandingtoken (id, token, created_at, expires_at, user_id, jti) FROM stdin;
1	eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJ0b2tlbl90eXBlIjoicmVmcmVzaCIsImV4cCI6MTc4ODU4MzQzNywiaWF0IjoxNzg3OTc4NjM3LCJqdGkiOiI1YTIzMjk1Y2QxMWM0YmU3OGYwYjQxMDkzMTk5OTQ2NyIsInVzZXJfaWQiOiJkMDUwODI0MS1mMGM3LTQzMjItYjI1MS03NGU4ZDg3YjJlNDQifQ.XOEwos9I0PO5VnPeX5twK7BTisq-yO0A6dODNcVD9Ts	2026-08-29 04:43:57.389978+00	2026-09-05 04:43:57+00	d0508241-f0c7-4322-b251-74e8d87b2e44	5a23295cd11c4be78f0b410931999467
\.


--
-- Data for Name: two_factor_auth; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.two_factor_auth (id, created_at, updated_at, is_enabled, preferred_method, totp_secret, enabled_at, user_id) FROM stdin;
\.


--
-- Data for Name: two_factor_backup_codes; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.two_factor_backup_codes (id, code_hash, created_at, used_at, user_id) FROM stdin;
\.


--
-- Data for Name: two_factor_otps; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.two_factor_otps (id, created_at, updated_at, purpose, code_hash, expires_at, used_at, attempts, user_id) FROM stdin;
\.


--
-- Data for Name: two_factor_trusted_devices; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.two_factor_trusted_devices (id, token_hash, label, created_at, last_used_at, expires_at, user_id) FROM stdin;
\.


--
-- Data for Name: user_roles; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.user_roles (id, assigned_at, role_id, user_id) FROM stdin;
\.


--
-- Data for Name: user_sessions; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.user_sessions (id, refresh_token_jti, user_agent, device_label, ip_address, created_at, last_seen_at, revoked_at, user_id) FROM stdin;
5c8b0185-f3eb-496c-a887-b06e97cbc632	5a23295cd11c4be78f0b410931999467	Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/151.0.0.0 Safari/537.36	Chrome on Windows 10/11	127.0.0.1	2026-08-29 04:43:57.740017+00	2026-08-29 04:43:57.740017+00	\N	d0508241-f0c7-4322-b251-74e8d87b2e44
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.users (password, last_login, id, created_at, updated_at, full_name, phone, email, is_active, is_staff, is_superuser, last_login_at, organization_id, avatar) FROM stdin;
pbkdf2_sha256$720000$upTHIFbOMkCbZrGoylINNv$npa7X+2dJ3kFb4l6dgfxqXOr/2dVjDVA04xeefr+Rjs=	\N	d0508241-f0c7-4322-b251-74e8d87b2e44	2026-08-29 04:43:05.459535+00	2026-08-29 04:45:13.566834+00	Muhammad Talha	03159079530	talha123221@outlook.com	t	t	t	2026-08-29 04:43:57.554779+00	872ee9ee-c6fc-434d-b697-b7cd92e1e43b	
\.


--
-- Data for Name: warehouses; Type: TABLE DATA; Schema: public; Owner: postgres
--

COPY public.warehouses (id, created_at, updated_at, name, address, is_main, is_active, organization_id) FROM stdin;
066b16d7-24d9-4d09-a1df-e27e9579e22f	2026-08-29 03:07:03.530085+00	2026-08-29 03:07:03.530085+00	Main Warehouse		t	t	5ba927f8-b04b-477d-ad04-ed6546312bec
e0decd39-23f0-45eb-be64-538f5b5abd59	2026-08-29 03:07:41.011741+00	2026-08-29 03:07:41.011741+00	Main Warehouse		t	t	872ee9ee-c6fc-434d-b697-b7cd92e1e43b
\.


--
-- Data for Name: schema_migrations; Type: TABLE DATA; Schema: realtime; Owner: supabase_admin
--

COPY realtime.schema_migrations (version, inserted_at) FROM stdin;
20211116024918	2026-08-28 22:06:00
20211116045059	2026-08-28 22:06:00
20211116050929	2026-08-28 22:06:00
20211116051442	2026-08-28 22:06:00
20211116212300	2026-08-28 22:06:00
20211116213355	2026-08-28 22:06:00
20211116213934	2026-08-28 22:06:00
20211116214523	2026-08-28 22:06:00
20211122062447	2026-08-28 22:06:00
20211124070109	2026-08-28 22:06:00
20211202204204	2026-08-28 22:06:00
20211202204605	2026-08-28 22:06:00
20211210212804	2026-08-28 22:06:00
20211228014915	2026-08-28 22:06:00
20220107221237	2026-08-28 22:06:00
20220228202821	2026-08-28 22:06:00
20220312004840	2026-08-28 22:06:00
20220603231003	2026-08-28 22:06:00
20220603232444	2026-08-28 22:06:00
20220615214548	2026-08-28 22:06:00
20220712093339	2026-08-28 22:06:00
20220908172859	2026-08-28 22:06:00
20220916233421	2026-08-28 22:06:00
20230119133233	2026-08-28 22:06:00
20230128025114	2026-08-28 22:06:00
20230128025212	2026-08-28 22:06:00
20230227211149	2026-08-28 22:06:00
20230228184745	2026-08-28 22:06:00
20230308225145	2026-08-28 22:06:00
20230328144023	2026-08-28 22:06:00
20231018144023	2026-08-28 22:06:00
20231204144023	2026-08-28 22:06:00
20231204144024	2026-08-28 22:06:00
20231204144025	2026-08-28 22:06:00
20240108234812	2026-08-28 22:06:00
20240109165339	2026-08-28 22:06:00
20240227174441	2026-08-28 22:06:00
20240311171622	2026-08-28 22:06:00
20240321100241	2026-08-28 22:06:00
20240401105812	2026-08-28 22:06:00
20240418121054	2026-08-28 22:06:00
20240523004032	2026-08-28 22:06:00
20240618124746	2026-08-28 22:06:00
20240801235015	2026-08-28 22:06:00
20240805133720	2026-08-28 22:06:00
20240827160934	2026-08-28 22:06:00
20240919163303	2026-08-28 22:06:00
20240919163305	2026-08-28 22:06:00
20241019105805	2026-08-28 22:06:00
20241030150047	2026-08-28 22:06:00
20241108114728	2026-08-28 22:06:00
20241121104152	2026-08-28 22:06:00
20241130184212	2026-08-28 22:06:00
20241220035512	2026-08-28 22:06:00
20241220123912	2026-08-28 22:06:00
20241224161212	2026-08-28 22:06:00
20250107150512	2026-08-28 22:06:00
20250110162412	2026-08-28 22:06:00
20250123174212	2026-08-28 22:06:00
20250128220012	2026-08-28 22:06:00
20250506224012	2026-08-28 22:06:00
20250523164012	2026-08-28 22:06:00
20250714121412	2026-08-28 22:06:00
20250905041441	2026-08-28 22:06:00
20251103001201	2026-08-28 22:06:00
20251120212548	2026-08-28 22:06:00
20251120215549	2026-08-28 22:06:00
20260218120000	2026-08-28 22:06:00
20260326120000	2026-08-28 22:06:00
20260514120000	2026-08-28 22:06:00
20260527120000	2026-08-28 22:06:00
20260528120000	2026-08-28 22:06:00
20260603120000	2026-08-28 22:06:00
20260605120000	2026-08-28 22:06:00
20260606110000	2026-08-28 22:06:00
20260616120000	2026-08-28 22:06:00
20260624120000	2026-08-28 22:06:00
20260626120000	2026-08-28 22:06:00
20260706120000	2026-08-28 22:06:00
20260707120000	2026-08-28 22:06:00
20260709120000	2026-08-28 22:06:00
\.


--
-- Data for Name: subscription; Type: TABLE DATA; Schema: realtime; Owner: supabase_realtime_admin
--

COPY realtime.subscription (id, subscription_id, entity, filters, claims, created_at, action_filter, selected_columns) FROM stdin;
\.


--
-- Data for Name: buckets; Type: TABLE DATA; Schema: storage; Owner: supabase_storage_admin
--

COPY storage.buckets (id, name, owner, created_at, updated_at, public, avif_autodetection, file_size_limit, allowed_mime_types, owner_id, type, versioning_status) FROM stdin;
\.


--
-- Data for Name: buckets_analytics; Type: TABLE DATA; Schema: storage; Owner: supabase_storage_admin
--

COPY storage.buckets_analytics (name, type, format, created_at, updated_at, id, deleted_at) FROM stdin;
\.


--
-- Data for Name: buckets_vectors; Type: TABLE DATA; Schema: storage; Owner: supabase_storage_admin
--

COPY storage.buckets_vectors (id, type, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: migrations; Type: TABLE DATA; Schema: storage; Owner: supabase_storage_admin
--

COPY storage.migrations (id, name, hash, executed_at) FROM stdin;
0	create-migrations-table	e18db593bcde2aca2a408c4d1100f6abba2195df	2026-08-28 22:06:15.363295
1	initialmigration	6ab16121fbaa08bbd11b712d05f358f9b555d777	2026-08-28 22:06:15.372797
2	storage-schema	f6a1fa2c93cbcd16d4e487b362e45fca157a8dbd	2026-08-28 22:06:15.378664
3	pathtoken-column	2cb1b0004b817b29d5b0a971af16bafeede4b70d	2026-08-28 22:06:15.392872
4	add-migrations-rls	427c5b63fe1c5937495d9c635c263ee7a5905058	2026-08-28 22:06:15.406934
5	add-size-functions	79e081a1455b63666c1294a440f8ad4b1e6a7f84	2026-08-28 22:06:15.41285
6	change-column-name-in-get-size	ded78e2f1b5d7e616117897e6443a925965b30d2	2026-08-28 22:06:15.418995
7	add-rls-to-buckets	e7e7f86adbc51049f341dfe8d30256c1abca17aa	2026-08-28 22:06:15.424924
8	add-public-to-buckets	fd670db39ed65f9d08b01db09d6202503ca2bab3	2026-08-28 22:06:15.430354
9	fix-search-function	af597a1b590c70519b464a4ab3be54490712796b	2026-08-28 22:06:15.436254
10	search-files-search-function	b595f05e92f7e91211af1bbfe9c6a13bb3391e16	2026-08-28 22:06:15.441933
11	add-trigger-to-auto-update-updated_at-column	7425bdb14366d1739fa8a18c83100636d74dcaa2	2026-08-28 22:06:15.44855
12	add-automatic-avif-detection-flag	8e92e1266eb29518b6a4c5313ab8f29dd0d08df9	2026-08-28 22:06:15.454915
13	add-bucket-custom-limits	cce962054138135cd9a8c4bcd531598684b25e7d	2026-08-28 22:06:15.461098
14	use-bytes-for-max-size	941c41b346f9802b411f06f30e972ad4744dad27	2026-08-28 22:06:15.468073
15	add-can-insert-object-function	934146bc38ead475f4ef4b555c524ee5d66799e5	2026-08-28 22:06:15.494666
16	add-version	76debf38d3fd07dcfc747ca49096457d95b1221b	2026-08-28 22:06:15.500999
17	drop-owner-foreign-key	f1cbb288f1b7a4c1eb8c38504b80ae2a0153d101	2026-08-28 22:06:15.506834
18	add_owner_id_column_deprecate_owner	e7a511b379110b08e2f214be852c35414749fe66	2026-08-28 22:06:15.516377
19	alter-default-value-objects-id	02e5e22a78626187e00d173dc45f58fa66a4f043	2026-08-28 22:06:15.5237
20	list-objects-with-delimiter	cd694ae708e51ba82bf012bba00caf4f3b6393b7	2026-08-28 22:06:15.529681
21	s3-multipart-uploads	8c804d4a566c40cd1e4cc5b3725a664a9303657f	2026-08-28 22:06:15.536839
22	s3-multipart-uploads-big-ints	9737dc258d2397953c9953d9b86920b8be0cdb73	2026-08-28 22:06:15.54991
23	optimize-search-function	9d7e604cddc4b56a5422dc68c9313f4a1b6f132c	2026-08-28 22:06:15.561441
24	operation-function	8312e37c2bf9e76bbe841aa5fda889206d2bf8aa	2026-08-28 22:06:15.566952
25	custom-metadata	d974c6057c3db1c1f847afa0e291e6165693b990	2026-08-28 22:06:15.572955
26	objects-prefixes	215cabcb7f78121892a5a2037a09fedf9a1ae322	2026-08-28 22:06:15.578639
27	search-v2	859ba38092ac96eb3964d83bf53ccc0b141663a6	2026-08-28 22:06:15.584085
28	object-bucket-name-sorting	c73a2b5b5d4041e39705814fd3a1b95502d38ce4	2026-08-28 22:06:15.590111
29	create-prefixes	ad2c1207f76703d11a9f9007f821620017a66c21	2026-08-28 22:06:15.595202
30	update-object-levels	2be814ff05c8252fdfdc7cfb4b7f5c7e17f0bed6	2026-08-28 22:06:15.600423
31	objects-level-index	b40367c14c3440ec75f19bbce2d71e914ddd3da0	2026-08-28 22:06:15.605318
32	backward-compatible-index-on-objects	e0c37182b0f7aee3efd823298fb3c76f1042c0f7	2026-08-28 22:06:15.610612
33	backward-compatible-index-on-prefixes	b480e99ed951e0900f033ec4eb34b5bdcb4e3d49	2026-08-28 22:06:15.615586
34	optimize-search-function-v1	ca80a3dc7bfef894df17108785ce29a7fc8ee456	2026-08-28 22:06:15.620609
35	add-insert-trigger-prefixes	458fe0ffd07ec53f5e3ce9df51bfdf4861929ccc	2026-08-28 22:06:15.625943
36	optimise-existing-functions	6ae5fca6af5c55abe95369cd4f93985d1814ca8f	2026-08-28 22:06:15.631483
37	add-bucket-name-length-trigger	3944135b4e3e8b22d6d4cbb568fe3b0b51df15c1	2026-08-28 22:06:15.637659
38	iceberg-catalog-flag-on-buckets	02716b81ceec9705aed84aa1501657095b32e5c5	2026-08-28 22:06:15.643695
39	add-search-v2-sort-support	6706c5f2928846abee18461279799ad12b279b78	2026-08-28 22:06:15.65373
40	fix-prefix-race-conditions-optimized	7ad69982ae2d372b21f48fc4829ae9752c518f6b	2026-08-28 22:06:15.659593
41	add-object-level-update-trigger	07fcf1a22165849b7a029deed059ffcde08d1ae0	2026-08-28 22:06:15.665749
42	rollback-prefix-triggers	771479077764adc09e2ea2043eb627503c034cd4	2026-08-28 22:06:15.671869
43	fix-object-level	84b35d6caca9d937478ad8a797491f38b8c2979f	2026-08-28 22:06:15.67752
44	vector-bucket-type	99c20c0ffd52bb1ff1f32fb992f3b351e3ef8fb3	2026-08-28 22:06:15.682661
45	vector-buckets	049e27196d77a7cb76497a85afae669d8b230953	2026-08-28 22:06:15.690246
46	buckets-objects-grants	fedeb96d60fefd8e02ab3ded9fbde05632f84aed	2026-08-28 22:06:15.701134
47	iceberg-table-metadata	649df56855c24d8b36dd4cc1aeb8251aa9ad42c2	2026-08-28 22:06:15.706903
48	iceberg-catalog-ids	e0e8b460c609b9999ccd0df9ad14294613eed939	2026-08-28 22:06:15.712514
49	buckets-objects-grants-postgres	072b1195d0d5a2f888af6b2302a1938dd94b8b3d	2026-08-28 22:06:15.730173
50	search-v2-optimised	6323ac4f850aa14e7387eb32102869578b5bd478	2026-08-28 22:06:15.736238
51	index-backward-compatible-search	2ee395d433f76e38bcd3856debaf6e0e5b674011	2026-08-28 22:06:15.773459
52	drop-not-used-indexes-and-functions	5cc44c8696749ac11dd0dc37f2a3802075f3a171	2026-08-28 22:06:15.775692
53	drop-index-lower-name	d0cb18777d9e2a98ebe0bc5cc7a42e57ebe41854	2026-08-28 22:06:15.787646
54	drop-index-object-level	6289e048b1472da17c31a7eba1ded625a6457e67	2026-08-28 22:06:15.791177
55	prevent-direct-deletes	262a4798d5e0f2e7c8970232e03ce8be695d5819	2026-08-28 22:06:15.793464
56	fix-optimized-search-function	b823ed1e418101032fa01374edc9a436e54e3ed4	2026-08-28 22:06:15.799495
57	s3-multipart-uploads-metadata	f127886e00d1b374fadbc7c6b31e09336aad5287	2026-08-28 22:06:15.805999
58	operation-ergonomics	00ca5d483b3fe0d522133d9002ccc5df98365120	2026-08-28 22:06:15.811277
59	drop-unused-functions	38456f13e39691c2bbb4b5151d0d1cdbabd4a8c4	2026-08-28 22:06:15.817149
60	optimize-existing-functions-again	db35e1c91a9201e59f4fef8d972c2f277d68b157	2026-08-28 22:06:15.82276
61	mark-filename-immutable	fe0096517ae9d60aaec1d110172ba9036dc66bb7	2026-08-28 22:06:15.828483
62	object-versioning-core	0b855f00ff3be0bfca91efee02a9858912491a9a	2026-08-28 22:06:15.83362
63	fix-search-name-relative-to-prefix	c7485e417624f795ce8bb2da21927f48e088904d	2026-08-28 22:06:15.843219
64	fix-search-by-timestamp-sqli	0af424ecd388a39bb1645184b222185a12149675	2026-08-28 22:06:15.849768
\.


--
-- Data for Name: objects; Type: TABLE DATA; Schema: storage; Owner: supabase_storage_admin
--

COPY storage.objects (id, bucket_id, name, owner, created_at, updated_at, last_accessed_at, metadata, version, owner_id, user_metadata, archived_at, is_delete_marker, is_versioned) FROM stdin;
\.


--
-- Data for Name: s3_multipart_uploads; Type: TABLE DATA; Schema: storage; Owner: supabase_storage_admin
--

COPY storage.s3_multipart_uploads (id, in_progress_size, upload_signature, bucket_id, key, version, owner_id, created_at, user_metadata, metadata) FROM stdin;
\.


--
-- Data for Name: s3_multipart_uploads_parts; Type: TABLE DATA; Schema: storage; Owner: supabase_storage_admin
--

COPY storage.s3_multipart_uploads_parts (id, upload_id, size, part_number, bucket_id, key, etag, owner_id, version, created_at) FROM stdin;
\.


--
-- Data for Name: vector_indexes; Type: TABLE DATA; Schema: storage; Owner: supabase_storage_admin
--

COPY storage.vector_indexes (id, name, bucket_id, data_type, dimension, distance_metric, metadata_configuration, created_at, updated_at) FROM stdin;
\.


--
-- Data for Name: secrets; Type: TABLE DATA; Schema: vault; Owner: supabase_admin
--

COPY vault.secrets (id, name, description, secret, key_id, nonce, created_at, updated_at) FROM stdin;
\.


--
-- Name: refresh_tokens_id_seq; Type: SEQUENCE SET; Schema: auth; Owner: supabase_auth_admin
--

SELECT pg_catalog.setval('auth.refresh_tokens_id_seq', 1, false);


--
-- Name: auth_group_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.auth_group_id_seq', 1, false);


--
-- Name: auth_group_permissions_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.auth_group_permissions_id_seq', 1, false);


--
-- Name: auth_permission_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.auth_permission_id_seq', 256, true);


--
-- Name: django_admin_log_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.django_admin_log_id_seq', 1, false);


--
-- Name: django_content_type_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.django_content_type_id_seq', 64, true);


--
-- Name: django_migrations_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.django_migrations_id_seq', 93, true);


--
-- Name: token_blacklist_blacklistedtoken_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.token_blacklist_blacklistedtoken_id_seq', 1, false);


--
-- Name: token_blacklist_outstandingtoken_id_seq; Type: SEQUENCE SET; Schema: public; Owner: postgres
--

SELECT pg_catalog.setval('public.token_blacklist_outstandingtoken_id_seq', 1, true);


--
-- Name: subscription_id_seq; Type: SEQUENCE SET; Schema: realtime; Owner: supabase_realtime_admin
--

SELECT pg_catalog.setval('realtime.subscription_id_seq', 1, false);


--
-- Name: mfa_amr_claims amr_id_pk; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.mfa_amr_claims
    ADD CONSTRAINT amr_id_pk PRIMARY KEY (id);


--
-- Name: audit_log_entries audit_log_entries_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.audit_log_entries
    ADD CONSTRAINT audit_log_entries_pkey PRIMARY KEY (id);


--
-- Name: custom_oauth_providers custom_oauth_providers_identifier_key; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.custom_oauth_providers
    ADD CONSTRAINT custom_oauth_providers_identifier_key UNIQUE (identifier);


--
-- Name: custom_oauth_providers custom_oauth_providers_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.custom_oauth_providers
    ADD CONSTRAINT custom_oauth_providers_pkey PRIMARY KEY (id);


--
-- Name: flow_state flow_state_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.flow_state
    ADD CONSTRAINT flow_state_pkey PRIMARY KEY (id);


--
-- Name: identities identities_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.identities
    ADD CONSTRAINT identities_pkey PRIMARY KEY (id);


--
-- Name: identities identities_provider_id_provider_unique; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.identities
    ADD CONSTRAINT identities_provider_id_provider_unique UNIQUE (provider_id, provider);


--
-- Name: instances instances_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.instances
    ADD CONSTRAINT instances_pkey PRIMARY KEY (id);


--
-- Name: mfa_amr_claims mfa_amr_claims_session_id_authentication_method_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.mfa_amr_claims
    ADD CONSTRAINT mfa_amr_claims_session_id_authentication_method_pkey UNIQUE (session_id, authentication_method);


--
-- Name: mfa_challenges mfa_challenges_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.mfa_challenges
    ADD CONSTRAINT mfa_challenges_pkey PRIMARY KEY (id);


--
-- Name: mfa_factors mfa_factors_last_challenged_at_key; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.mfa_factors
    ADD CONSTRAINT mfa_factors_last_challenged_at_key UNIQUE (last_challenged_at);


--
-- Name: mfa_factors mfa_factors_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.mfa_factors
    ADD CONSTRAINT mfa_factors_pkey PRIMARY KEY (id);


--
-- Name: oauth_authorizations oauth_authorizations_authorization_code_key; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_authorizations
    ADD CONSTRAINT oauth_authorizations_authorization_code_key UNIQUE (authorization_code);


--
-- Name: oauth_authorizations oauth_authorizations_authorization_id_key; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_authorizations
    ADD CONSTRAINT oauth_authorizations_authorization_id_key UNIQUE (authorization_id);


--
-- Name: oauth_authorizations oauth_authorizations_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_authorizations
    ADD CONSTRAINT oauth_authorizations_pkey PRIMARY KEY (id);


--
-- Name: oauth_client_states oauth_client_states_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_client_states
    ADD CONSTRAINT oauth_client_states_pkey PRIMARY KEY (id);


--
-- Name: oauth_clients oauth_clients_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_clients
    ADD CONSTRAINT oauth_clients_pkey PRIMARY KEY (id);


--
-- Name: oauth_consents oauth_consents_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_consents
    ADD CONSTRAINT oauth_consents_pkey PRIMARY KEY (id);


--
-- Name: oauth_consents oauth_consents_user_client_unique; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_consents
    ADD CONSTRAINT oauth_consents_user_client_unique UNIQUE (user_id, client_id);


--
-- Name: one_time_tokens one_time_tokens_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.one_time_tokens
    ADD CONSTRAINT one_time_tokens_pkey PRIMARY KEY (id);


--
-- Name: refresh_tokens refresh_tokens_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.refresh_tokens
    ADD CONSTRAINT refresh_tokens_pkey PRIMARY KEY (id);


--
-- Name: refresh_tokens refresh_tokens_token_unique; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.refresh_tokens
    ADD CONSTRAINT refresh_tokens_token_unique UNIQUE (token);


--
-- Name: saml_providers saml_providers_entity_id_key; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.saml_providers
    ADD CONSTRAINT saml_providers_entity_id_key UNIQUE (entity_id);


--
-- Name: saml_providers saml_providers_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.saml_providers
    ADD CONSTRAINT saml_providers_pkey PRIMARY KEY (id);


--
-- Name: saml_relay_states saml_relay_states_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.saml_relay_states
    ADD CONSTRAINT saml_relay_states_pkey PRIMARY KEY (id);


--
-- Name: schema_migrations schema_migrations_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.schema_migrations
    ADD CONSTRAINT schema_migrations_pkey PRIMARY KEY (version);


--
-- Name: sessions sessions_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.sessions
    ADD CONSTRAINT sessions_pkey PRIMARY KEY (id);


--
-- Name: sso_domains sso_domains_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.sso_domains
    ADD CONSTRAINT sso_domains_pkey PRIMARY KEY (id);


--
-- Name: sso_providers sso_providers_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.sso_providers
    ADD CONSTRAINT sso_providers_pkey PRIMARY KEY (id);


--
-- Name: users users_phone_key; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.users
    ADD CONSTRAINT users_phone_key UNIQUE (phone);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: webauthn_challenges webauthn_challenges_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.webauthn_challenges
    ADD CONSTRAINT webauthn_challenges_pkey PRIMARY KEY (id);


--
-- Name: webauthn_credentials webauthn_credentials_pkey; Type: CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.webauthn_credentials
    ADD CONSTRAINT webauthn_credentials_pkey PRIMARY KEY (id);


--
-- Name: audit_logs audit_logs_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_pkey PRIMARY KEY (id);


--
-- Name: auth_group auth_group_name_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group
    ADD CONSTRAINT auth_group_name_key UNIQUE (name);


--
-- Name: auth_group_permissions auth_group_permissions_group_id_permission_id_0cd325b0_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_group_id_permission_id_0cd325b0_uniq UNIQUE (group_id, permission_id);


--
-- Name: auth_group_permissions auth_group_permissions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_pkey PRIMARY KEY (id);


--
-- Name: auth_group auth_group_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group
    ADD CONSTRAINT auth_group_pkey PRIMARY KEY (id);


--
-- Name: auth_permission auth_permission_content_type_id_codename_01ab375a_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_content_type_id_codename_01ab375a_uniq UNIQUE (content_type_id, codename);


--
-- Name: auth_permission auth_permission_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_pkey PRIMARY KEY (id);


--
-- Name: customers customers_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_pkey PRIMARY KEY (id);


--
-- Name: django_admin_log django_admin_log_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_pkey PRIMARY KEY (id);


--
-- Name: django_content_type django_content_type_app_label_model_76bd3d3b_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_content_type
    ADD CONSTRAINT django_content_type_app_label_model_76bd3d3b_uniq UNIQUE (app_label, model);


--
-- Name: django_content_type django_content_type_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_content_type
    ADD CONSTRAINT django_content_type_pkey PRIMARY KEY (id);


--
-- Name: django_migrations django_migrations_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_migrations
    ADD CONSTRAINT django_migrations_pkey PRIMARY KEY (id);


--
-- Name: django_session django_session_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_session
    ADD CONSTRAINT django_session_pkey PRIMARY KEY (session_key);


--
-- Name: drafts drafts_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.drafts
    ADD CONSTRAINT drafts_pkey PRIMARY KEY (id);


--
-- Name: employee_advances employee_advances_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_advances
    ADD CONSTRAINT employee_advances_pkey PRIMARY KEY (id);


--
-- Name: employee_attendance employee_attendance_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_attendance
    ADD CONSTRAINT employee_attendance_pkey PRIMARY KEY (id);


--
-- Name: employee_departments employee_departments_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_departments
    ADD CONSTRAINT employee_departments_pkey PRIMARY KEY (id);


--
-- Name: employee_designations employee_designations_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_designations
    ADD CONSTRAINT employee_designations_pkey PRIMARY KEY (id);


--
-- Name: employee_documents employee_documents_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_documents
    ADD CONSTRAINT employee_documents_pkey PRIMARY KEY (id);


--
-- Name: employee_ledger_entries employee_ledger_entries_advance_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_ledger_entries
    ADD CONSTRAINT employee_ledger_entries_advance_id_key UNIQUE (advance_id);


--
-- Name: employee_ledger_entries employee_ledger_entries_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_ledger_entries
    ADD CONSTRAINT employee_ledger_entries_pkey PRIMARY KEY (id);


--
-- Name: employees employees_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_pkey PRIMARY KEY (id);


--
-- Name: goods_receipt_items goods_receipt_items_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipt_items
    ADD CONSTRAINT goods_receipt_items_pkey PRIMARY KEY (id);


--
-- Name: goods_receipts goods_receipts_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipts
    ADD CONSTRAINT goods_receipts_pkey PRIMARY KEY (id);


--
-- Name: inventory_items inventory_items_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_items
    ADD CONSTRAINT inventory_items_pkey PRIMARY KEY (id);


--
-- Name: inventory_stock_movements inventory_stock_movements_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_movements
    ADD CONSTRAINT inventory_stock_movements_pkey PRIMARY KEY (id);


--
-- Name: inventory_stock inventory_stock_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock
    ADD CONSTRAINT inventory_stock_pkey PRIMARY KEY (id);


--
-- Name: inventory_stock_transfers inventory_stock_transfers_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_transfers_pkey PRIMARY KEY (id);


--
-- Name: khata_adjustments khata_adjustments_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_adjustments
    ADD CONSTRAINT khata_adjustments_pkey PRIMARY KEY (id);


--
-- Name: khata_loan_documents khata_loan_documents_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loan_documents
    ADD CONSTRAINT khata_loan_documents_pkey PRIMARY KEY (id);


--
-- Name: khata_loan_repayments khata_loan_repayments_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loan_repayments
    ADD CONSTRAINT khata_loan_repayments_pkey PRIMARY KEY (id);


--
-- Name: khata_loans khata_loans_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loans
    ADD CONSTRAINT khata_loans_pkey PRIMARY KEY (id);


--
-- Name: khata_payments khata_payments_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_payments
    ADD CONSTRAINT khata_payments_pkey PRIMARY KEY (id);


--
-- Name: login_history login_history_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.login_history
    ADD CONSTRAINT login_history_pkey PRIMARY KEY (id);


--
-- Name: login_history login_history_session_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.login_history
    ADD CONSTRAINT login_history_session_id_key UNIQUE (session_id);


--
-- Name: organizations organizations_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.organizations
    ADD CONSTRAINT organizations_pkey PRIMARY KEY (id);


--
-- Name: owner_action_otps owner_action_otps_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.owner_action_otps
    ADD CONSTRAINT owner_action_otps_pkey PRIMARY KEY (id);


--
-- Name: owner_verification_log owner_verification_log_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.owner_verification_log
    ADD CONSTRAINT owner_verification_log_pkey PRIMARY KEY (id);


--
-- Name: password_reset_tokens password_reset_tokens_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.password_reset_tokens
    ADD CONSTRAINT password_reset_tokens_pkey PRIMARY KEY (id);


--
-- Name: password_reset_tokens password_reset_tokens_token_hash_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.password_reset_tokens
    ADD CONSTRAINT password_reset_tokens_token_hash_key UNIQUE (token_hash);


--
-- Name: permissions permissions_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.permissions
    ADD CONSTRAINT permissions_code_key UNIQUE (code);


--
-- Name: permissions permissions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.permissions
    ADD CONSTRAINT permissions_pkey PRIMARY KEY (id);


--
-- Name: purchase_items purchase_items_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_items
    ADD CONSTRAINT purchase_items_pkey PRIMARY KEY (id);


--
-- Name: purchase_orders purchase_orders_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_orders
    ADD CONSTRAINT purchase_orders_pkey PRIMARY KEY (id);


--
-- Name: purchase_payments purchase_payments_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_payments
    ADD CONSTRAINT purchase_payments_pkey PRIMARY KEY (id);


--
-- Name: purchase_return_items purchase_return_items_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_return_items
    ADD CONSTRAINT purchase_return_items_pkey PRIMARY KEY (id);


--
-- Name: purchase_returns purchase_returns_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_returns
    ADD CONSTRAINT purchase_returns_pkey PRIMARY KEY (id);


--
-- Name: purchase_supplier_bills purchase_supplier_bills_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_supplier_bills
    ADD CONSTRAINT purchase_supplier_bills_pkey PRIMARY KEY (id);


--
-- Name: role_permissions role_permissions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.role_permissions
    ADD CONSTRAINT role_permissions_pkey PRIMARY KEY (id);


--
-- Name: roles roles_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.roles
    ADD CONSTRAINT roles_pkey PRIMARY KEY (id);


--
-- Name: sales_deliveries sales_deliveries_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_deliveries
    ADD CONSTRAINT sales_deliveries_pkey PRIMARY KEY (id);


--
-- Name: sales_delivery_items sales_delivery_items_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_delivery_items
    ADD CONSTRAINT sales_delivery_items_pkey PRIMARY KEY (id);


--
-- Name: sales_documents sales_documents_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_documents
    ADD CONSTRAINT sales_documents_pkey PRIMARY KEY (id);


--
-- Name: sales_items sales_items_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_items
    ADD CONSTRAINT sales_items_pkey PRIMARY KEY (id);


--
-- Name: sales_orders sales_orders_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_orders
    ADD CONSTRAINT sales_orders_pkey PRIMARY KEY (id);


--
-- Name: sales_payments sales_payments_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_payments
    ADD CONSTRAINT sales_payments_pkey PRIMARY KEY (id);


--
-- Name: sales_return_items sales_return_items_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_return_items
    ADD CONSTRAINT sales_return_items_pkey PRIMARY KEY (id);


--
-- Name: sales_returns sales_returns_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_returns
    ADD CONSTRAINT sales_returns_pkey PRIMARY KEY (id);


--
-- Name: settings settings_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.settings
    ADD CONSTRAINT settings_pkey PRIMARY KEY (id);


--
-- Name: suppliers_materialcategory suppliers_materialcategory_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_materialcategory
    ADD CONSTRAINT suppliers_materialcategory_code_key UNIQUE (code);


--
-- Name: suppliers_materialcategory suppliers_materialcategory_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_materialcategory
    ADD CONSTRAINT suppliers_materialcategory_pkey PRIMARY KEY (id);


--
-- Name: suppliers_supplier suppliers_supplier_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplier
    ADD CONSTRAINT suppliers_supplier_pkey PRIMARY KEY (id);


--
-- Name: suppliers_supplier suppliers_supplier_supplier_code_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplier
    ADD CONSTRAINT suppliers_supplier_supplier_code_key UNIQUE (supplier_code);


--
-- Name: suppliers_suppliercategory suppliers_suppliercategory_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_suppliercategory
    ADD CONSTRAINT suppliers_suppliercategory_pkey PRIMARY KEY (id);


--
-- Name: suppliers_supplierdocument suppliers_supplierdocument_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplierdocument
    ADD CONSTRAINT suppliers_supplierdocument_pkey PRIMARY KEY (id);


--
-- Name: suppliers_suppliermaterial suppliers_suppliermaterial_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_suppliermaterial
    ADD CONSTRAINT suppliers_suppliermaterial_pkey PRIMARY KEY (id);


--
-- Name: token_blacklist_blacklistedtoken token_blacklist_blacklistedtoken_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.token_blacklist_blacklistedtoken
    ADD CONSTRAINT token_blacklist_blacklistedtoken_pkey PRIMARY KEY (id);


--
-- Name: token_blacklist_blacklistedtoken token_blacklist_blacklistedtoken_token_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.token_blacklist_blacklistedtoken
    ADD CONSTRAINT token_blacklist_blacklistedtoken_token_id_key UNIQUE (token_id);


--
-- Name: token_blacklist_outstandingtoken token_blacklist_outstandingtoken_jti_hex_d9bdf6f7_uniq; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.token_blacklist_outstandingtoken
    ADD CONSTRAINT token_blacklist_outstandingtoken_jti_hex_d9bdf6f7_uniq UNIQUE (jti);


--
-- Name: token_blacklist_outstandingtoken token_blacklist_outstandingtoken_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.token_blacklist_outstandingtoken
    ADD CONSTRAINT token_blacklist_outstandingtoken_pkey PRIMARY KEY (id);


--
-- Name: two_factor_auth two_factor_auth_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_auth
    ADD CONSTRAINT two_factor_auth_pkey PRIMARY KEY (id);


--
-- Name: two_factor_auth two_factor_auth_user_id_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_auth
    ADD CONSTRAINT two_factor_auth_user_id_key UNIQUE (user_id);


--
-- Name: two_factor_backup_codes two_factor_backup_codes_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_backup_codes
    ADD CONSTRAINT two_factor_backup_codes_pkey PRIMARY KEY (id);


--
-- Name: two_factor_otps two_factor_otps_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_otps
    ADD CONSTRAINT two_factor_otps_pkey PRIMARY KEY (id);


--
-- Name: two_factor_trusted_devices two_factor_trusted_devices_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_trusted_devices
    ADD CONSTRAINT two_factor_trusted_devices_pkey PRIMARY KEY (id);


--
-- Name: two_factor_trusted_devices two_factor_trusted_devices_token_hash_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_trusted_devices
    ADD CONSTRAINT two_factor_trusted_devices_token_hash_key UNIQUE (token_hash);


--
-- Name: employee_attendance uniq_attendance_employee_per_day; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_attendance
    ADD CONSTRAINT uniq_attendance_employee_per_day UNIQUE (organization_id, employee_id, date);


--
-- Name: customers uniq_customer_code_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT uniq_customer_code_per_org UNIQUE (organization_id, customer_code);


--
-- Name: sales_deliveries uniq_delivery_number_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_deliveries
    ADD CONSTRAINT uniq_delivery_number_per_org UNIQUE (organization_id, delivery_number);


--
-- Name: employee_departments uniq_department_name_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_departments
    ADD CONSTRAINT uniq_department_name_per_org UNIQUE (organization_id, name);


--
-- Name: employee_designations uniq_designation_name_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_designations
    ADD CONSTRAINT uniq_designation_name_per_org UNIQUE (organization_id, name);


--
-- Name: employees uniq_employee_code_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT uniq_employee_code_per_org UNIQUE (organization_id, employee_code);


--
-- Name: inventory_items uniq_item_code_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_items
    ADD CONSTRAINT uniq_item_code_per_org UNIQUE (organization_id, item_code);


--
-- Name: khata_adjustments uniq_khata_adjustment_number_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_adjustments
    ADD CONSTRAINT uniq_khata_adjustment_number_per_org UNIQUE (organization_id, adjustment_number);


--
-- Name: khata_payments uniq_khata_payment_number_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_payments
    ADD CONSTRAINT uniq_khata_payment_number_per_org UNIQUE (organization_id, payment_number);


--
-- Name: khata_loans uniq_loan_number_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loans
    ADD CONSTRAINT uniq_loan_number_per_org UNIQUE (organization_id, loan_number);


--
-- Name: purchase_orders uniq_purchase_number_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_orders
    ADD CONSTRAINT uniq_purchase_number_per_org UNIQUE (organization_id, purchase_number);


--
-- Name: purchase_returns uniq_purchase_return_number_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_returns
    ADD CONSTRAINT uniq_purchase_return_number_per_org UNIQUE (organization_id, return_number);


--
-- Name: goods_receipts uniq_receipt_number_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipts
    ADD CONSTRAINT uniq_receipt_number_per_org UNIQUE (organization_id, receipt_number);


--
-- Name: sales_returns uniq_return_number_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_returns
    ADD CONSTRAINT uniq_return_number_per_org UNIQUE (organization_id, return_number);


--
-- Name: roles uniq_role_name_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.roles
    ADD CONSTRAINT uniq_role_name_per_org UNIQUE (organization_id, name);


--
-- Name: role_permissions uniq_role_permission; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.role_permissions
    ADD CONSTRAINT uniq_role_permission UNIQUE (role_id, permission_id);


--
-- Name: sales_orders uniq_sale_number_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_orders
    ADD CONSTRAINT uniq_sale_number_per_org UNIQUE (organization_id, sale_number);


--
-- Name: sales_delivery_items uniq_sales_item_per_delivery; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_delivery_items
    ADD CONSTRAINT uniq_sales_item_per_delivery UNIQUE (delivery_id, sales_item_id);


--
-- Name: sales_return_items uniq_sales_item_per_return; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_return_items
    ADD CONSTRAINT uniq_sales_item_per_return UNIQUE (sales_return_id, sales_item_id);


--
-- Name: settings uniq_setting_key_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.settings
    ADD CONSTRAINT uniq_setting_key_per_org UNIQUE (organization_id, key);


--
-- Name: inventory_stock uniq_stock_item_per_warehouse; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock
    ADD CONSTRAINT uniq_stock_item_per_warehouse UNIQUE (item_id, warehouse_id);


--
-- Name: suppliers_suppliercategory uniq_supplier_category_code_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_suppliercategory
    ADD CONSTRAINT uniq_supplier_category_code_per_org UNIQUE (organization_id, code);


--
-- Name: suppliers_supplier uniq_supplier_code_per_org; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplier
    ADD CONSTRAINT uniq_supplier_code_per_org UNIQUE (organization_id, supplier_code);


--
-- Name: suppliers_suppliermaterial uniq_supplier_material_pair; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_suppliermaterial
    ADD CONSTRAINT uniq_supplier_material_pair UNIQUE (supplier_id, material_id);


--
-- Name: user_roles uniq_user_role; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_roles
    ADD CONSTRAINT uniq_user_role UNIQUE (user_id, role_id);


--
-- Name: user_roles user_roles_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_roles
    ADD CONSTRAINT user_roles_pkey PRIMARY KEY (id);


--
-- Name: user_sessions user_sessions_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_sessions
    ADD CONSTRAINT user_sessions_pkey PRIMARY KEY (id);


--
-- Name: user_sessions user_sessions_refresh_token_jti_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_sessions
    ADD CONSTRAINT user_sessions_refresh_token_jti_key UNIQUE (refresh_token_jti);


--
-- Name: users users_phone_key; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_phone_key UNIQUE (phone);


--
-- Name: users users_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_pkey PRIMARY KEY (id);


--
-- Name: warehouses warehouses_pkey; Type: CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.warehouses
    ADD CONSTRAINT warehouses_pkey PRIMARY KEY (id);


--
-- Name: messages messages_payload_exclusive; Type: CHECK CONSTRAINT; Schema: realtime; Owner: supabase_realtime_admin
--

ALTER TABLE realtime.messages
    ADD CONSTRAINT messages_payload_exclusive CHECK (((payload IS NULL) OR (binary_payload IS NULL))) NOT VALID;


--
-- Name: messages messages_pkey; Type: CONSTRAINT; Schema: realtime; Owner: supabase_realtime_admin
--

ALTER TABLE ONLY realtime.messages
    ADD CONSTRAINT messages_pkey PRIMARY KEY (id, inserted_at);


--
-- Name: subscription pk_subscription; Type: CONSTRAINT; Schema: realtime; Owner: supabase_realtime_admin
--

ALTER TABLE ONLY realtime.subscription
    ADD CONSTRAINT pk_subscription PRIMARY KEY (id);


--
-- Name: schema_migrations schema_migrations_pkey; Type: CONSTRAINT; Schema: realtime; Owner: supabase_admin
--

ALTER TABLE ONLY realtime.schema_migrations
    ADD CONSTRAINT schema_migrations_pkey PRIMARY KEY (version);


--
-- Name: buckets_analytics buckets_analytics_pkey; Type: CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.buckets_analytics
    ADD CONSTRAINT buckets_analytics_pkey PRIMARY KEY (id);


--
-- Name: buckets buckets_pkey; Type: CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.buckets
    ADD CONSTRAINT buckets_pkey PRIMARY KEY (id);


--
-- Name: buckets_vectors buckets_vectors_pkey; Type: CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.buckets_vectors
    ADD CONSTRAINT buckets_vectors_pkey PRIMARY KEY (id);


--
-- Name: migrations migrations_name_key; Type: CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.migrations
    ADD CONSTRAINT migrations_name_key UNIQUE (name);


--
-- Name: migrations migrations_pkey; Type: CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.migrations
    ADD CONSTRAINT migrations_pkey PRIMARY KEY (id);


--
-- Name: objects objects_pkey; Type: CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.objects
    ADD CONSTRAINT objects_pkey PRIMARY KEY (id);


--
-- Name: s3_multipart_uploads_parts s3_multipart_uploads_parts_pkey; Type: CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.s3_multipart_uploads_parts
    ADD CONSTRAINT s3_multipart_uploads_parts_pkey PRIMARY KEY (id);


--
-- Name: s3_multipart_uploads s3_multipart_uploads_pkey; Type: CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.s3_multipart_uploads
    ADD CONSTRAINT s3_multipart_uploads_pkey PRIMARY KEY (id);


--
-- Name: vector_indexes vector_indexes_pkey; Type: CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.vector_indexes
    ADD CONSTRAINT vector_indexes_pkey PRIMARY KEY (id);


--
-- Name: audit_logs_instance_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX audit_logs_instance_id_idx ON auth.audit_log_entries USING btree (instance_id);


--
-- Name: confirmation_token_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX confirmation_token_idx ON auth.users USING btree (confirmation_token) WHERE ((confirmation_token)::text !~ '^[0-9 ]*$'::text);


--
-- Name: custom_oauth_providers_created_at_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX custom_oauth_providers_created_at_idx ON auth.custom_oauth_providers USING btree (created_at);


--
-- Name: custom_oauth_providers_enabled_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX custom_oauth_providers_enabled_idx ON auth.custom_oauth_providers USING btree (enabled);


--
-- Name: custom_oauth_providers_identifier_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX custom_oauth_providers_identifier_idx ON auth.custom_oauth_providers USING btree (identifier);


--
-- Name: custom_oauth_providers_provider_type_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX custom_oauth_providers_provider_type_idx ON auth.custom_oauth_providers USING btree (provider_type);


--
-- Name: email_change_token_current_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX email_change_token_current_idx ON auth.users USING btree (email_change_token_current) WHERE ((email_change_token_current)::text !~ '^[0-9 ]*$'::text);


--
-- Name: email_change_token_new_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX email_change_token_new_idx ON auth.users USING btree (email_change_token_new) WHERE ((email_change_token_new)::text !~ '^[0-9 ]*$'::text);


--
-- Name: factor_id_created_at_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX factor_id_created_at_idx ON auth.mfa_factors USING btree (user_id, created_at);


--
-- Name: flow_state_created_at_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX flow_state_created_at_idx ON auth.flow_state USING btree (created_at DESC);


--
-- Name: identities_email_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX identities_email_idx ON auth.identities USING btree (email text_pattern_ops);


--
-- Name: INDEX identities_email_idx; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON INDEX auth.identities_email_idx IS 'Auth: Ensures indexed queries on the email column';


--
-- Name: identities_user_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX identities_user_id_idx ON auth.identities USING btree (user_id);


--
-- Name: idx_auth_code; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX idx_auth_code ON auth.flow_state USING btree (auth_code);


--
-- Name: idx_oauth_client_states_created_at; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX idx_oauth_client_states_created_at ON auth.oauth_client_states USING btree (created_at);


--
-- Name: idx_user_id_auth_method; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX idx_user_id_auth_method ON auth.flow_state USING btree (user_id, authentication_method);


--
-- Name: idx_users_created_at_desc; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX idx_users_created_at_desc ON auth.users USING btree (created_at DESC);


--
-- Name: idx_users_email; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX idx_users_email ON auth.users USING btree (email);


--
-- Name: idx_users_last_sign_in_at_desc; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX idx_users_last_sign_in_at_desc ON auth.users USING btree (last_sign_in_at DESC);


--
-- Name: idx_users_name; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX idx_users_name ON auth.users USING btree (((raw_user_meta_data ->> 'name'::text))) WHERE ((raw_user_meta_data ->> 'name'::text) IS NOT NULL);


--
-- Name: mfa_challenge_created_at_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX mfa_challenge_created_at_idx ON auth.mfa_challenges USING btree (created_at DESC);


--
-- Name: mfa_factors_user_friendly_name_unique; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX mfa_factors_user_friendly_name_unique ON auth.mfa_factors USING btree (friendly_name, user_id) WHERE (TRIM(BOTH FROM friendly_name) <> ''::text);


--
-- Name: mfa_factors_user_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX mfa_factors_user_id_idx ON auth.mfa_factors USING btree (user_id);


--
-- Name: oauth_auth_pending_exp_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX oauth_auth_pending_exp_idx ON auth.oauth_authorizations USING btree (expires_at) WHERE (status = 'pending'::auth.oauth_authorization_status);


--
-- Name: oauth_clients_deleted_at_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX oauth_clients_deleted_at_idx ON auth.oauth_clients USING btree (deleted_at);


--
-- Name: oauth_consents_active_client_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX oauth_consents_active_client_idx ON auth.oauth_consents USING btree (client_id) WHERE (revoked_at IS NULL);


--
-- Name: oauth_consents_active_user_client_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX oauth_consents_active_user_client_idx ON auth.oauth_consents USING btree (user_id, client_id) WHERE (revoked_at IS NULL);


--
-- Name: oauth_consents_user_order_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX oauth_consents_user_order_idx ON auth.oauth_consents USING btree (user_id, granted_at DESC);


--
-- Name: one_time_tokens_relates_to_hash_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX one_time_tokens_relates_to_hash_idx ON auth.one_time_tokens USING hash (relates_to);


--
-- Name: one_time_tokens_token_hash_hash_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX one_time_tokens_token_hash_hash_idx ON auth.one_time_tokens USING hash (token_hash);


--
-- Name: one_time_tokens_user_id_token_type_key; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX one_time_tokens_user_id_token_type_key ON auth.one_time_tokens USING btree (user_id, token_type);


--
-- Name: reauthentication_token_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX reauthentication_token_idx ON auth.users USING btree (reauthentication_token) WHERE ((reauthentication_token)::text !~ '^[0-9 ]*$'::text);


--
-- Name: recovery_token_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX recovery_token_idx ON auth.users USING btree (recovery_token) WHERE ((recovery_token)::text !~ '^[0-9 ]*$'::text);


--
-- Name: refresh_tokens_instance_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX refresh_tokens_instance_id_idx ON auth.refresh_tokens USING btree (instance_id);


--
-- Name: refresh_tokens_instance_id_user_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX refresh_tokens_instance_id_user_id_idx ON auth.refresh_tokens USING btree (instance_id, user_id);


--
-- Name: refresh_tokens_parent_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX refresh_tokens_parent_idx ON auth.refresh_tokens USING btree (parent);


--
-- Name: refresh_tokens_session_id_revoked_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX refresh_tokens_session_id_revoked_idx ON auth.refresh_tokens USING btree (session_id, revoked);


--
-- Name: refresh_tokens_updated_at_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX refresh_tokens_updated_at_idx ON auth.refresh_tokens USING btree (updated_at DESC);


--
-- Name: saml_providers_sso_provider_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX saml_providers_sso_provider_id_idx ON auth.saml_providers USING btree (sso_provider_id);


--
-- Name: saml_relay_states_created_at_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX saml_relay_states_created_at_idx ON auth.saml_relay_states USING btree (created_at DESC);


--
-- Name: saml_relay_states_for_email_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX saml_relay_states_for_email_idx ON auth.saml_relay_states USING btree (for_email);


--
-- Name: saml_relay_states_sso_provider_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX saml_relay_states_sso_provider_id_idx ON auth.saml_relay_states USING btree (sso_provider_id);


--
-- Name: sessions_not_after_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX sessions_not_after_idx ON auth.sessions USING btree (not_after DESC);


--
-- Name: sessions_oauth_client_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX sessions_oauth_client_id_idx ON auth.sessions USING btree (oauth_client_id);


--
-- Name: sessions_user_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX sessions_user_id_idx ON auth.sessions USING btree (user_id);


--
-- Name: sso_domains_domain_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX sso_domains_domain_idx ON auth.sso_domains USING btree (lower(domain));


--
-- Name: sso_domains_sso_provider_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX sso_domains_sso_provider_id_idx ON auth.sso_domains USING btree (sso_provider_id);


--
-- Name: sso_providers_resource_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX sso_providers_resource_id_idx ON auth.sso_providers USING btree (lower(resource_id));


--
-- Name: sso_providers_resource_id_pattern_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX sso_providers_resource_id_pattern_idx ON auth.sso_providers USING btree (resource_id text_pattern_ops);


--
-- Name: unique_phone_factor_per_user; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX unique_phone_factor_per_user ON auth.mfa_factors USING btree (user_id, phone);


--
-- Name: user_id_created_at_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX user_id_created_at_idx ON auth.sessions USING btree (user_id, created_at);


--
-- Name: users_email_partial_key; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX users_email_partial_key ON auth.users USING btree (email) WHERE (is_sso_user = false);


--
-- Name: INDEX users_email_partial_key; Type: COMMENT; Schema: auth; Owner: supabase_auth_admin
--

COMMENT ON INDEX auth.users_email_partial_key IS 'Auth: A partial unique index that applies only when is_sso_user is false';


--
-- Name: users_instance_id_email_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX users_instance_id_email_idx ON auth.users USING btree (instance_id, lower((email)::text));


--
-- Name: users_instance_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX users_instance_id_idx ON auth.users USING btree (instance_id);


--
-- Name: users_is_anonymous_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX users_is_anonymous_idx ON auth.users USING btree (is_anonymous);


--
-- Name: webauthn_challenges_expires_at_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX webauthn_challenges_expires_at_idx ON auth.webauthn_challenges USING btree (expires_at);


--
-- Name: webauthn_challenges_user_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX webauthn_challenges_user_id_idx ON auth.webauthn_challenges USING btree (user_id);


--
-- Name: webauthn_credentials_credential_id_key; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE UNIQUE INDEX webauthn_credentials_credential_id_key ON auth.webauthn_credentials USING btree (credential_id);


--
-- Name: webauthn_credentials_user_id_idx; Type: INDEX; Schema: auth; Owner: supabase_auth_admin
--

CREATE INDEX webauthn_credentials_user_id_idx ON auth.webauthn_credentials USING btree (user_id);


--
-- Name: audit_logs_actor_i_5bd818_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX audit_logs_actor_i_5bd818_idx ON public.audit_logs USING btree (actor_id, created_at);


--
-- Name: audit_logs_actor_id_303d1495; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX audit_logs_actor_id_303d1495 ON public.audit_logs USING btree (actor_id);


--
-- Name: audit_logs_organiz_4ba5fe_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX audit_logs_organiz_4ba5fe_idx ON public.audit_logs USING btree (organization_id, entity_table, entity_id);


--
-- Name: audit_logs_organization_id_5333c1ef; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX audit_logs_organization_id_5333c1ef ON public.audit_logs USING btree (organization_id);


--
-- Name: auth_group_name_a6ea08ec_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_group_name_a6ea08ec_like ON public.auth_group USING btree (name varchar_pattern_ops);


--
-- Name: auth_group_permissions_group_id_b120cbf9; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_group_permissions_group_id_b120cbf9 ON public.auth_group_permissions USING btree (group_id);


--
-- Name: auth_group_permissions_permission_id_84c5c92e; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_group_permissions_permission_id_84c5c92e ON public.auth_group_permissions USING btree (permission_id);


--
-- Name: auth_permission_content_type_id_2f476e4b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX auth_permission_content_type_id_2f476e4b ON public.auth_permission USING btree (content_type_id);


--
-- Name: customers_created_by_id_3d0160f2; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX customers_created_by_id_3d0160f2 ON public.customers USING btree (created_by_id);


--
-- Name: customers_deleted_by_id_840984e4; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX customers_deleted_by_id_840984e4 ON public.customers USING btree (deleted_by_id);


--
-- Name: customers_organiz_15a402_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX customers_organiz_15a402_idx ON public.customers USING btree (organization_id, phone);


--
-- Name: customers_organiz_325351_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX customers_organiz_325351_idx ON public.customers USING btree (organization_id, customer_type);


--
-- Name: customers_organiz_f33128_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX customers_organiz_f33128_idx ON public.customers USING btree (organization_id, name);


--
-- Name: customers_organiz_f8a63b_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX customers_organiz_f8a63b_idx ON public.customers USING btree (organization_id, category);


--
-- Name: customers_organization_id_7cb69820; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX customers_organization_id_7cb69820 ON public.customers USING btree (organization_id);


--
-- Name: django_admin_log_content_type_id_c4bce8eb; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX django_admin_log_content_type_id_c4bce8eb ON public.django_admin_log USING btree (content_type_id);


--
-- Name: django_admin_log_user_id_c564eba6; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX django_admin_log_user_id_c564eba6 ON public.django_admin_log USING btree (user_id);


--
-- Name: django_session_expire_date_a5c62663; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX django_session_expire_date_a5c62663 ON public.django_session USING btree (expire_date);


--
-- Name: django_session_session_key_c0390e0f_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX django_session_session_key_c0390e0f_like ON public.django_session USING btree (session_key varchar_pattern_ops);


--
-- Name: drafts_organization_id_0a962d93; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX drafts_organization_id_0a962d93 ON public.drafts USING btree (organization_id);


--
-- Name: drafts_user_id_1ed55e52; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX drafts_user_id_1ed55e52 ON public.drafts USING btree (user_id);


--
-- Name: drafts_user_id_30f7d8_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX drafts_user_id_30f7d8_idx ON public.drafts USING btree (user_id, module, record_id);


--
-- Name: drafts_user_id_daa91d_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX drafts_user_id_daa91d_idx ON public.drafts USING btree (user_id, module, form_type, updated_at);


--
-- Name: employee_ad_organiz_9e053a_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_ad_organiz_9e053a_idx ON public.employee_advances USING btree (organization_id, employee_id, status);


--
-- Name: employee_ad_organiz_ea44fa_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_ad_organiz_ea44fa_idx ON public.employee_advances USING btree (organization_id, advance_date);


--
-- Name: employee_advances_cancelled_by_id_4ee8b205; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_advances_cancelled_by_id_4ee8b205 ON public.employee_advances USING btree (cancelled_by_id);


--
-- Name: employee_advances_employee_id_7d5a0c83; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_advances_employee_id_7d5a0c83 ON public.employee_advances USING btree (employee_id);


--
-- Name: employee_advances_organization_id_d700d0c3; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_advances_organization_id_d700d0c3 ON public.employee_advances USING btree (organization_id);


--
-- Name: employee_advances_recorded_by_id_5999e6ad; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_advances_recorded_by_id_5999e6ad ON public.employee_advances USING btree (recorded_by_id);


--
-- Name: employee_at_organiz_425422_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_at_organiz_425422_idx ON public.employee_attendance USING btree (organization_id, date);


--
-- Name: employee_at_organiz_4f7c7b_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_at_organiz_4f7c7b_idx ON public.employee_attendance USING btree (organization_id, status);


--
-- Name: employee_at_organiz_fd02e6_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_at_organiz_fd02e6_idx ON public.employee_attendance USING btree (organization_id, employee_id, date);


--
-- Name: employee_attendance_created_by_id_5a1ac76c; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_attendance_created_by_id_5a1ac76c ON public.employee_attendance USING btree (created_by_id);


--
-- Name: employee_attendance_employee_id_d9440ea4; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_attendance_employee_id_d9440ea4 ON public.employee_attendance USING btree (employee_id);


--
-- Name: employee_attendance_organization_id_db6d9844; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_attendance_organization_id_db6d9844 ON public.employee_attendance USING btree (organization_id);


--
-- Name: employee_departments_organization_id_7ff270ac; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_departments_organization_id_7ff270ac ON public.employee_departments USING btree (organization_id);


--
-- Name: employee_designations_organization_id_0526369b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_designations_organization_id_0526369b ON public.employee_designations USING btree (organization_id);


--
-- Name: employee_do_employe_011309_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_do_employe_011309_idx ON public.employee_documents USING btree (employee_id, document_type);


--
-- Name: employee_documents_employee_id_16f2abfe; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_documents_employee_id_16f2abfe ON public.employee_documents USING btree (employee_id);


--
-- Name: employee_documents_organization_id_54b02b0f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_documents_organization_id_54b02b0f ON public.employee_documents USING btree (organization_id);


--
-- Name: employee_documents_uploaded_by_id_f67b60e7; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_documents_uploaded_by_id_f67b60e7 ON public.employee_documents USING btree (uploaded_by_id);


--
-- Name: employee_le_organiz_49c690_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_le_organiz_49c690_idx ON public.employee_ledger_entries USING btree (organization_id, transaction_date);


--
-- Name: employee_le_organiz_c532b6_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_le_organiz_c532b6_idx ON public.employee_ledger_entries USING btree (organization_id, entry_type);


--
-- Name: employee_le_organiz_e38ba1_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_le_organiz_e38ba1_idx ON public.employee_ledger_entries USING btree (organization_id, employee_id, transaction_date);


--
-- Name: employee_ledger_entries_cancelled_by_id_a02769fc; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_ledger_entries_cancelled_by_id_a02769fc ON public.employee_ledger_entries USING btree (cancelled_by_id);


--
-- Name: employee_ledger_entries_employee_id_48768f7f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_ledger_entries_employee_id_48768f7f ON public.employee_ledger_entries USING btree (employee_id);


--
-- Name: employee_ledger_entries_organization_id_0fca9b0a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_ledger_entries_organization_id_0fca9b0a ON public.employee_ledger_entries USING btree (organization_id);


--
-- Name: employee_ledger_entries_recorded_by_id_92d3bc6d; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employee_ledger_entries_recorded_by_id_92d3bc6d ON public.employee_ledger_entries USING btree (recorded_by_id);


--
-- Name: employees_created_by_id_d79086df; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_created_by_id_d79086df ON public.employees USING btree (created_by_id);


--
-- Name: employees_deleted_by_id_874d1cb9; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_deleted_by_id_874d1cb9 ON public.employees USING btree (deleted_by_id);


--
-- Name: employees_department_id_e0a596e3; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_department_id_e0a596e3 ON public.employees USING btree (department_id);


--
-- Name: employees_designation_id_a28644df; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_designation_id_a28644df ON public.employees USING btree (designation_id);


--
-- Name: employees_organiz_11d6f7_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_organiz_11d6f7_idx ON public.employees USING btree (organization_id, full_name);


--
-- Name: employees_organiz_853c1f_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_organiz_853c1f_idx ON public.employees USING btree (organization_id, department_id);


--
-- Name: employees_organiz_9abb4d_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_organiz_9abb4d_idx ON public.employees USING btree (organization_id, status);


--
-- Name: employees_organiz_c506e4_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_organiz_c506e4_idx ON public.employees USING btree (organization_id, mobile);


--
-- Name: employees_organization_id_824bbc8a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_organization_id_824bbc8a ON public.employees USING btree (organization_id);


--
-- Name: employees_supervisor_id_e169347b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX employees_supervisor_id_e169347b ON public.employees USING btree (supervisor_id);


--
-- Name: goods_recei_organiz_238b65_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_recei_organiz_238b65_idx ON public.goods_receipt_items USING btree (organization_id, purchase_item_id);


--
-- Name: goods_recei_organiz_b40c69_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_recei_organiz_b40c69_idx ON public.goods_receipt_items USING btree (organization_id, goods_receipt_id);


--
-- Name: goods_recei_organiz_bfd754_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_recei_organiz_bfd754_idx ON public.goods_receipts USING btree (organization_id, receipt_date);


--
-- Name: goods_recei_organiz_c3e5ac_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_recei_organiz_c3e5ac_idx ON public.goods_receipts USING btree (organization_id, purchase_id);


--
-- Name: goods_receipt_items_goods_receipt_id_2a6c68f4; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_receipt_items_goods_receipt_id_2a6c68f4 ON public.goods_receipt_items USING btree (goods_receipt_id);


--
-- Name: goods_receipt_items_organization_id_fd151d96; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_receipt_items_organization_id_fd151d96 ON public.goods_receipt_items USING btree (organization_id);


--
-- Name: goods_receipt_items_purchase_item_id_d9360bb0; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_receipt_items_purchase_item_id_d9360bb0 ON public.goods_receipt_items USING btree (purchase_item_id);


--
-- Name: goods_receipt_items_stock_movement_id_f275abda; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_receipt_items_stock_movement_id_f275abda ON public.goods_receipt_items USING btree (stock_movement_id);


--
-- Name: goods_receipts_organization_id_8c648826; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_receipts_organization_id_8c648826 ON public.goods_receipts USING btree (organization_id);


--
-- Name: goods_receipts_purchase_id_617118ca; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_receipts_purchase_id_617118ca ON public.goods_receipts USING btree (purchase_id);


--
-- Name: goods_receipts_received_by_id_83909ec0; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_receipts_received_by_id_83909ec0 ON public.goods_receipts USING btree (received_by_id);


--
-- Name: goods_receipts_supplier_id_9a14b9af; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX goods_receipts_supplier_id_9a14b9af ON public.goods_receipts USING btree (supplier_id);


--
-- Name: inventory_i_barcode_aa09b8_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_i_barcode_aa09b8_idx ON public.inventory_items USING btree (barcode);


--
-- Name: inventory_i_organiz_551f61_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_i_organiz_551f61_idx ON public.inventory_items USING btree (organization_id, name);


--
-- Name: inventory_i_organiz_6d5df3_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_i_organiz_6d5df3_idx ON public.inventory_items USING btree (organization_id, is_active);


--
-- Name: inventory_i_organiz_e46587_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_i_organiz_e46587_idx ON public.inventory_items USING btree (organization_id, category_id);


--
-- Name: inventory_items_category_id_12ebef3a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_items_category_id_12ebef3a ON public.inventory_items USING btree (category_id);


--
-- Name: inventory_items_created_by_id_158b7d5f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_items_created_by_id_158b7d5f ON public.inventory_items USING btree (created_by_id);


--
-- Name: inventory_items_deleted_by_id_2bada78c; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_items_deleted_by_id_2bada78c ON public.inventory_items USING btree (deleted_by_id);


--
-- Name: inventory_items_organization_id_122d2227; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_items_organization_id_122d2227 ON public.inventory_items USING btree (organization_id);


--
-- Name: inventory_s_organiz_16a64d_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_s_organiz_16a64d_idx ON public.inventory_stock USING btree (organization_id, warehouse_id);


--
-- Name: inventory_s_organiz_36b6ec_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_s_organiz_36b6ec_idx ON public.inventory_stock_movements USING btree (organization_id, movement_type);


--
-- Name: inventory_s_organiz_5441c6_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_s_organiz_5441c6_idx ON public.inventory_stock_movements USING btree (organization_id, created_at);


--
-- Name: inventory_s_organiz_733658_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_s_organiz_733658_idx ON public.inventory_stock_transfers USING btree (organization_id, status);


--
-- Name: inventory_s_organiz_897bb8_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_s_organiz_897bb8_idx ON public.inventory_stock USING btree (organization_id, item_id);


--
-- Name: inventory_s_organiz_9bb42c_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_s_organiz_9bb42c_idx ON public.inventory_stock_transfers USING btree (organization_id, item_id);


--
-- Name: inventory_s_organiz_b9962a_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_s_organiz_b9962a_idx ON public.inventory_stock_movements USING btree (organization_id, item_id);


--
-- Name: inventory_s_organiz_ee958e_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_s_organiz_ee958e_idx ON public.inventory_stock_movements USING btree (organization_id, warehouse_id);


--
-- Name: inventory_stock_item_id_51ef1040; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_item_id_51ef1040 ON public.inventory_stock USING btree (item_id);


--
-- Name: inventory_stock_movements_created_by_id_39305fe4; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_movements_created_by_id_39305fe4 ON public.inventory_stock_movements USING btree (created_by_id);


--
-- Name: inventory_stock_movements_item_id_59326395; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_movements_item_id_59326395 ON public.inventory_stock_movements USING btree (item_id);


--
-- Name: inventory_stock_movements_organization_id_70fbfed2; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_movements_organization_id_70fbfed2 ON public.inventory_stock_movements USING btree (organization_id);


--
-- Name: inventory_stock_movements_related_movement_id_7fbb05c4; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_movements_related_movement_id_7fbb05c4 ON public.inventory_stock_movements USING btree (related_movement_id);


--
-- Name: inventory_stock_movements_warehouse_id_be57f00d; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_movements_warehouse_id_be57f00d ON public.inventory_stock_movements USING btree (warehouse_id);


--
-- Name: inventory_stock_organization_id_3bf70a35; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_organization_id_3bf70a35 ON public.inventory_stock USING btree (organization_id);


--
-- Name: inventory_stock_transfers_cancelled_by_id_accdfbf1; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_transfers_cancelled_by_id_accdfbf1 ON public.inventory_stock_transfers USING btree (cancelled_by_id);


--
-- Name: inventory_stock_transfers_completed_by_id_7ff74181; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_transfers_completed_by_id_7ff74181 ON public.inventory_stock_transfers USING btree (completed_by_id);


--
-- Name: inventory_stock_transfers_created_by_id_05426533; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_transfers_created_by_id_05426533 ON public.inventory_stock_transfers USING btree (created_by_id);


--
-- Name: inventory_stock_transfers_destination_warehouse_id_ad574fe0; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_transfers_destination_warehouse_id_ad574fe0 ON public.inventory_stock_transfers USING btree (destination_warehouse_id);


--
-- Name: inventory_stock_transfers_in_movement_id_b20b760f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_transfers_in_movement_id_b20b760f ON public.inventory_stock_transfers USING btree (in_movement_id);


--
-- Name: inventory_stock_transfers_item_id_8dc6e7fb; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_transfers_item_id_8dc6e7fb ON public.inventory_stock_transfers USING btree (item_id);


--
-- Name: inventory_stock_transfers_organization_id_6313ad76; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_transfers_organization_id_6313ad76 ON public.inventory_stock_transfers USING btree (organization_id);


--
-- Name: inventory_stock_transfers_out_movement_id_e9d2ff45; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_transfers_out_movement_id_e9d2ff45 ON public.inventory_stock_transfers USING btree (out_movement_id);


--
-- Name: inventory_stock_transfers_source_warehouse_id_45e0324a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_transfers_source_warehouse_id_45e0324a ON public.inventory_stock_transfers USING btree (source_warehouse_id);


--
-- Name: inventory_stock_warehouse_id_2fd6d240; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX inventory_stock_warehouse_id_2fd6d240 ON public.inventory_stock USING btree (warehouse_id);


--
-- Name: khata_adjus_organiz_00ad84_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_adjus_organiz_00ad84_idx ON public.khata_adjustments USING btree (organization_id, adjustment_type);


--
-- Name: khata_adjus_organiz_4ed90a_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_adjus_organiz_4ed90a_idx ON public.khata_adjustments USING btree (organization_id, party_type, party_id);


--
-- Name: khata_adjustments_created_by_id_ef33df1a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_adjustments_created_by_id_ef33df1a ON public.khata_adjustments USING btree (created_by_id);


--
-- Name: khata_adjustments_organization_id_14bdf5f8; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_adjustments_organization_id_14bdf5f8 ON public.khata_adjustments USING btree (organization_id);


--
-- Name: khata_adjustments_reversed_by_id_a3079d4c; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_adjustments_reversed_by_id_a3079d4c ON public.khata_adjustments USING btree (reversed_by_id);


--
-- Name: khata_adjustments_reverses_id_d7cf96a6; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_adjustments_reverses_id_d7cf96a6 ON public.khata_adjustments USING btree (reverses_id);


--
-- Name: khata_loan__organiz_41e263_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loan__organiz_41e263_idx ON public.khata_loan_repayments USING btree (organization_id, loan_id);


--
-- Name: khata_loan_documents_loan_id_941f6ada; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loan_documents_loan_id_941f6ada ON public.khata_loan_documents USING btree (loan_id);


--
-- Name: khata_loan_documents_organization_id_b774d8e6; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loan_documents_organization_id_b774d8e6 ON public.khata_loan_documents USING btree (organization_id);


--
-- Name: khata_loan_documents_uploaded_by_id_ccf1de50; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loan_documents_uploaded_by_id_ccf1de50 ON public.khata_loan_documents USING btree (uploaded_by_id);


--
-- Name: khata_loan_repayments_cancelled_by_id_9d95e859; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loan_repayments_cancelled_by_id_9d95e859 ON public.khata_loan_repayments USING btree (cancelled_by_id);


--
-- Name: khata_loan_repayments_loan_id_b600723f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loan_repayments_loan_id_b600723f ON public.khata_loan_repayments USING btree (loan_id);


--
-- Name: khata_loan_repayments_organization_id_3957d41d; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loan_repayments_organization_id_3957d41d ON public.khata_loan_repayments USING btree (organization_id);


--
-- Name: khata_loan_repayments_recorded_by_id_2f8b4b16; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loan_repayments_recorded_by_id_2f8b4b16 ON public.khata_loan_repayments USING btree (recorded_by_id);


--
-- Name: khata_loans_cancelled_by_id_c86feed0; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loans_cancelled_by_id_c86feed0 ON public.khata_loans USING btree (cancelled_by_id);


--
-- Name: khata_loans_created_by_id_900d3e41; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loans_created_by_id_900d3e41 ON public.khata_loans USING btree (created_by_id);


--
-- Name: khata_loans_organiz_5f2479_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loans_organiz_5f2479_idx ON public.khata_loans USING btree (organization_id, direction);


--
-- Name: khata_loans_organiz_ed9926_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loans_organiz_ed9926_idx ON public.khata_loans USING btree (organization_id, due_date);


--
-- Name: khata_loans_organiz_f6398d_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loans_organiz_f6398d_idx ON public.khata_loans USING btree (organization_id, status);


--
-- Name: khata_loans_organization_id_71ec0d62; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_loans_organization_id_71ec0d62 ON public.khata_loans USING btree (organization_id);


--
-- Name: khata_payme_organiz_201272_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_payme_organiz_201272_idx ON public.khata_payments USING btree (organization_id, payment_type);


--
-- Name: khata_payme_organiz_e53879_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_payme_organiz_e53879_idx ON public.khata_payments USING btree (organization_id, payment_date);


--
-- Name: khata_payments_cancelled_by_id_1973faed; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_payments_cancelled_by_id_1973faed ON public.khata_payments USING btree (cancelled_by_id);


--
-- Name: khata_payments_organization_id_bf0c09e4; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_payments_organization_id_bf0c09e4 ON public.khata_payments USING btree (organization_id);


--
-- Name: khata_payments_recorded_by_id_fdff15ac; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX khata_payments_recorded_by_id_fdff15ac ON public.khata_payments USING btree (recorded_by_id);


--
-- Name: login_histo_user_id_dc65a1_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX login_histo_user_id_dc65a1_idx ON public.login_history USING btree (user_id, login_at);


--
-- Name: login_histo_was_suc_834f00_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX login_histo_was_suc_834f00_idx ON public.login_history USING btree (was_successful, login_at);


--
-- Name: login_history_user_id_0eeaebb8; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX login_history_user_id_0eeaebb8 ON public.login_history USING btree (user_id);


--
-- Name: owner_actio_request_8e19e4_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX owner_actio_request_8e19e4_idx ON public.owner_action_otps USING btree (requested_by_id, action_code, target_id, used_at);


--
-- Name: owner_action_otps_requested_by_id_024abb61; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX owner_action_otps_requested_by_id_024abb61 ON public.owner_action_otps USING btree (requested_by_id);


--
-- Name: owner_action_otps_security_owner_id_d83733d3; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX owner_action_otps_security_owner_id_d83733d3 ON public.owner_action_otps USING btree (security_owner_id);


--
-- Name: owner_verif_action__e8c5e6_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX owner_verif_action__e8c5e6_idx ON public.owner_verification_log USING btree (action_code, created_at);


--
-- Name: owner_verification_log_requested_by_id_8d9f3ad3; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX owner_verification_log_requested_by_id_8d9f3ad3 ON public.owner_verification_log USING btree (requested_by_id);


--
-- Name: owner_verification_log_security_owner_id_c447bf94; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX owner_verification_log_security_owner_id_c447bf94 ON public.owner_verification_log USING btree (security_owner_id);


--
-- Name: password_re_user_id_9530b9_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX password_re_user_id_9530b9_idx ON public.password_reset_tokens USING btree (user_id, used_at);


--
-- Name: password_reset_tokens_token_hash_27f0c266_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX password_reset_tokens_token_hash_27f0c266_like ON public.password_reset_tokens USING btree (token_hash varchar_pattern_ops);


--
-- Name: password_reset_tokens_user_id_0aeaaad3; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX password_reset_tokens_user_id_0aeaaad3 ON public.password_reset_tokens USING btree (user_id);


--
-- Name: permissions_code_c5331a5c_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX permissions_code_c5331a5c_like ON public.permissions USING btree (code varchar_pattern_ops);


--
-- Name: purchase_it_organiz_691a0d_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_it_organiz_691a0d_idx ON public.purchase_items USING btree (organization_id, purchase_id);


--
-- Name: purchase_it_organiz_f5a7fc_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_it_organiz_f5a7fc_idx ON public.purchase_items USING btree (organization_id, item_id);


--
-- Name: purchase_items_item_id_6bf00cb3; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_items_item_id_6bf00cb3 ON public.purchase_items USING btree (item_id);


--
-- Name: purchase_items_organization_id_f14be07c; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_items_organization_id_f14be07c ON public.purchase_items USING btree (organization_id);


--
-- Name: purchase_items_purchase_id_9b867fa2; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_items_purchase_id_9b867fa2 ON public.purchase_items USING btree (purchase_id);


--
-- Name: purchase_or_organiz_22c3e1_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_or_organiz_22c3e1_idx ON public.purchase_orders USING btree (organization_id, payment_status);


--
-- Name: purchase_or_organiz_3932ae_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_or_organiz_3932ae_idx ON public.purchase_orders USING btree (organization_id, purchase_number);


--
-- Name: purchase_or_organiz_4b4157_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_or_organiz_4b4157_idx ON public.purchase_orders USING btree (organization_id, order_date);


--
-- Name: purchase_or_organiz_6d8f1f_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_or_organiz_6d8f1f_idx ON public.purchase_orders USING btree (organization_id, status);


--
-- Name: purchase_or_organiz_bf5864_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_or_organiz_bf5864_idx ON public.purchase_orders USING btree (organization_id, supplier_id);


--
-- Name: purchase_orders_cancelled_by_id_eff7eb9c; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_orders_cancelled_by_id_eff7eb9c ON public.purchase_orders USING btree (cancelled_by_id);


--
-- Name: purchase_orders_created_by_id_e9edd3e0; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_orders_created_by_id_e9edd3e0 ON public.purchase_orders USING btree (created_by_id);


--
-- Name: purchase_orders_organization_id_20d6ffe0; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_orders_organization_id_20d6ffe0 ON public.purchase_orders USING btree (organization_id);


--
-- Name: purchase_orders_supplier_id_ea68c110; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_orders_supplier_id_ea68c110 ON public.purchase_orders USING btree (supplier_id);


--
-- Name: purchase_orders_warehouse_id_69bf7efa; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_orders_warehouse_id_69bf7efa ON public.purchase_orders USING btree (warehouse_id);


--
-- Name: purchase_pa_organiz_31c64b_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_pa_organiz_31c64b_idx ON public.purchase_payments USING btree (organization_id, payment_date);


--
-- Name: purchase_pa_organiz_5000df_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_pa_organiz_5000df_idx ON public.purchase_payments USING btree (organization_id, purchase_id);


--
-- Name: purchase_payments_organization_id_9a90fb4e; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_payments_organization_id_9a90fb4e ON public.purchase_payments USING btree (organization_id);


--
-- Name: purchase_payments_purchase_id_085aa293; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_payments_purchase_id_085aa293 ON public.purchase_payments USING btree (purchase_id);


--
-- Name: purchase_payments_recorded_by_id_b095617a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_payments_recorded_by_id_b095617a ON public.purchase_payments USING btree (recorded_by_id);


--
-- Name: purchase_re_organiz_23add3_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_re_organiz_23add3_idx ON public.purchase_returns USING btree (organization_id, status);


--
-- Name: purchase_re_organiz_312510_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_re_organiz_312510_idx ON public.purchase_return_items USING btree (organization_id, purchase_return_id);


--
-- Name: purchase_re_organiz_5eed53_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_re_organiz_5eed53_idx ON public.purchase_return_items USING btree (organization_id, purchase_item_id);


--
-- Name: purchase_re_organiz_e21d0a_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_re_organiz_e21d0a_idx ON public.purchase_returns USING btree (organization_id, purchase_id);


--
-- Name: purchase_return_items_organization_id_aaf22aac; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_return_items_organization_id_aaf22aac ON public.purchase_return_items USING btree (organization_id);


--
-- Name: purchase_return_items_purchase_item_id_2c9baf8e; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_return_items_purchase_item_id_2c9baf8e ON public.purchase_return_items USING btree (purchase_item_id);


--
-- Name: purchase_return_items_purchase_return_id_b52cde4f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_return_items_purchase_return_id_b52cde4f ON public.purchase_return_items USING btree (purchase_return_id);


--
-- Name: purchase_return_items_stock_movement_id_67c68520; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_return_items_stock_movement_id_67c68520 ON public.purchase_return_items USING btree (stock_movement_id);


--
-- Name: purchase_returns_approved_by_id_7e1c4f17; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_returns_approved_by_id_7e1c4f17 ON public.purchase_returns USING btree (approved_by_id);


--
-- Name: purchase_returns_cancelled_by_id_6a1b1cb2; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_returns_cancelled_by_id_6a1b1cb2 ON public.purchase_returns USING btree (cancelled_by_id);


--
-- Name: purchase_returns_created_by_id_bba692e2; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_returns_created_by_id_bba692e2 ON public.purchase_returns USING btree (created_by_id);


--
-- Name: purchase_returns_organization_id_ae65ee34; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_returns_organization_id_ae65ee34 ON public.purchase_returns USING btree (organization_id);


--
-- Name: purchase_returns_processed_by_id_f48b3f84; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_returns_processed_by_id_f48b3f84 ON public.purchase_returns USING btree (processed_by_id);


--
-- Name: purchase_returns_purchase_id_0f3886ce; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_returns_purchase_id_0f3886ce ON public.purchase_returns USING btree (purchase_id);


--
-- Name: purchase_returns_supplier_id_48e9b048; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_returns_supplier_id_48e9b048 ON public.purchase_returns USING btree (supplier_id);


--
-- Name: purchase_su_organiz_9b9eaa_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_su_organiz_9b9eaa_idx ON public.purchase_supplier_bills USING btree (organization_id, is_active);


--
-- Name: purchase_su_organiz_fb2230_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_su_organiz_fb2230_idx ON public.purchase_supplier_bills USING btree (organization_id, purchase_id);


--
-- Name: purchase_supplier_bills_deleted_by_id_59a061ad; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_supplier_bills_deleted_by_id_59a061ad ON public.purchase_supplier_bills USING btree (deleted_by_id);


--
-- Name: purchase_supplier_bills_organization_id_8f236794; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_supplier_bills_organization_id_8f236794 ON public.purchase_supplier_bills USING btree (organization_id);


--
-- Name: purchase_supplier_bills_purchase_id_04aa1985; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_supplier_bills_purchase_id_04aa1985 ON public.purchase_supplier_bills USING btree (purchase_id);


--
-- Name: purchase_supplier_bills_replaced_by_id_77806598; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_supplier_bills_replaced_by_id_77806598 ON public.purchase_supplier_bills USING btree (replaced_by_id);


--
-- Name: purchase_supplier_bills_uploaded_by_id_049034cc; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX purchase_supplier_bills_uploaded_by_id_049034cc ON public.purchase_supplier_bills USING btree (uploaded_by_id);


--
-- Name: role_permissions_permission_id_ad343843; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX role_permissions_permission_id_ad343843 ON public.role_permissions USING btree (permission_id);


--
-- Name: role_permissions_role_id_216516f2; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX role_permissions_role_id_216516f2 ON public.role_permissions USING btree (role_id);


--
-- Name: roles_organization_id_4b873032; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX roles_organization_id_4b873032 ON public.roles USING btree (organization_id);


--
-- Name: sales_deliv_organiz_76eeaa_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_deliv_organiz_76eeaa_idx ON public.sales_deliveries USING btree (organization_id, sale_id);


--
-- Name: sales_deliveries_delivered_by_id_1f074efb; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_deliveries_delivered_by_id_1f074efb ON public.sales_deliveries USING btree (delivered_by_id);


--
-- Name: sales_deliveries_organization_id_79609549; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_deliveries_organization_id_79609549 ON public.sales_deliveries USING btree (organization_id);


--
-- Name: sales_deliveries_sale_id_1e8e21a2; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_deliveries_sale_id_1e8e21a2 ON public.sales_deliveries USING btree (sale_id);


--
-- Name: sales_deliveries_warehouse_id_36749b67; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_deliveries_warehouse_id_36749b67 ON public.sales_deliveries USING btree (warehouse_id);


--
-- Name: sales_delivery_items_delivery_id_493dd2b8; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_delivery_items_delivery_id_493dd2b8 ON public.sales_delivery_items USING btree (delivery_id);


--
-- Name: sales_delivery_items_organization_id_bef2b609; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_delivery_items_organization_id_bef2b609 ON public.sales_delivery_items USING btree (organization_id);


--
-- Name: sales_delivery_items_sales_item_id_1333673b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_delivery_items_sales_item_id_1333673b ON public.sales_delivery_items USING btree (sales_item_id);


--
-- Name: sales_docum_organiz_ef9f65_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_docum_organiz_ef9f65_idx ON public.sales_documents USING btree (organization_id, sale_id);


--
-- Name: sales_documents_organization_id_a4e030c1; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_documents_organization_id_a4e030c1 ON public.sales_documents USING btree (organization_id);


--
-- Name: sales_documents_sale_id_62ec5ec7; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_documents_sale_id_62ec5ec7 ON public.sales_documents USING btree (sale_id);


--
-- Name: sales_documents_sales_return_id_bb494dc0; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_documents_sales_return_id_bb494dc0 ON public.sales_documents USING btree (sales_return_id);


--
-- Name: sales_documents_uploaded_by_id_7670108b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_documents_uploaded_by_id_7670108b ON public.sales_documents USING btree (uploaded_by_id);


--
-- Name: sales_items_item_id_bd7b8782; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_items_item_id_bd7b8782 ON public.sales_items USING btree (item_id);


--
-- Name: sales_items_organiz_3dbd53_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_items_organiz_3dbd53_idx ON public.sales_items USING btree (organization_id, item_id);


--
-- Name: sales_items_organiz_7563c2_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_items_organiz_7563c2_idx ON public.sales_items USING btree (organization_id, sale_id);


--
-- Name: sales_items_organization_id_8da4f574; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_items_organization_id_8da4f574 ON public.sales_items USING btree (organization_id);


--
-- Name: sales_items_sale_id_7f2ac55a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_items_sale_id_7f2ac55a ON public.sales_items USING btree (sale_id);


--
-- Name: sales_order_organiz_196daf_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_order_organiz_196daf_idx ON public.sales_orders USING btree (organization_id, customer_id);


--
-- Name: sales_order_organiz_30f739_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_order_organiz_30f739_idx ON public.sales_orders USING btree (organization_id, payment_status);


--
-- Name: sales_order_organiz_95d7c2_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_order_organiz_95d7c2_idx ON public.sales_orders USING btree (organization_id, sale_date);


--
-- Name: sales_order_organiz_f54fe5_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_order_organiz_f54fe5_idx ON public.sales_orders USING btree (organization_id, status);


--
-- Name: sales_orders_cancelled_by_id_87abeb97; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_orders_cancelled_by_id_87abeb97 ON public.sales_orders USING btree (cancelled_by_id);


--
-- Name: sales_orders_confirmed_by_id_4d4f2aac; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_orders_confirmed_by_id_4d4f2aac ON public.sales_orders USING btree (confirmed_by_id);


--
-- Name: sales_orders_created_by_id_e682ebf4; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_orders_created_by_id_e682ebf4 ON public.sales_orders USING btree (created_by_id);


--
-- Name: sales_orders_customer_id_05ddd68a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_orders_customer_id_05ddd68a ON public.sales_orders USING btree (customer_id);


--
-- Name: sales_orders_organization_id_7fe65356; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_orders_organization_id_7fe65356 ON public.sales_orders USING btree (organization_id);


--
-- Name: sales_orders_warehouse_id_900c2a3b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_orders_warehouse_id_900c2a3b ON public.sales_orders USING btree (warehouse_id);


--
-- Name: sales_payme_organiz_ff3748_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_payme_organiz_ff3748_idx ON public.sales_payments USING btree (organization_id, sale_id);


--
-- Name: sales_payments_cancelled_by_id_1e1c2b6d; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_payments_cancelled_by_id_1e1c2b6d ON public.sales_payments USING btree (cancelled_by_id);


--
-- Name: sales_payments_organization_id_04a515e4; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_payments_organization_id_04a515e4 ON public.sales_payments USING btree (organization_id);


--
-- Name: sales_payments_recorded_by_id_c3a066f5; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_payments_recorded_by_id_c3a066f5 ON public.sales_payments USING btree (recorded_by_id);


--
-- Name: sales_payments_related_return_id_f5757594; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_payments_related_return_id_f5757594 ON public.sales_payments USING btree (related_return_id);


--
-- Name: sales_payments_sale_id_1a822bf0; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_payments_sale_id_1a822bf0 ON public.sales_payments USING btree (sale_id);


--
-- Name: sales_retur_organiz_0ac691_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_retur_organiz_0ac691_idx ON public.sales_returns USING btree (organization_id, status);


--
-- Name: sales_retur_organiz_64dfd8_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_retur_organiz_64dfd8_idx ON public.sales_returns USING btree (organization_id, sale_id);


--
-- Name: sales_return_items_item_id_ae64ecae; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_return_items_item_id_ae64ecae ON public.sales_return_items USING btree (item_id);


--
-- Name: sales_return_items_organization_id_9cbbd337; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_return_items_organization_id_9cbbd337 ON public.sales_return_items USING btree (organization_id);


--
-- Name: sales_return_items_sales_item_id_b38cacbe; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_return_items_sales_item_id_b38cacbe ON public.sales_return_items USING btree (sales_item_id);


--
-- Name: sales_return_items_sales_return_id_6771119b; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_return_items_sales_return_id_6771119b ON public.sales_return_items USING btree (sales_return_id);


--
-- Name: sales_returns_approved_by_id_be28552a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_returns_approved_by_id_be28552a ON public.sales_returns USING btree (approved_by_id);


--
-- Name: sales_returns_cancelled_by_id_14eefb99; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_returns_cancelled_by_id_14eefb99 ON public.sales_returns USING btree (cancelled_by_id);


--
-- Name: sales_returns_created_by_id_d9777c5f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_returns_created_by_id_d9777c5f ON public.sales_returns USING btree (created_by_id);


--
-- Name: sales_returns_customer_id_69790f91; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_returns_customer_id_69790f91 ON public.sales_returns USING btree (customer_id);


--
-- Name: sales_returns_organization_id_9543e8bc; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_returns_organization_id_9543e8bc ON public.sales_returns USING btree (organization_id);


--
-- Name: sales_returns_processed_by_id_ab7d62b6; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_returns_processed_by_id_ab7d62b6 ON public.sales_returns USING btree (processed_by_id);


--
-- Name: sales_returns_sale_id_cca06984; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX sales_returns_sale_id_cca06984 ON public.sales_returns USING btree (sale_id);


--
-- Name: settings_organization_id_b4958e36; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX settings_organization_id_b4958e36 ON public.settings USING btree (organization_id);


--
-- Name: suppliers_m_code_9f1e36_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_m_code_9f1e36_idx ON public.suppliers_materialcategory USING btree (code);


--
-- Name: suppliers_m_is_acti_d543d1_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_m_is_acti_d543d1_idx ON public.suppliers_materialcategory USING btree (is_active);


--
-- Name: suppliers_materialcategory_code_9d427413_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_materialcategory_code_9d427413_like ON public.suppliers_materialcategory USING btree (code varchar_pattern_ops);


--
-- Name: suppliers_materialcategory_organization_id_f7b84fba; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_materialcategory_organization_id_f7b84fba ON public.suppliers_materialcategory USING btree (organization_id);


--
-- Name: suppliers_materialcategory_parent_id_235170bc; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_materialcategory_parent_id_235170bc ON public.suppliers_materialcategory USING btree (parent_id);


--
-- Name: suppliers_s_expiry__fc2b55_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_expiry__fc2b55_idx ON public.suppliers_supplierdocument USING btree (expiry_date);


--
-- Name: suppliers_s_is_acti_513ff7_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_is_acti_513ff7_idx ON public.suppliers_suppliercategory USING btree (is_active);


--
-- Name: suppliers_s_organiz_52d803_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_organiz_52d803_idx ON public.suppliers_supplier USING btree (organization_id, mobile_primary);


--
-- Name: suppliers_s_organiz_600f84_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_organiz_600f84_idx ON public.suppliers_supplier USING btree (organization_id, company_name);


--
-- Name: suppliers_s_organiz_9b07ac_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_organiz_9b07ac_idx ON public.suppliers_supplier USING btree (organization_id, status);


--
-- Name: suppliers_s_organiz_9be8e8_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_organiz_9be8e8_idx ON public.suppliers_supplierdocument USING btree (organization_id, expiry_date);


--
-- Name: suppliers_s_organiz_a8cf37_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_organiz_a8cf37_idx ON public.suppliers_supplier USING btree (organization_id, ntn_number);


--
-- Name: suppliers_s_rating_8cb116_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_rating_8cb116_idx ON public.suppliers_supplier USING btree (rating);


--
-- Name: suppliers_s_status_e60785_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_status_e60785_idx ON public.suppliers_supplier USING btree (status);


--
-- Name: suppliers_s_supplie_a3a6a7_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_supplie_a3a6a7_idx ON public.suppliers_suppliermaterial USING btree (supplier_id, is_primary);


--
-- Name: suppliers_s_supplie_e45b69_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_s_supplie_e45b69_idx ON public.suppliers_supplierdocument USING btree (supplier_id, document_type);


--
-- Name: suppliers_supplier_blocked_by_id_4233eebc; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_supplier_blocked_by_id_4233eebc ON public.suppliers_supplier USING btree (blocked_by_id);


--
-- Name: suppliers_supplier_category_id_d09fb6ef; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_supplier_category_id_d09fb6ef ON public.suppliers_supplier USING btree (category_id);


--
-- Name: suppliers_supplier_created_by_id_6d4c0d43; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_supplier_created_by_id_6d4c0d43 ON public.suppliers_supplier USING btree (created_by_id);


--
-- Name: suppliers_supplier_deleted_by_id_ea8b0165; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_supplier_deleted_by_id_ea8b0165 ON public.suppliers_supplier USING btree (deleted_by_id);


--
-- Name: suppliers_supplier_organization_id_a48332fa; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_supplier_organization_id_a48332fa ON public.suppliers_supplier USING btree (organization_id);


--
-- Name: suppliers_supplier_supplier_code_b5f7d7dd_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_supplier_supplier_code_b5f7d7dd_like ON public.suppliers_supplier USING btree (supplier_code varchar_pattern_ops);


--
-- Name: suppliers_suppliercategory_organization_id_52cf5024; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_suppliercategory_organization_id_52cf5024 ON public.suppliers_suppliercategory USING btree (organization_id);


--
-- Name: suppliers_supplierdocument_organization_id_d0e3baf3; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_supplierdocument_organization_id_d0e3baf3 ON public.suppliers_supplierdocument USING btree (organization_id);


--
-- Name: suppliers_supplierdocument_supplier_id_46c46414; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_supplierdocument_supplier_id_46c46414 ON public.suppliers_supplierdocument USING btree (supplier_id);


--
-- Name: suppliers_supplierdocument_verified_by_id_b1f9decd; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_supplierdocument_verified_by_id_b1f9decd ON public.suppliers_supplierdocument USING btree (verified_by_id);


--
-- Name: suppliers_suppliermaterial_material_id_842db789; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_suppliermaterial_material_id_842db789 ON public.suppliers_suppliermaterial USING btree (material_id);


--
-- Name: suppliers_suppliermaterial_organization_id_657ee427; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_suppliermaterial_organization_id_657ee427 ON public.suppliers_suppliermaterial USING btree (organization_id);


--
-- Name: suppliers_suppliermaterial_supplier_id_ea5114d6; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX suppliers_suppliermaterial_supplier_id_ea5114d6 ON public.suppliers_suppliermaterial USING btree (supplier_id);


--
-- Name: token_blacklist_outstandingtoken_jti_hex_d9bdf6f7_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX token_blacklist_outstandingtoken_jti_hex_d9bdf6f7_like ON public.token_blacklist_outstandingtoken USING btree (jti varchar_pattern_ops);


--
-- Name: token_blacklist_outstandingtoken_user_id_83bc629a; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX token_blacklist_outstandingtoken_user_id_83bc629a ON public.token_blacklist_outstandingtoken USING btree (user_id);


--
-- Name: two_factor__user_id_c7c2f0_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX two_factor__user_id_c7c2f0_idx ON public.two_factor_otps USING btree (user_id, purpose, used_at);


--
-- Name: two_factor_backup_codes_user_id_c8282a51; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX two_factor_backup_codes_user_id_c8282a51 ON public.two_factor_backup_codes USING btree (user_id);


--
-- Name: two_factor_otps_user_id_2a9e9aca; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX two_factor_otps_user_id_2a9e9aca ON public.two_factor_otps USING btree (user_id);


--
-- Name: two_factor_trusted_devices_token_hash_3fa2d686_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX two_factor_trusted_devices_token_hash_3fa2d686_like ON public.two_factor_trusted_devices USING btree (token_hash varchar_pattern_ops);


--
-- Name: two_factor_trusted_devices_user_id_6894535f; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX two_factor_trusted_devices_user_id_6894535f ON public.two_factor_trusted_devices USING btree (user_id);


--
-- Name: uniq_customer_phone_per_org_active; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX uniq_customer_phone_per_org_active ON public.customers USING btree (organization_id, phone) WHERE (NOT is_deleted);


--
-- Name: uniq_employee_mobile_per_org_active; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX uniq_employee_mobile_per_org_active ON public.employees USING btree (organization_id, mobile) WHERE (NOT is_deleted);


--
-- Name: uniq_main_warehouse_per_org; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX uniq_main_warehouse_per_org ON public.warehouses USING btree (organization_id) WHERE is_main;


--
-- Name: uniq_supplier_mobile_per_org_active; Type: INDEX; Schema: public; Owner: postgres
--

CREATE UNIQUE INDEX uniq_supplier_mobile_per_org_active ON public.suppliers_supplier USING btree (organization_id, mobile_primary) WHERE ((NOT is_deleted) AND ((status)::text = 'active'::text));


--
-- Name: user_roles_role_id_816a4486; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX user_roles_role_id_816a4486 ON public.user_roles USING btree (role_id);


--
-- Name: user_roles_user_id_9d9f8dbb; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX user_roles_user_id_9d9f8dbb ON public.user_roles USING btree (user_id);


--
-- Name: user_sessio_user_id_ae2696_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX user_sessio_user_id_ae2696_idx ON public.user_sessions USING btree (user_id, revoked_at);


--
-- Name: user_sessions_refresh_token_jti_4d902984_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX user_sessions_refresh_token_jti_4d902984_like ON public.user_sessions USING btree (refresh_token_jti varchar_pattern_ops);


--
-- Name: user_sessions_user_id_43ce9642; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX user_sessions_user_id_43ce9642 ON public.user_sessions USING btree (user_id);


--
-- Name: users_email_4b85f2_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX users_email_4b85f2_idx ON public.users USING btree (email);


--
-- Name: users_organization_id_abe5d649; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX users_organization_id_abe5d649 ON public.users USING btree (organization_id);


--
-- Name: users_phone_2b77170a_like; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX users_phone_2b77170a_like ON public.users USING btree (phone varchar_pattern_ops);


--
-- Name: users_phone_af6883_idx; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX users_phone_af6883_idx ON public.users USING btree (phone);


--
-- Name: warehouses_organization_id_de9ab664; Type: INDEX; Schema: public; Owner: postgres
--

CREATE INDEX warehouses_organization_id_de9ab664 ON public.warehouses USING btree (organization_id);


--
-- Name: ix_realtime_subscription_entity; Type: INDEX; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE INDEX ix_realtime_subscription_entity ON realtime.subscription USING btree (entity);


--
-- Name: messages_inserted_at_topic_index; Type: INDEX; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE INDEX messages_inserted_at_topic_index ON ONLY realtime.messages USING btree (inserted_at DESC, topic) WHERE ((extension = 'broadcast'::text) AND (private IS TRUE));


--
-- Name: subscription_subscription_id_entity_filters_action_filter_selec; Type: INDEX; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE UNIQUE INDEX subscription_subscription_id_entity_filters_action_filter_selec ON realtime.subscription USING btree (subscription_id, entity, filters, action_filter, COALESCE(selected_columns, '{}'::text[]));


--
-- Name: bname; Type: INDEX; Schema: storage; Owner: supabase_storage_admin
--

CREATE UNIQUE INDEX bname ON storage.buckets USING btree (name);


--
-- Name: bucketid_objname; Type: INDEX; Schema: storage; Owner: supabase_storage_admin
--

CREATE UNIQUE INDEX bucketid_objname ON storage.objects USING btree (bucket_id, name);


--
-- Name: buckets_analytics_unique_name_idx; Type: INDEX; Schema: storage; Owner: supabase_storage_admin
--

CREATE UNIQUE INDEX buckets_analytics_unique_name_idx ON storage.buckets_analytics USING btree (name) WHERE (deleted_at IS NULL);


--
-- Name: idx_multipart_uploads_list; Type: INDEX; Schema: storage; Owner: supabase_storage_admin
--

CREATE INDEX idx_multipart_uploads_list ON storage.s3_multipart_uploads USING btree (bucket_id, key, created_at);


--
-- Name: idx_objects_bucket_id_name; Type: INDEX; Schema: storage; Owner: supabase_storage_admin
--

CREATE INDEX idx_objects_bucket_id_name ON storage.objects USING btree (bucket_id, name COLLATE "C");


--
-- Name: idx_objects_bucket_id_name_lower; Type: INDEX; Schema: storage; Owner: supabase_storage_admin
--

CREATE INDEX idx_objects_bucket_id_name_lower ON storage.objects USING btree (bucket_id, lower(name) COLLATE "C");


--
-- Name: name_prefix_search; Type: INDEX; Schema: storage; Owner: supabase_storage_admin
--

CREATE INDEX name_prefix_search ON storage.objects USING btree (name text_pattern_ops);


--
-- Name: vector_indexes_name_bucket_id_idx; Type: INDEX; Schema: storage; Owner: supabase_storage_admin
--

CREATE UNIQUE INDEX vector_indexes_name_bucket_id_idx ON storage.vector_indexes USING btree (name, bucket_id);


--
-- Name: subscription tr_check_filters; Type: TRIGGER; Schema: realtime; Owner: supabase_realtime_admin
--

CREATE TRIGGER tr_check_filters BEFORE INSERT OR UPDATE ON realtime.subscription FOR EACH ROW EXECUTE FUNCTION realtime.subscription_check_filters();


--
-- Name: buckets enforce_bucket_name_length_trigger; Type: TRIGGER; Schema: storage; Owner: supabase_storage_admin
--

CREATE TRIGGER enforce_bucket_name_length_trigger BEFORE INSERT OR UPDATE OF name ON storage.buckets FOR EACH ROW EXECUTE FUNCTION storage.enforce_bucket_name_length();


--
-- Name: buckets protect_buckets_delete; Type: TRIGGER; Schema: storage; Owner: supabase_storage_admin
--

CREATE TRIGGER protect_buckets_delete BEFORE DELETE ON storage.buckets FOR EACH STATEMENT EXECUTE FUNCTION storage.protect_delete();


--
-- Name: objects protect_objects_delete; Type: TRIGGER; Schema: storage; Owner: supabase_storage_admin
--

CREATE TRIGGER protect_objects_delete BEFORE DELETE ON storage.objects FOR EACH STATEMENT EXECUTE FUNCTION storage.protect_delete();


--
-- Name: objects update_objects_updated_at; Type: TRIGGER; Schema: storage; Owner: supabase_storage_admin
--

CREATE TRIGGER update_objects_updated_at BEFORE UPDATE ON storage.objects FOR EACH ROW EXECUTE FUNCTION storage.update_updated_at_column();


--
-- Name: identities identities_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.identities
    ADD CONSTRAINT identities_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- Name: mfa_amr_claims mfa_amr_claims_session_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.mfa_amr_claims
    ADD CONSTRAINT mfa_amr_claims_session_id_fkey FOREIGN KEY (session_id) REFERENCES auth.sessions(id) ON DELETE CASCADE;


--
-- Name: mfa_challenges mfa_challenges_auth_factor_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.mfa_challenges
    ADD CONSTRAINT mfa_challenges_auth_factor_id_fkey FOREIGN KEY (factor_id) REFERENCES auth.mfa_factors(id) ON DELETE CASCADE;


--
-- Name: mfa_factors mfa_factors_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.mfa_factors
    ADD CONSTRAINT mfa_factors_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- Name: oauth_authorizations oauth_authorizations_client_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_authorizations
    ADD CONSTRAINT oauth_authorizations_client_id_fkey FOREIGN KEY (client_id) REFERENCES auth.oauth_clients(id) ON DELETE CASCADE;


--
-- Name: oauth_authorizations oauth_authorizations_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_authorizations
    ADD CONSTRAINT oauth_authorizations_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- Name: oauth_consents oauth_consents_client_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_consents
    ADD CONSTRAINT oauth_consents_client_id_fkey FOREIGN KEY (client_id) REFERENCES auth.oauth_clients(id) ON DELETE CASCADE;


--
-- Name: oauth_consents oauth_consents_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.oauth_consents
    ADD CONSTRAINT oauth_consents_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- Name: one_time_tokens one_time_tokens_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.one_time_tokens
    ADD CONSTRAINT one_time_tokens_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- Name: refresh_tokens refresh_tokens_session_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.refresh_tokens
    ADD CONSTRAINT refresh_tokens_session_id_fkey FOREIGN KEY (session_id) REFERENCES auth.sessions(id) ON DELETE CASCADE;


--
-- Name: saml_providers saml_providers_sso_provider_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.saml_providers
    ADD CONSTRAINT saml_providers_sso_provider_id_fkey FOREIGN KEY (sso_provider_id) REFERENCES auth.sso_providers(id) ON DELETE CASCADE;


--
-- Name: saml_relay_states saml_relay_states_flow_state_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.saml_relay_states
    ADD CONSTRAINT saml_relay_states_flow_state_id_fkey FOREIGN KEY (flow_state_id) REFERENCES auth.flow_state(id) ON DELETE CASCADE;


--
-- Name: saml_relay_states saml_relay_states_sso_provider_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.saml_relay_states
    ADD CONSTRAINT saml_relay_states_sso_provider_id_fkey FOREIGN KEY (sso_provider_id) REFERENCES auth.sso_providers(id) ON DELETE CASCADE;


--
-- Name: sessions sessions_oauth_client_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.sessions
    ADD CONSTRAINT sessions_oauth_client_id_fkey FOREIGN KEY (oauth_client_id) REFERENCES auth.oauth_clients(id) ON DELETE CASCADE;


--
-- Name: sessions sessions_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.sessions
    ADD CONSTRAINT sessions_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- Name: sso_domains sso_domains_sso_provider_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.sso_domains
    ADD CONSTRAINT sso_domains_sso_provider_id_fkey FOREIGN KEY (sso_provider_id) REFERENCES auth.sso_providers(id) ON DELETE CASCADE;


--
-- Name: webauthn_challenges webauthn_challenges_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.webauthn_challenges
    ADD CONSTRAINT webauthn_challenges_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- Name: webauthn_credentials webauthn_credentials_user_id_fkey; Type: FK CONSTRAINT; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE ONLY auth.webauthn_credentials
    ADD CONSTRAINT webauthn_credentials_user_id_fkey FOREIGN KEY (user_id) REFERENCES auth.users(id) ON DELETE CASCADE;


--
-- Name: audit_logs audit_logs_actor_id_303d1495_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_actor_id_303d1495_fk_users_id FOREIGN KEY (actor_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: audit_logs audit_logs_organization_id_5333c1ef_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.audit_logs
    ADD CONSTRAINT audit_logs_organization_id_5333c1ef_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_group_permissions auth_group_permissio_permission_id_84c5c92e_fk_auth_perm; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissio_permission_id_84c5c92e_fk_auth_perm FOREIGN KEY (permission_id) REFERENCES public.auth_permission(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_group_permissions auth_group_permissions_group_id_b120cbf9_fk_auth_group_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_group_permissions
    ADD CONSTRAINT auth_group_permissions_group_id_b120cbf9_fk_auth_group_id FOREIGN KEY (group_id) REFERENCES public.auth_group(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: auth_permission auth_permission_content_type_id_2f476e4b_fk_django_co; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.auth_permission
    ADD CONSTRAINT auth_permission_content_type_id_2f476e4b_fk_django_co FOREIGN KEY (content_type_id) REFERENCES public.django_content_type(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: customers customers_created_by_id_3d0160f2_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_created_by_id_3d0160f2_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: customers customers_deleted_by_id_840984e4_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_deleted_by_id_840984e4_fk_users_id FOREIGN KEY (deleted_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: customers customers_organization_id_7cb69820_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.customers
    ADD CONSTRAINT customers_organization_id_7cb69820_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: django_admin_log django_admin_log_content_type_id_c4bce8eb_fk_django_co; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_content_type_id_c4bce8eb_fk_django_co FOREIGN KEY (content_type_id) REFERENCES public.django_content_type(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: django_admin_log django_admin_log_user_id_c564eba6_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.django_admin_log
    ADD CONSTRAINT django_admin_log_user_id_c564eba6_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: drafts drafts_organization_id_0a962d93_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.drafts
    ADD CONSTRAINT drafts_organization_id_0a962d93_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: drafts drafts_user_id_1ed55e52_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.drafts
    ADD CONSTRAINT drafts_user_id_1ed55e52_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_advances employee_advances_cancelled_by_id_4ee8b205_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_advances
    ADD CONSTRAINT employee_advances_cancelled_by_id_4ee8b205_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_advances employee_advances_employee_id_7d5a0c83_fk_employees_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_advances
    ADD CONSTRAINT employee_advances_employee_id_7d5a0c83_fk_employees_id FOREIGN KEY (employee_id) REFERENCES public.employees(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_advances employee_advances_organization_id_d700d0c3_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_advances
    ADD CONSTRAINT employee_advances_organization_id_d700d0c3_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_advances employee_advances_recorded_by_id_5999e6ad_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_advances
    ADD CONSTRAINT employee_advances_recorded_by_id_5999e6ad_fk_users_id FOREIGN KEY (recorded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_attendance employee_attendance_created_by_id_5a1ac76c_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_attendance
    ADD CONSTRAINT employee_attendance_created_by_id_5a1ac76c_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_attendance employee_attendance_employee_id_d9440ea4_fk_employees_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_attendance
    ADD CONSTRAINT employee_attendance_employee_id_d9440ea4_fk_employees_id FOREIGN KEY (employee_id) REFERENCES public.employees(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_attendance employee_attendance_organization_id_db6d9844_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_attendance
    ADD CONSTRAINT employee_attendance_organization_id_db6d9844_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_departments employee_departments_organization_id_7ff270ac_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_departments
    ADD CONSTRAINT employee_departments_organization_id_7ff270ac_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_designations employee_designation_organization_id_0526369b_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_designations
    ADD CONSTRAINT employee_designation_organization_id_0526369b_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_documents employee_documents_employee_id_16f2abfe_fk_employees_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_documents
    ADD CONSTRAINT employee_documents_employee_id_16f2abfe_fk_employees_id FOREIGN KEY (employee_id) REFERENCES public.employees(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_documents employee_documents_organization_id_54b02b0f_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_documents
    ADD CONSTRAINT employee_documents_organization_id_54b02b0f_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_documents employee_documents_uploaded_by_id_f67b60e7_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_documents
    ADD CONSTRAINT employee_documents_uploaded_by_id_f67b60e7_fk_users_id FOREIGN KEY (uploaded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_ledger_entries employee_ledger_entr_advance_id_eb2d74e1_fk_employee_; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_ledger_entries
    ADD CONSTRAINT employee_ledger_entr_advance_id_eb2d74e1_fk_employee_ FOREIGN KEY (advance_id) REFERENCES public.employee_advances(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_ledger_entries employee_ledger_entr_organization_id_0fca9b0a_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_ledger_entries
    ADD CONSTRAINT employee_ledger_entr_organization_id_0fca9b0a_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_ledger_entries employee_ledger_entries_cancelled_by_id_a02769fc_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_ledger_entries
    ADD CONSTRAINT employee_ledger_entries_cancelled_by_id_a02769fc_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_ledger_entries employee_ledger_entries_employee_id_48768f7f_fk_employees_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_ledger_entries
    ADD CONSTRAINT employee_ledger_entries_employee_id_48768f7f_fk_employees_id FOREIGN KEY (employee_id) REFERENCES public.employees(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employee_ledger_entries employee_ledger_entries_recorded_by_id_92d3bc6d_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employee_ledger_entries
    ADD CONSTRAINT employee_ledger_entries_recorded_by_id_92d3bc6d_fk_users_id FOREIGN KEY (recorded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employees employees_created_by_id_d79086df_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_created_by_id_d79086df_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employees employees_deleted_by_id_874d1cb9_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_deleted_by_id_874d1cb9_fk_users_id FOREIGN KEY (deleted_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employees employees_department_id_e0a596e3_fk_employee_departments_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_department_id_e0a596e3_fk_employee_departments_id FOREIGN KEY (department_id) REFERENCES public.employee_departments(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employees employees_designation_id_a28644df_fk_employee_designations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_designation_id_a28644df_fk_employee_designations_id FOREIGN KEY (designation_id) REFERENCES public.employee_designations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employees employees_organization_id_824bbc8a_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_organization_id_824bbc8a_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: employees employees_supervisor_id_e169347b_fk_employees_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.employees
    ADD CONSTRAINT employees_supervisor_id_e169347b_fk_employees_id FOREIGN KEY (supervisor_id) REFERENCES public.employees(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: goods_receipt_items goods_receipt_items_goods_receipt_id_2a6c68f4_fk_goods_rec; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipt_items
    ADD CONSTRAINT goods_receipt_items_goods_receipt_id_2a6c68f4_fk_goods_rec FOREIGN KEY (goods_receipt_id) REFERENCES public.goods_receipts(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: goods_receipt_items goods_receipt_items_organization_id_fd151d96_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipt_items
    ADD CONSTRAINT goods_receipt_items_organization_id_fd151d96_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: goods_receipt_items goods_receipt_items_purchase_item_id_d9360bb0_fk_purchase_; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipt_items
    ADD CONSTRAINT goods_receipt_items_purchase_item_id_d9360bb0_fk_purchase_ FOREIGN KEY (purchase_item_id) REFERENCES public.purchase_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: goods_receipt_items goods_receipt_items_stock_movement_id_f275abda_fk_inventory; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipt_items
    ADD CONSTRAINT goods_receipt_items_stock_movement_id_f275abda_fk_inventory FOREIGN KEY (stock_movement_id) REFERENCES public.inventory_stock_movements(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: goods_receipts goods_receipts_organization_id_8c648826_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipts
    ADD CONSTRAINT goods_receipts_organization_id_8c648826_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: goods_receipts goods_receipts_purchase_id_617118ca_fk_purchase_orders_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipts
    ADD CONSTRAINT goods_receipts_purchase_id_617118ca_fk_purchase_orders_id FOREIGN KEY (purchase_id) REFERENCES public.purchase_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: goods_receipts goods_receipts_received_by_id_83909ec0_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipts
    ADD CONSTRAINT goods_receipts_received_by_id_83909ec0_fk_users_id FOREIGN KEY (received_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: goods_receipts goods_receipts_supplier_id_9a14b9af_fk_suppliers_supplier_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.goods_receipts
    ADD CONSTRAINT goods_receipts_supplier_id_9a14b9af_fk_suppliers_supplier_id FOREIGN KEY (supplier_id) REFERENCES public.suppliers_supplier(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_items inventory_items_category_id_12ebef3a_fk_suppliers; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_items
    ADD CONSTRAINT inventory_items_category_id_12ebef3a_fk_suppliers FOREIGN KEY (category_id) REFERENCES public.suppliers_materialcategory(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_items inventory_items_created_by_id_158b7d5f_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_items
    ADD CONSTRAINT inventory_items_created_by_id_158b7d5f_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_items inventory_items_deleted_by_id_2bada78c_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_items
    ADD CONSTRAINT inventory_items_deleted_by_id_2bada78c_fk_users_id FOREIGN KEY (deleted_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_items inventory_items_organization_id_122d2227_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_items
    ADD CONSTRAINT inventory_items_organization_id_122d2227_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock inventory_stock_item_id_51ef1040_fk_inventory_items_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock
    ADD CONSTRAINT inventory_stock_item_id_51ef1040_fk_inventory_items_id FOREIGN KEY (item_id) REFERENCES public.inventory_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_movements inventory_stock_move_item_id_59326395_fk_inventory; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_movements
    ADD CONSTRAINT inventory_stock_move_item_id_59326395_fk_inventory FOREIGN KEY (item_id) REFERENCES public.inventory_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_movements inventory_stock_move_organization_id_70fbfed2_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_movements
    ADD CONSTRAINT inventory_stock_move_organization_id_70fbfed2_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_movements inventory_stock_move_related_movement_id_7fbb05c4_fk_inventory; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_movements
    ADD CONSTRAINT inventory_stock_move_related_movement_id_7fbb05c4_fk_inventory FOREIGN KEY (related_movement_id) REFERENCES public.inventory_stock_movements(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_movements inventory_stock_move_warehouse_id_be57f00d_fk_warehouse; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_movements
    ADD CONSTRAINT inventory_stock_move_warehouse_id_be57f00d_fk_warehouse FOREIGN KEY (warehouse_id) REFERENCES public.warehouses(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_movements inventory_stock_movements_created_by_id_39305fe4_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_movements
    ADD CONSTRAINT inventory_stock_movements_created_by_id_39305fe4_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock inventory_stock_organization_id_3bf70a35_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock
    ADD CONSTRAINT inventory_stock_organization_id_3bf70a35_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_transfers inventory_stock_tran_destination_warehous_ad574fe0_fk_warehouse; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_tran_destination_warehous_ad574fe0_fk_warehouse FOREIGN KEY (destination_warehouse_id) REFERENCES public.warehouses(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_transfers inventory_stock_tran_in_movement_id_b20b760f_fk_inventory; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_tran_in_movement_id_b20b760f_fk_inventory FOREIGN KEY (in_movement_id) REFERENCES public.inventory_stock_movements(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_transfers inventory_stock_tran_item_id_8dc6e7fb_fk_inventory; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_tran_item_id_8dc6e7fb_fk_inventory FOREIGN KEY (item_id) REFERENCES public.inventory_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_transfers inventory_stock_tran_organization_id_6313ad76_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_tran_organization_id_6313ad76_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_transfers inventory_stock_tran_out_movement_id_e9d2ff45_fk_inventory; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_tran_out_movement_id_e9d2ff45_fk_inventory FOREIGN KEY (out_movement_id) REFERENCES public.inventory_stock_movements(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_transfers inventory_stock_tran_source_warehouse_id_45e0324a_fk_warehouse; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_tran_source_warehouse_id_45e0324a_fk_warehouse FOREIGN KEY (source_warehouse_id) REFERENCES public.warehouses(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_transfers inventory_stock_transfers_cancelled_by_id_accdfbf1_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_transfers_cancelled_by_id_accdfbf1_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_transfers inventory_stock_transfers_completed_by_id_7ff74181_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_transfers_completed_by_id_7ff74181_fk_users_id FOREIGN KEY (completed_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock_transfers inventory_stock_transfers_created_by_id_05426533_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock_transfers
    ADD CONSTRAINT inventory_stock_transfers_created_by_id_05426533_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: inventory_stock inventory_stock_warehouse_id_2fd6d240_fk_warehouses_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.inventory_stock
    ADD CONSTRAINT inventory_stock_warehouse_id_2fd6d240_fk_warehouses_id FOREIGN KEY (warehouse_id) REFERENCES public.warehouses(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_adjustments khata_adjustments_created_by_id_ef33df1a_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_adjustments
    ADD CONSTRAINT khata_adjustments_created_by_id_ef33df1a_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_adjustments khata_adjustments_organization_id_14bdf5f8_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_adjustments
    ADD CONSTRAINT khata_adjustments_organization_id_14bdf5f8_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_adjustments khata_adjustments_reversed_by_id_a3079d4c_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_adjustments
    ADD CONSTRAINT khata_adjustments_reversed_by_id_a3079d4c_fk_users_id FOREIGN KEY (reversed_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_adjustments khata_adjustments_reverses_id_d7cf96a6_fk_khata_adjustments_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_adjustments
    ADD CONSTRAINT khata_adjustments_reverses_id_d7cf96a6_fk_khata_adjustments_id FOREIGN KEY (reverses_id) REFERENCES public.khata_adjustments(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loan_documents khata_loan_documents_loan_id_941f6ada_fk_khata_loans_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loan_documents
    ADD CONSTRAINT khata_loan_documents_loan_id_941f6ada_fk_khata_loans_id FOREIGN KEY (loan_id) REFERENCES public.khata_loans(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loan_documents khata_loan_documents_organization_id_b774d8e6_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loan_documents
    ADD CONSTRAINT khata_loan_documents_organization_id_b774d8e6_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loan_documents khata_loan_documents_uploaded_by_id_ccf1de50_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loan_documents
    ADD CONSTRAINT khata_loan_documents_uploaded_by_id_ccf1de50_fk_users_id FOREIGN KEY (uploaded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loan_repayments khata_loan_repayment_organization_id_3957d41d_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loan_repayments
    ADD CONSTRAINT khata_loan_repayment_organization_id_3957d41d_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loan_repayments khata_loan_repayments_cancelled_by_id_9d95e859_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loan_repayments
    ADD CONSTRAINT khata_loan_repayments_cancelled_by_id_9d95e859_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loan_repayments khata_loan_repayments_loan_id_b600723f_fk_khata_loans_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loan_repayments
    ADD CONSTRAINT khata_loan_repayments_loan_id_b600723f_fk_khata_loans_id FOREIGN KEY (loan_id) REFERENCES public.khata_loans(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loan_repayments khata_loan_repayments_recorded_by_id_2f8b4b16_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loan_repayments
    ADD CONSTRAINT khata_loan_repayments_recorded_by_id_2f8b4b16_fk_users_id FOREIGN KEY (recorded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loans khata_loans_cancelled_by_id_c86feed0_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loans
    ADD CONSTRAINT khata_loans_cancelled_by_id_c86feed0_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loans khata_loans_created_by_id_900d3e41_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loans
    ADD CONSTRAINT khata_loans_created_by_id_900d3e41_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_loans khata_loans_organization_id_71ec0d62_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_loans
    ADD CONSTRAINT khata_loans_organization_id_71ec0d62_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_payments khata_payments_cancelled_by_id_1973faed_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_payments
    ADD CONSTRAINT khata_payments_cancelled_by_id_1973faed_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_payments khata_payments_organization_id_bf0c09e4_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_payments
    ADD CONSTRAINT khata_payments_organization_id_bf0c09e4_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: khata_payments khata_payments_recorded_by_id_fdff15ac_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.khata_payments
    ADD CONSTRAINT khata_payments_recorded_by_id_fdff15ac_fk_users_id FOREIGN KEY (recorded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: login_history login_history_session_id_0188a6f0_fk_user_sessions_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.login_history
    ADD CONSTRAINT login_history_session_id_0188a6f0_fk_user_sessions_id FOREIGN KEY (session_id) REFERENCES public.user_sessions(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: login_history login_history_user_id_0eeaebb8_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.login_history
    ADD CONSTRAINT login_history_user_id_0eeaebb8_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: owner_action_otps owner_action_otps_requested_by_id_024abb61_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.owner_action_otps
    ADD CONSTRAINT owner_action_otps_requested_by_id_024abb61_fk_users_id FOREIGN KEY (requested_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: owner_action_otps owner_action_otps_security_owner_id_d83733d3_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.owner_action_otps
    ADD CONSTRAINT owner_action_otps_security_owner_id_d83733d3_fk_users_id FOREIGN KEY (security_owner_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: owner_verification_log owner_verification_log_requested_by_id_8d9f3ad3_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.owner_verification_log
    ADD CONSTRAINT owner_verification_log_requested_by_id_8d9f3ad3_fk_users_id FOREIGN KEY (requested_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: owner_verification_log owner_verification_log_security_owner_id_c447bf94_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.owner_verification_log
    ADD CONSTRAINT owner_verification_log_security_owner_id_c447bf94_fk_users_id FOREIGN KEY (security_owner_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: password_reset_tokens password_reset_tokens_user_id_0aeaaad3_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.password_reset_tokens
    ADD CONSTRAINT password_reset_tokens_user_id_0aeaaad3_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_items purchase_items_item_id_6bf00cb3_fk_inventory_items_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_items
    ADD CONSTRAINT purchase_items_item_id_6bf00cb3_fk_inventory_items_id FOREIGN KEY (item_id) REFERENCES public.inventory_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_items purchase_items_organization_id_f14be07c_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_items
    ADD CONSTRAINT purchase_items_organization_id_f14be07c_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_items purchase_items_purchase_id_9b867fa2_fk_purchase_orders_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_items
    ADD CONSTRAINT purchase_items_purchase_id_9b867fa2_fk_purchase_orders_id FOREIGN KEY (purchase_id) REFERENCES public.purchase_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_orders purchase_orders_cancelled_by_id_eff7eb9c_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_orders
    ADD CONSTRAINT purchase_orders_cancelled_by_id_eff7eb9c_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_orders purchase_orders_created_by_id_e9edd3e0_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_orders
    ADD CONSTRAINT purchase_orders_created_by_id_e9edd3e0_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_orders purchase_orders_organization_id_20d6ffe0_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_orders
    ADD CONSTRAINT purchase_orders_organization_id_20d6ffe0_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_orders purchase_orders_supplier_id_ea68c110_fk_suppliers_supplier_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_orders
    ADD CONSTRAINT purchase_orders_supplier_id_ea68c110_fk_suppliers_supplier_id FOREIGN KEY (supplier_id) REFERENCES public.suppliers_supplier(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_orders purchase_orders_warehouse_id_69bf7efa_fk_warehouses_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_orders
    ADD CONSTRAINT purchase_orders_warehouse_id_69bf7efa_fk_warehouses_id FOREIGN KEY (warehouse_id) REFERENCES public.warehouses(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_payments purchase_payments_organization_id_9a90fb4e_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_payments
    ADD CONSTRAINT purchase_payments_organization_id_9a90fb4e_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_payments purchase_payments_purchase_id_085aa293_fk_purchase_orders_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_payments
    ADD CONSTRAINT purchase_payments_purchase_id_085aa293_fk_purchase_orders_id FOREIGN KEY (purchase_id) REFERENCES public.purchase_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_payments purchase_payments_recorded_by_id_b095617a_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_payments
    ADD CONSTRAINT purchase_payments_recorded_by_id_b095617a_fk_users_id FOREIGN KEY (recorded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_return_items purchase_return_item_organization_id_aaf22aac_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_return_items
    ADD CONSTRAINT purchase_return_item_organization_id_aaf22aac_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_return_items purchase_return_item_purchase_item_id_2c9baf8e_fk_purchase_; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_return_items
    ADD CONSTRAINT purchase_return_item_purchase_item_id_2c9baf8e_fk_purchase_ FOREIGN KEY (purchase_item_id) REFERENCES public.purchase_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_return_items purchase_return_item_purchase_return_id_b52cde4f_fk_purchase_; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_return_items
    ADD CONSTRAINT purchase_return_item_purchase_return_id_b52cde4f_fk_purchase_ FOREIGN KEY (purchase_return_id) REFERENCES public.purchase_returns(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_return_items purchase_return_item_stock_movement_id_67c68520_fk_inventory; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_return_items
    ADD CONSTRAINT purchase_return_item_stock_movement_id_67c68520_fk_inventory FOREIGN KEY (stock_movement_id) REFERENCES public.inventory_stock_movements(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_returns purchase_returns_approved_by_id_7e1c4f17_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_returns
    ADD CONSTRAINT purchase_returns_approved_by_id_7e1c4f17_fk_users_id FOREIGN KEY (approved_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_returns purchase_returns_cancelled_by_id_6a1b1cb2_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_returns
    ADD CONSTRAINT purchase_returns_cancelled_by_id_6a1b1cb2_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_returns purchase_returns_created_by_id_bba692e2_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_returns
    ADD CONSTRAINT purchase_returns_created_by_id_bba692e2_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_returns purchase_returns_organization_id_ae65ee34_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_returns
    ADD CONSTRAINT purchase_returns_organization_id_ae65ee34_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_returns purchase_returns_processed_by_id_f48b3f84_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_returns
    ADD CONSTRAINT purchase_returns_processed_by_id_f48b3f84_fk_users_id FOREIGN KEY (processed_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_returns purchase_returns_purchase_id_0f3886ce_fk_purchase_orders_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_returns
    ADD CONSTRAINT purchase_returns_purchase_id_0f3886ce_fk_purchase_orders_id FOREIGN KEY (purchase_id) REFERENCES public.purchase_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_returns purchase_returns_supplier_id_48e9b048_fk_suppliers_supplier_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_returns
    ADD CONSTRAINT purchase_returns_supplier_id_48e9b048_fk_suppliers_supplier_id FOREIGN KEY (supplier_id) REFERENCES public.suppliers_supplier(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_supplier_bills purchase_supplier_bi_organization_id_8f236794_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_supplier_bills
    ADD CONSTRAINT purchase_supplier_bi_organization_id_8f236794_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_supplier_bills purchase_supplier_bi_purchase_id_04aa1985_fk_purchase_; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_supplier_bills
    ADD CONSTRAINT purchase_supplier_bi_purchase_id_04aa1985_fk_purchase_ FOREIGN KEY (purchase_id) REFERENCES public.purchase_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_supplier_bills purchase_supplier_bi_replaced_by_id_77806598_fk_purchase_; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_supplier_bills
    ADD CONSTRAINT purchase_supplier_bi_replaced_by_id_77806598_fk_purchase_ FOREIGN KEY (replaced_by_id) REFERENCES public.purchase_supplier_bills(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_supplier_bills purchase_supplier_bills_deleted_by_id_59a061ad_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_supplier_bills
    ADD CONSTRAINT purchase_supplier_bills_deleted_by_id_59a061ad_fk_users_id FOREIGN KEY (deleted_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: purchase_supplier_bills purchase_supplier_bills_uploaded_by_id_049034cc_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.purchase_supplier_bills
    ADD CONSTRAINT purchase_supplier_bills_uploaded_by_id_049034cc_fk_users_id FOREIGN KEY (uploaded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: role_permissions role_permissions_permission_id_ad343843_fk_permissions_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.role_permissions
    ADD CONSTRAINT role_permissions_permission_id_ad343843_fk_permissions_id FOREIGN KEY (permission_id) REFERENCES public.permissions(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: role_permissions role_permissions_role_id_216516f2_fk_roles_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.role_permissions
    ADD CONSTRAINT role_permissions_role_id_216516f2_fk_roles_id FOREIGN KEY (role_id) REFERENCES public.roles(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: roles roles_organization_id_4b873032_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.roles
    ADD CONSTRAINT roles_organization_id_4b873032_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_deliveries sales_deliveries_delivered_by_id_1f074efb_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_deliveries
    ADD CONSTRAINT sales_deliveries_delivered_by_id_1f074efb_fk_users_id FOREIGN KEY (delivered_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_deliveries sales_deliveries_organization_id_79609549_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_deliveries
    ADD CONSTRAINT sales_deliveries_organization_id_79609549_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_deliveries sales_deliveries_sale_id_1e8e21a2_fk_sales_orders_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_deliveries
    ADD CONSTRAINT sales_deliveries_sale_id_1e8e21a2_fk_sales_orders_id FOREIGN KEY (sale_id) REFERENCES public.sales_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_deliveries sales_deliveries_warehouse_id_36749b67_fk_warehouses_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_deliveries
    ADD CONSTRAINT sales_deliveries_warehouse_id_36749b67_fk_warehouses_id FOREIGN KEY (warehouse_id) REFERENCES public.warehouses(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_delivery_items sales_delivery_items_delivery_id_493dd2b8_fk_sales_del; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_delivery_items
    ADD CONSTRAINT sales_delivery_items_delivery_id_493dd2b8_fk_sales_del FOREIGN KEY (delivery_id) REFERENCES public.sales_deliveries(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_delivery_items sales_delivery_items_organization_id_bef2b609_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_delivery_items
    ADD CONSTRAINT sales_delivery_items_organization_id_bef2b609_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_delivery_items sales_delivery_items_sales_item_id_1333673b_fk_sales_items_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_delivery_items
    ADD CONSTRAINT sales_delivery_items_sales_item_id_1333673b_fk_sales_items_id FOREIGN KEY (sales_item_id) REFERENCES public.sales_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_documents sales_documents_organization_id_a4e030c1_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_documents
    ADD CONSTRAINT sales_documents_organization_id_a4e030c1_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_documents sales_documents_sale_id_62ec5ec7_fk_sales_orders_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_documents
    ADD CONSTRAINT sales_documents_sale_id_62ec5ec7_fk_sales_orders_id FOREIGN KEY (sale_id) REFERENCES public.sales_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_documents sales_documents_sales_return_id_bb494dc0_fk_sales_returns_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_documents
    ADD CONSTRAINT sales_documents_sales_return_id_bb494dc0_fk_sales_returns_id FOREIGN KEY (sales_return_id) REFERENCES public.sales_returns(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_documents sales_documents_uploaded_by_id_7670108b_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_documents
    ADD CONSTRAINT sales_documents_uploaded_by_id_7670108b_fk_users_id FOREIGN KEY (uploaded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_items sales_items_item_id_bd7b8782_fk_inventory_items_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_items
    ADD CONSTRAINT sales_items_item_id_bd7b8782_fk_inventory_items_id FOREIGN KEY (item_id) REFERENCES public.inventory_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_items sales_items_organization_id_8da4f574_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_items
    ADD CONSTRAINT sales_items_organization_id_8da4f574_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_items sales_items_sale_id_7f2ac55a_fk_sales_orders_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_items
    ADD CONSTRAINT sales_items_sale_id_7f2ac55a_fk_sales_orders_id FOREIGN KEY (sale_id) REFERENCES public.sales_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_orders sales_orders_cancelled_by_id_87abeb97_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_orders
    ADD CONSTRAINT sales_orders_cancelled_by_id_87abeb97_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_orders sales_orders_confirmed_by_id_4d4f2aac_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_orders
    ADD CONSTRAINT sales_orders_confirmed_by_id_4d4f2aac_fk_users_id FOREIGN KEY (confirmed_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_orders sales_orders_created_by_id_e682ebf4_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_orders
    ADD CONSTRAINT sales_orders_created_by_id_e682ebf4_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_orders sales_orders_customer_id_05ddd68a_fk_customers_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_orders
    ADD CONSTRAINT sales_orders_customer_id_05ddd68a_fk_customers_id FOREIGN KEY (customer_id) REFERENCES public.customers(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_orders sales_orders_organization_id_7fe65356_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_orders
    ADD CONSTRAINT sales_orders_organization_id_7fe65356_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_orders sales_orders_warehouse_id_900c2a3b_fk_warehouses_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_orders
    ADD CONSTRAINT sales_orders_warehouse_id_900c2a3b_fk_warehouses_id FOREIGN KEY (warehouse_id) REFERENCES public.warehouses(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_payments sales_payments_cancelled_by_id_1e1c2b6d_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_payments
    ADD CONSTRAINT sales_payments_cancelled_by_id_1e1c2b6d_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_payments sales_payments_organization_id_04a515e4_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_payments
    ADD CONSTRAINT sales_payments_organization_id_04a515e4_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_payments sales_payments_recorded_by_id_c3a066f5_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_payments
    ADD CONSTRAINT sales_payments_recorded_by_id_c3a066f5_fk_users_id FOREIGN KEY (recorded_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_payments sales_payments_related_return_id_f5757594_fk_sales_returns_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_payments
    ADD CONSTRAINT sales_payments_related_return_id_f5757594_fk_sales_returns_id FOREIGN KEY (related_return_id) REFERENCES public.sales_returns(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_payments sales_payments_sale_id_1a822bf0_fk_sales_orders_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_payments
    ADD CONSTRAINT sales_payments_sale_id_1a822bf0_fk_sales_orders_id FOREIGN KEY (sale_id) REFERENCES public.sales_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_return_items sales_return_items_item_id_ae64ecae_fk_inventory_items_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_return_items
    ADD CONSTRAINT sales_return_items_item_id_ae64ecae_fk_inventory_items_id FOREIGN KEY (item_id) REFERENCES public.inventory_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_return_items sales_return_items_organization_id_9cbbd337_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_return_items
    ADD CONSTRAINT sales_return_items_organization_id_9cbbd337_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_return_items sales_return_items_sales_item_id_b38cacbe_fk_sales_items_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_return_items
    ADD CONSTRAINT sales_return_items_sales_item_id_b38cacbe_fk_sales_items_id FOREIGN KEY (sales_item_id) REFERENCES public.sales_items(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_return_items sales_return_items_sales_return_id_6771119b_fk_sales_returns_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_return_items
    ADD CONSTRAINT sales_return_items_sales_return_id_6771119b_fk_sales_returns_id FOREIGN KEY (sales_return_id) REFERENCES public.sales_returns(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_returns sales_returns_approved_by_id_be28552a_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_returns
    ADD CONSTRAINT sales_returns_approved_by_id_be28552a_fk_users_id FOREIGN KEY (approved_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_returns sales_returns_cancelled_by_id_14eefb99_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_returns
    ADD CONSTRAINT sales_returns_cancelled_by_id_14eefb99_fk_users_id FOREIGN KEY (cancelled_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_returns sales_returns_created_by_id_d9777c5f_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_returns
    ADD CONSTRAINT sales_returns_created_by_id_d9777c5f_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_returns sales_returns_customer_id_69790f91_fk_customers_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_returns
    ADD CONSTRAINT sales_returns_customer_id_69790f91_fk_customers_id FOREIGN KEY (customer_id) REFERENCES public.customers(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_returns sales_returns_organization_id_9543e8bc_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_returns
    ADD CONSTRAINT sales_returns_organization_id_9543e8bc_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_returns sales_returns_processed_by_id_ab7d62b6_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_returns
    ADD CONSTRAINT sales_returns_processed_by_id_ab7d62b6_fk_users_id FOREIGN KEY (processed_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: sales_returns sales_returns_sale_id_cca06984_fk_sales_orders_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.sales_returns
    ADD CONSTRAINT sales_returns_sale_id_cca06984_fk_sales_orders_id FOREIGN KEY (sale_id) REFERENCES public.sales_orders(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: settings settings_organization_id_b4958e36_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.settings
    ADD CONSTRAINT settings_organization_id_b4958e36_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_materialcategory suppliers_materialca_organization_id_f7b84fba_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_materialcategory
    ADD CONSTRAINT suppliers_materialca_organization_id_f7b84fba_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_materialcategory suppliers_materialca_parent_id_235170bc_fk_suppliers; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_materialcategory
    ADD CONSTRAINT suppliers_materialca_parent_id_235170bc_fk_suppliers FOREIGN KEY (parent_id) REFERENCES public.suppliers_materialcategory(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_supplier suppliers_supplier_blocked_by_id_4233eebc_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplier
    ADD CONSTRAINT suppliers_supplier_blocked_by_id_4233eebc_fk_users_id FOREIGN KEY (blocked_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_supplier suppliers_supplier_category_id_d09fb6ef_fk_suppliers; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplier
    ADD CONSTRAINT suppliers_supplier_category_id_d09fb6ef_fk_suppliers FOREIGN KEY (category_id) REFERENCES public.suppliers_suppliercategory(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_supplier suppliers_supplier_created_by_id_6d4c0d43_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplier
    ADD CONSTRAINT suppliers_supplier_created_by_id_6d4c0d43_fk_users_id FOREIGN KEY (created_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_supplier suppliers_supplier_deleted_by_id_ea8b0165_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplier
    ADD CONSTRAINT suppliers_supplier_deleted_by_id_ea8b0165_fk_users_id FOREIGN KEY (deleted_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_supplier suppliers_supplier_organization_id_a48332fa_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplier
    ADD CONSTRAINT suppliers_supplier_organization_id_a48332fa_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_suppliercategory suppliers_supplierca_organization_id_52cf5024_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_suppliercategory
    ADD CONSTRAINT suppliers_supplierca_organization_id_52cf5024_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_supplierdocument suppliers_supplierdo_organization_id_d0e3baf3_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplierdocument
    ADD CONSTRAINT suppliers_supplierdo_organization_id_d0e3baf3_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_supplierdocument suppliers_supplierdo_supplier_id_46c46414_fk_suppliers; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplierdocument
    ADD CONSTRAINT suppliers_supplierdo_supplier_id_46c46414_fk_suppliers FOREIGN KEY (supplier_id) REFERENCES public.suppliers_supplier(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_supplierdocument suppliers_supplierdocument_verified_by_id_b1f9decd_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_supplierdocument
    ADD CONSTRAINT suppliers_supplierdocument_verified_by_id_b1f9decd_fk_users_id FOREIGN KEY (verified_by_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_suppliermaterial suppliers_supplierma_material_id_842db789_fk_suppliers; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_suppliermaterial
    ADD CONSTRAINT suppliers_supplierma_material_id_842db789_fk_suppliers FOREIGN KEY (material_id) REFERENCES public.suppliers_materialcategory(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_suppliermaterial suppliers_supplierma_organization_id_657ee427_fk_organizat; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_suppliermaterial
    ADD CONSTRAINT suppliers_supplierma_organization_id_657ee427_fk_organizat FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: suppliers_suppliermaterial suppliers_supplierma_supplier_id_ea5114d6_fk_suppliers; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.suppliers_suppliermaterial
    ADD CONSTRAINT suppliers_supplierma_supplier_id_ea5114d6_fk_suppliers FOREIGN KEY (supplier_id) REFERENCES public.suppliers_supplier(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: token_blacklist_blacklistedtoken token_blacklist_blacklistedtoken_token_id_3cc7fe56_fk; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.token_blacklist_blacklistedtoken
    ADD CONSTRAINT token_blacklist_blacklistedtoken_token_id_3cc7fe56_fk FOREIGN KEY (token_id) REFERENCES public.token_blacklist_outstandingtoken(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: token_blacklist_outstandingtoken token_blacklist_outstandingtoken_user_id_83bc629a_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.token_blacklist_outstandingtoken
    ADD CONSTRAINT token_blacklist_outstandingtoken_user_id_83bc629a_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: two_factor_auth two_factor_auth_user_id_263c9112_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_auth
    ADD CONSTRAINT two_factor_auth_user_id_263c9112_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: two_factor_backup_codes two_factor_backup_codes_user_id_c8282a51_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_backup_codes
    ADD CONSTRAINT two_factor_backup_codes_user_id_c8282a51_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: two_factor_otps two_factor_otps_user_id_2a9e9aca_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_otps
    ADD CONSTRAINT two_factor_otps_user_id_2a9e9aca_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: two_factor_trusted_devices two_factor_trusted_devices_user_id_6894535f_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.two_factor_trusted_devices
    ADD CONSTRAINT two_factor_trusted_devices_user_id_6894535f_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: user_roles user_roles_role_id_816a4486_fk_roles_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_roles
    ADD CONSTRAINT user_roles_role_id_816a4486_fk_roles_id FOREIGN KEY (role_id) REFERENCES public.roles(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: user_roles user_roles_user_id_9d9f8dbb_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_roles
    ADD CONSTRAINT user_roles_user_id_9d9f8dbb_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: user_sessions user_sessions_user_id_43ce9642_fk_users_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.user_sessions
    ADD CONSTRAINT user_sessions_user_id_43ce9642_fk_users_id FOREIGN KEY (user_id) REFERENCES public.users(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: users users_organization_id_abe5d649_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT users_organization_id_abe5d649_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: warehouses warehouses_organization_id_de9ab664_fk_organizations_id; Type: FK CONSTRAINT; Schema: public; Owner: postgres
--

ALTER TABLE ONLY public.warehouses
    ADD CONSTRAINT warehouses_organization_id_de9ab664_fk_organizations_id FOREIGN KEY (organization_id) REFERENCES public.organizations(id) DEFERRABLE INITIALLY DEFERRED;


--
-- Name: objects objects_bucketId_fkey; Type: FK CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.objects
    ADD CONSTRAINT "objects_bucketId_fkey" FOREIGN KEY (bucket_id) REFERENCES storage.buckets(id);


--
-- Name: s3_multipart_uploads s3_multipart_uploads_bucket_id_fkey; Type: FK CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.s3_multipart_uploads
    ADD CONSTRAINT s3_multipart_uploads_bucket_id_fkey FOREIGN KEY (bucket_id) REFERENCES storage.buckets(id);


--
-- Name: s3_multipart_uploads_parts s3_multipart_uploads_parts_bucket_id_fkey; Type: FK CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.s3_multipart_uploads_parts
    ADD CONSTRAINT s3_multipart_uploads_parts_bucket_id_fkey FOREIGN KEY (bucket_id) REFERENCES storage.buckets(id);


--
-- Name: s3_multipart_uploads_parts s3_multipart_uploads_parts_upload_id_fkey; Type: FK CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.s3_multipart_uploads_parts
    ADD CONSTRAINT s3_multipart_uploads_parts_upload_id_fkey FOREIGN KEY (upload_id) REFERENCES storage.s3_multipart_uploads(id) ON DELETE CASCADE;


--
-- Name: vector_indexes vector_indexes_bucket_id_fkey; Type: FK CONSTRAINT; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE ONLY storage.vector_indexes
    ADD CONSTRAINT vector_indexes_bucket_id_fkey FOREIGN KEY (bucket_id) REFERENCES storage.buckets_vectors(id);


--
-- Name: audit_log_entries; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.audit_log_entries ENABLE ROW LEVEL SECURITY;

--
-- Name: flow_state; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.flow_state ENABLE ROW LEVEL SECURITY;

--
-- Name: identities; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.identities ENABLE ROW LEVEL SECURITY;

--
-- Name: instances; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.instances ENABLE ROW LEVEL SECURITY;

--
-- Name: mfa_amr_claims; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.mfa_amr_claims ENABLE ROW LEVEL SECURITY;

--
-- Name: mfa_challenges; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.mfa_challenges ENABLE ROW LEVEL SECURITY;

--
-- Name: mfa_factors; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.mfa_factors ENABLE ROW LEVEL SECURITY;

--
-- Name: one_time_tokens; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.one_time_tokens ENABLE ROW LEVEL SECURITY;

--
-- Name: refresh_tokens; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.refresh_tokens ENABLE ROW LEVEL SECURITY;

--
-- Name: saml_providers; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.saml_providers ENABLE ROW LEVEL SECURITY;

--
-- Name: saml_relay_states; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.saml_relay_states ENABLE ROW LEVEL SECURITY;

--
-- Name: schema_migrations; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.schema_migrations ENABLE ROW LEVEL SECURITY;

--
-- Name: sessions; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.sessions ENABLE ROW LEVEL SECURITY;

--
-- Name: sso_domains; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.sso_domains ENABLE ROW LEVEL SECURITY;

--
-- Name: sso_providers; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.sso_providers ENABLE ROW LEVEL SECURITY;

--
-- Name: users; Type: ROW SECURITY; Schema: auth; Owner: supabase_auth_admin
--

ALTER TABLE auth.users ENABLE ROW LEVEL SECURITY;

--
-- Name: messages; Type: ROW SECURITY; Schema: realtime; Owner: supabase_realtime_admin
--

ALTER TABLE realtime.messages ENABLE ROW LEVEL SECURITY;

--
-- Name: buckets; Type: ROW SECURITY; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE storage.buckets ENABLE ROW LEVEL SECURITY;

--
-- Name: buckets_analytics; Type: ROW SECURITY; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE storage.buckets_analytics ENABLE ROW LEVEL SECURITY;

--
-- Name: buckets_vectors; Type: ROW SECURITY; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE storage.buckets_vectors ENABLE ROW LEVEL SECURITY;

--
-- Name: migrations; Type: ROW SECURITY; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE storage.migrations ENABLE ROW LEVEL SECURITY;

--
-- Name: objects; Type: ROW SECURITY; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE storage.objects ENABLE ROW LEVEL SECURITY;

--
-- Name: s3_multipart_uploads; Type: ROW SECURITY; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE storage.s3_multipart_uploads ENABLE ROW LEVEL SECURITY;

--
-- Name: s3_multipart_uploads_parts; Type: ROW SECURITY; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE storage.s3_multipart_uploads_parts ENABLE ROW LEVEL SECURITY;

--
-- Name: vector_indexes; Type: ROW SECURITY; Schema: storage; Owner: supabase_storage_admin
--

ALTER TABLE storage.vector_indexes ENABLE ROW LEVEL SECURITY;

--
-- Name: supabase_realtime; Type: PUBLICATION; Schema: -; Owner: postgres
--

CREATE PUBLICATION supabase_realtime WITH (publish = 'insert, update, delete, truncate');


ALTER PUBLICATION supabase_realtime OWNER TO postgres;

--
-- Name: SCHEMA auth; Type: ACL; Schema: -; Owner: supabase_admin
--

GRANT USAGE ON SCHEMA auth TO anon;
GRANT USAGE ON SCHEMA auth TO authenticated;
GRANT USAGE ON SCHEMA auth TO service_role;
GRANT ALL ON SCHEMA auth TO supabase_auth_admin;
GRANT ALL ON SCHEMA auth TO dashboard_user;
GRANT USAGE ON SCHEMA auth TO postgres;


--
-- Name: SCHEMA extensions; Type: ACL; Schema: -; Owner: postgres
--

GRANT USAGE ON SCHEMA extensions TO anon;
GRANT USAGE ON SCHEMA extensions TO authenticated;
GRANT USAGE ON SCHEMA extensions TO service_role;
GRANT ALL ON SCHEMA extensions TO dashboard_user;


--
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: pg_database_owner
--

GRANT USAGE ON SCHEMA public TO postgres;
GRANT USAGE ON SCHEMA public TO anon;
GRANT USAGE ON SCHEMA public TO authenticated;
GRANT USAGE ON SCHEMA public TO service_role;


--
-- Name: SCHEMA realtime; Type: ACL; Schema: -; Owner: supabase_admin
--

GRANT USAGE ON SCHEMA realtime TO postgres WITH GRANT OPTION;
GRANT USAGE ON SCHEMA realtime TO anon;
GRANT USAGE ON SCHEMA realtime TO service_role;
GRANT ALL ON SCHEMA realtime TO supabase_realtime_admin WITH GRANT OPTION;
GRANT USAGE ON SCHEMA realtime TO authenticated;


--
-- Name: SCHEMA storage; Type: ACL; Schema: -; Owner: supabase_admin
--

GRANT USAGE ON SCHEMA storage TO postgres WITH GRANT OPTION;
GRANT USAGE ON SCHEMA storage TO anon;
GRANT USAGE ON SCHEMA storage TO authenticated;
GRANT USAGE ON SCHEMA storage TO service_role;
GRANT ALL ON SCHEMA storage TO supabase_storage_admin WITH GRANT OPTION;
GRANT ALL ON SCHEMA storage TO dashboard_user;


--
-- Name: SCHEMA vault; Type: ACL; Schema: -; Owner: supabase_admin
--

GRANT USAGE ON SCHEMA vault TO postgres WITH GRANT OPTION;
GRANT USAGE ON SCHEMA vault TO service_role;


--
-- Name: FUNCTION email(); Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON FUNCTION auth.email() TO dashboard_user;


--
-- Name: FUNCTION jwt(); Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON FUNCTION auth.jwt() TO postgres;
GRANT ALL ON FUNCTION auth.jwt() TO dashboard_user;


--
-- Name: FUNCTION role(); Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON FUNCTION auth.role() TO dashboard_user;


--
-- Name: FUNCTION uid(); Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON FUNCTION auth.uid() TO dashboard_user;


--
-- Name: FUNCTION armor(bytea); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.armor(bytea) FROM postgres;
GRANT ALL ON FUNCTION extensions.armor(bytea) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.armor(bytea) TO dashboard_user;


--
-- Name: FUNCTION armor(bytea, text[], text[]); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.armor(bytea, text[], text[]) FROM postgres;
GRANT ALL ON FUNCTION extensions.armor(bytea, text[], text[]) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.armor(bytea, text[], text[]) TO dashboard_user;


--
-- Name: FUNCTION crypt(text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.crypt(text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.crypt(text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.crypt(text, text) TO dashboard_user;


--
-- Name: FUNCTION dearmor(text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.dearmor(text) FROM postgres;
GRANT ALL ON FUNCTION extensions.dearmor(text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.dearmor(text) TO dashboard_user;


--
-- Name: FUNCTION decrypt(bytea, bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.decrypt(bytea, bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.decrypt(bytea, bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.decrypt(bytea, bytea, text) TO dashboard_user;


--
-- Name: FUNCTION decrypt_iv(bytea, bytea, bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.decrypt_iv(bytea, bytea, bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.decrypt_iv(bytea, bytea, bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.decrypt_iv(bytea, bytea, bytea, text) TO dashboard_user;


--
-- Name: FUNCTION digest(bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.digest(bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.digest(bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.digest(bytea, text) TO dashboard_user;


--
-- Name: FUNCTION digest(text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.digest(text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.digest(text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.digest(text, text) TO dashboard_user;


--
-- Name: FUNCTION encrypt(bytea, bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.encrypt(bytea, bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.encrypt(bytea, bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.encrypt(bytea, bytea, text) TO dashboard_user;


--
-- Name: FUNCTION encrypt_iv(bytea, bytea, bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.encrypt_iv(bytea, bytea, bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.encrypt_iv(bytea, bytea, bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.encrypt_iv(bytea, bytea, bytea, text) TO dashboard_user;


--
-- Name: FUNCTION gen_random_bytes(integer); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.gen_random_bytes(integer) FROM postgres;
GRANT ALL ON FUNCTION extensions.gen_random_bytes(integer) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.gen_random_bytes(integer) TO dashboard_user;


--
-- Name: FUNCTION gen_random_uuid(); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.gen_random_uuid() FROM postgres;
GRANT ALL ON FUNCTION extensions.gen_random_uuid() TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.gen_random_uuid() TO dashboard_user;


--
-- Name: FUNCTION gen_salt(text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.gen_salt(text) FROM postgres;
GRANT ALL ON FUNCTION extensions.gen_salt(text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.gen_salt(text) TO dashboard_user;


--
-- Name: FUNCTION gen_salt(text, integer); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.gen_salt(text, integer) FROM postgres;
GRANT ALL ON FUNCTION extensions.gen_salt(text, integer) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.gen_salt(text, integer) TO dashboard_user;


--
-- Name: FUNCTION grant_pg_cron_access(); Type: ACL; Schema: extensions; Owner: supabase_admin
--

REVOKE ALL ON FUNCTION extensions.grant_pg_cron_access() FROM supabase_admin;
GRANT ALL ON FUNCTION extensions.grant_pg_cron_access() TO supabase_admin WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.grant_pg_cron_access() TO dashboard_user;


--
-- Name: FUNCTION grant_pg_graphql_access(); Type: ACL; Schema: extensions; Owner: supabase_admin
--

GRANT ALL ON FUNCTION extensions.grant_pg_graphql_access() TO postgres WITH GRANT OPTION;


--
-- Name: FUNCTION grant_pg_net_access(); Type: ACL; Schema: extensions; Owner: supabase_admin
--

REVOKE ALL ON FUNCTION extensions.grant_pg_net_access() FROM supabase_admin;
GRANT ALL ON FUNCTION extensions.grant_pg_net_access() TO supabase_admin WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.grant_pg_net_access() TO dashboard_user;


--
-- Name: FUNCTION hmac(bytea, bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.hmac(bytea, bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.hmac(bytea, bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.hmac(bytea, bytea, text) TO dashboard_user;


--
-- Name: FUNCTION hmac(text, text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.hmac(text, text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.hmac(text, text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.hmac(text, text, text) TO dashboard_user;


--
-- Name: FUNCTION pg_stat_statements(showtext boolean, OUT userid oid, OUT dbid oid, OUT toplevel boolean, OUT queryid bigint, OUT query text, OUT plans bigint, OUT total_plan_time double precision, OUT min_plan_time double precision, OUT max_plan_time double precision, OUT mean_plan_time double precision, OUT stddev_plan_time double precision, OUT calls bigint, OUT total_exec_time double precision, OUT min_exec_time double precision, OUT max_exec_time double precision, OUT mean_exec_time double precision, OUT stddev_exec_time double precision, OUT rows bigint, OUT shared_blks_hit bigint, OUT shared_blks_read bigint, OUT shared_blks_dirtied bigint, OUT shared_blks_written bigint, OUT local_blks_hit bigint, OUT local_blks_read bigint, OUT local_blks_dirtied bigint, OUT local_blks_written bigint, OUT temp_blks_read bigint, OUT temp_blks_written bigint, OUT shared_blk_read_time double precision, OUT shared_blk_write_time double precision, OUT local_blk_read_time double precision, OUT local_blk_write_time double precision, OUT temp_blk_read_time double precision, OUT temp_blk_write_time double precision, OUT wal_records bigint, OUT wal_fpi bigint, OUT wal_bytes numeric, OUT jit_functions bigint, OUT jit_generation_time double precision, OUT jit_inlining_count bigint, OUT jit_inlining_time double precision, OUT jit_optimization_count bigint, OUT jit_optimization_time double precision, OUT jit_emission_count bigint, OUT jit_emission_time double precision, OUT jit_deform_count bigint, OUT jit_deform_time double precision, OUT stats_since timestamp with time zone, OUT minmax_stats_since timestamp with time zone); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pg_stat_statements(showtext boolean, OUT userid oid, OUT dbid oid, OUT toplevel boolean, OUT queryid bigint, OUT query text, OUT plans bigint, OUT total_plan_time double precision, OUT min_plan_time double precision, OUT max_plan_time double precision, OUT mean_plan_time double precision, OUT stddev_plan_time double precision, OUT calls bigint, OUT total_exec_time double precision, OUT min_exec_time double precision, OUT max_exec_time double precision, OUT mean_exec_time double precision, OUT stddev_exec_time double precision, OUT rows bigint, OUT shared_blks_hit bigint, OUT shared_blks_read bigint, OUT shared_blks_dirtied bigint, OUT shared_blks_written bigint, OUT local_blks_hit bigint, OUT local_blks_read bigint, OUT local_blks_dirtied bigint, OUT local_blks_written bigint, OUT temp_blks_read bigint, OUT temp_blks_written bigint, OUT shared_blk_read_time double precision, OUT shared_blk_write_time double precision, OUT local_blk_read_time double precision, OUT local_blk_write_time double precision, OUT temp_blk_read_time double precision, OUT temp_blk_write_time double precision, OUT wal_records bigint, OUT wal_fpi bigint, OUT wal_bytes numeric, OUT jit_functions bigint, OUT jit_generation_time double precision, OUT jit_inlining_count bigint, OUT jit_inlining_time double precision, OUT jit_optimization_count bigint, OUT jit_optimization_time double precision, OUT jit_emission_count bigint, OUT jit_emission_time double precision, OUT jit_deform_count bigint, OUT jit_deform_time double precision, OUT stats_since timestamp with time zone, OUT minmax_stats_since timestamp with time zone) FROM postgres;
GRANT ALL ON FUNCTION extensions.pg_stat_statements(showtext boolean, OUT userid oid, OUT dbid oid, OUT toplevel boolean, OUT queryid bigint, OUT query text, OUT plans bigint, OUT total_plan_time double precision, OUT min_plan_time double precision, OUT max_plan_time double precision, OUT mean_plan_time double precision, OUT stddev_plan_time double precision, OUT calls bigint, OUT total_exec_time double precision, OUT min_exec_time double precision, OUT max_exec_time double precision, OUT mean_exec_time double precision, OUT stddev_exec_time double precision, OUT rows bigint, OUT shared_blks_hit bigint, OUT shared_blks_read bigint, OUT shared_blks_dirtied bigint, OUT shared_blks_written bigint, OUT local_blks_hit bigint, OUT local_blks_read bigint, OUT local_blks_dirtied bigint, OUT local_blks_written bigint, OUT temp_blks_read bigint, OUT temp_blks_written bigint, OUT shared_blk_read_time double precision, OUT shared_blk_write_time double precision, OUT local_blk_read_time double precision, OUT local_blk_write_time double precision, OUT temp_blk_read_time double precision, OUT temp_blk_write_time double precision, OUT wal_records bigint, OUT wal_fpi bigint, OUT wal_bytes numeric, OUT jit_functions bigint, OUT jit_generation_time double precision, OUT jit_inlining_count bigint, OUT jit_inlining_time double precision, OUT jit_optimization_count bigint, OUT jit_optimization_time double precision, OUT jit_emission_count bigint, OUT jit_emission_time double precision, OUT jit_deform_count bigint, OUT jit_deform_time double precision, OUT stats_since timestamp with time zone, OUT minmax_stats_since timestamp with time zone) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pg_stat_statements(showtext boolean, OUT userid oid, OUT dbid oid, OUT toplevel boolean, OUT queryid bigint, OUT query text, OUT plans bigint, OUT total_plan_time double precision, OUT min_plan_time double precision, OUT max_plan_time double precision, OUT mean_plan_time double precision, OUT stddev_plan_time double precision, OUT calls bigint, OUT total_exec_time double precision, OUT min_exec_time double precision, OUT max_exec_time double precision, OUT mean_exec_time double precision, OUT stddev_exec_time double precision, OUT rows bigint, OUT shared_blks_hit bigint, OUT shared_blks_read bigint, OUT shared_blks_dirtied bigint, OUT shared_blks_written bigint, OUT local_blks_hit bigint, OUT local_blks_read bigint, OUT local_blks_dirtied bigint, OUT local_blks_written bigint, OUT temp_blks_read bigint, OUT temp_blks_written bigint, OUT shared_blk_read_time double precision, OUT shared_blk_write_time double precision, OUT local_blk_read_time double precision, OUT local_blk_write_time double precision, OUT temp_blk_read_time double precision, OUT temp_blk_write_time double precision, OUT wal_records bigint, OUT wal_fpi bigint, OUT wal_bytes numeric, OUT jit_functions bigint, OUT jit_generation_time double precision, OUT jit_inlining_count bigint, OUT jit_inlining_time double precision, OUT jit_optimization_count bigint, OUT jit_optimization_time double precision, OUT jit_emission_count bigint, OUT jit_emission_time double precision, OUT jit_deform_count bigint, OUT jit_deform_time double precision, OUT stats_since timestamp with time zone, OUT minmax_stats_since timestamp with time zone) TO dashboard_user;


--
-- Name: FUNCTION pg_stat_statements_info(OUT dealloc bigint, OUT stats_reset timestamp with time zone); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pg_stat_statements_info(OUT dealloc bigint, OUT stats_reset timestamp with time zone) FROM postgres;
GRANT ALL ON FUNCTION extensions.pg_stat_statements_info(OUT dealloc bigint, OUT stats_reset timestamp with time zone) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pg_stat_statements_info(OUT dealloc bigint, OUT stats_reset timestamp with time zone) TO dashboard_user;


--
-- Name: FUNCTION pg_stat_statements_reset(userid oid, dbid oid, queryid bigint, minmax_only boolean); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pg_stat_statements_reset(userid oid, dbid oid, queryid bigint, minmax_only boolean) FROM postgres;
GRANT ALL ON FUNCTION extensions.pg_stat_statements_reset(userid oid, dbid oid, queryid bigint, minmax_only boolean) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pg_stat_statements_reset(userid oid, dbid oid, queryid bigint, minmax_only boolean) TO dashboard_user;


--
-- Name: FUNCTION pgp_armor_headers(text, OUT key text, OUT value text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_armor_headers(text, OUT key text, OUT value text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_armor_headers(text, OUT key text, OUT value text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_armor_headers(text, OUT key text, OUT value text) TO dashboard_user;


--
-- Name: FUNCTION pgp_key_id(bytea); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_key_id(bytea) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_key_id(bytea) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_key_id(bytea) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_decrypt(bytea, bytea); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_decrypt(bytea, bytea) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt(bytea, bytea) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt(bytea, bytea) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_decrypt(bytea, bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_decrypt(bytea, bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt(bytea, bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt(bytea, bytea, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_decrypt(bytea, bytea, text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_decrypt(bytea, bytea, text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt(bytea, bytea, text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt(bytea, bytea, text, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_decrypt_bytea(bytea, bytea); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_decrypt_bytea(bytea, bytea) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt_bytea(bytea, bytea) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt_bytea(bytea, bytea) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_decrypt_bytea(bytea, bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_decrypt_bytea(bytea, bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt_bytea(bytea, bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt_bytea(bytea, bytea, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_decrypt_bytea(bytea, bytea, text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_decrypt_bytea(bytea, bytea, text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt_bytea(bytea, bytea, text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_decrypt_bytea(bytea, bytea, text, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_encrypt(text, bytea); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_encrypt(text, bytea) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_encrypt(text, bytea) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_encrypt(text, bytea) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_encrypt(text, bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_encrypt(text, bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_encrypt(text, bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_encrypt(text, bytea, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_encrypt_bytea(bytea, bytea); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_encrypt_bytea(bytea, bytea) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_encrypt_bytea(bytea, bytea) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_encrypt_bytea(bytea, bytea) TO dashboard_user;


--
-- Name: FUNCTION pgp_pub_encrypt_bytea(bytea, bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_pub_encrypt_bytea(bytea, bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_pub_encrypt_bytea(bytea, bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_pub_encrypt_bytea(bytea, bytea, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_sym_decrypt(bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_sym_decrypt(bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_sym_decrypt(bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_sym_decrypt(bytea, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_sym_decrypt(bytea, text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_sym_decrypt(bytea, text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_sym_decrypt(bytea, text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_sym_decrypt(bytea, text, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_sym_decrypt_bytea(bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_sym_decrypt_bytea(bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_sym_decrypt_bytea(bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_sym_decrypt_bytea(bytea, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_sym_decrypt_bytea(bytea, text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_sym_decrypt_bytea(bytea, text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_sym_decrypt_bytea(bytea, text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_sym_decrypt_bytea(bytea, text, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_sym_encrypt(text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_sym_encrypt(text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_sym_encrypt(text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_sym_encrypt(text, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_sym_encrypt(text, text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_sym_encrypt(text, text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_sym_encrypt(text, text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_sym_encrypt(text, text, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_sym_encrypt_bytea(bytea, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_sym_encrypt_bytea(bytea, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_sym_encrypt_bytea(bytea, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_sym_encrypt_bytea(bytea, text) TO dashboard_user;


--
-- Name: FUNCTION pgp_sym_encrypt_bytea(bytea, text, text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.pgp_sym_encrypt_bytea(bytea, text, text) FROM postgres;
GRANT ALL ON FUNCTION extensions.pgp_sym_encrypt_bytea(bytea, text, text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.pgp_sym_encrypt_bytea(bytea, text, text) TO dashboard_user;


--
-- Name: FUNCTION pgrst_ddl_watch(); Type: ACL; Schema: extensions; Owner: supabase_admin
--

GRANT ALL ON FUNCTION extensions.pgrst_ddl_watch() TO postgres WITH GRANT OPTION;


--
-- Name: FUNCTION pgrst_drop_watch(); Type: ACL; Schema: extensions; Owner: supabase_admin
--

GRANT ALL ON FUNCTION extensions.pgrst_drop_watch() TO postgres WITH GRANT OPTION;


--
-- Name: FUNCTION set_graphql_placeholder(); Type: ACL; Schema: extensions; Owner: supabase_admin
--

GRANT ALL ON FUNCTION extensions.set_graphql_placeholder() TO postgres WITH GRANT OPTION;


--
-- Name: FUNCTION uuid_generate_v1(); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_generate_v1() FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_generate_v1() TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_generate_v1() TO dashboard_user;


--
-- Name: FUNCTION uuid_generate_v1mc(); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_generate_v1mc() FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_generate_v1mc() TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_generate_v1mc() TO dashboard_user;


--
-- Name: FUNCTION uuid_generate_v3(namespace uuid, name text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_generate_v3(namespace uuid, name text) FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_generate_v3(namespace uuid, name text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_generate_v3(namespace uuid, name text) TO dashboard_user;


--
-- Name: FUNCTION uuid_generate_v4(); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_generate_v4() FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_generate_v4() TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_generate_v4() TO dashboard_user;


--
-- Name: FUNCTION uuid_generate_v5(namespace uuid, name text); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_generate_v5(namespace uuid, name text) FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_generate_v5(namespace uuid, name text) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_generate_v5(namespace uuid, name text) TO dashboard_user;


--
-- Name: FUNCTION uuid_nil(); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_nil() FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_nil() TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_nil() TO dashboard_user;


--
-- Name: FUNCTION uuid_ns_dns(); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_ns_dns() FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_ns_dns() TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_ns_dns() TO dashboard_user;


--
-- Name: FUNCTION uuid_ns_oid(); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_ns_oid() FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_ns_oid() TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_ns_oid() TO dashboard_user;


--
-- Name: FUNCTION uuid_ns_url(); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_ns_url() FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_ns_url() TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_ns_url() TO dashboard_user;


--
-- Name: FUNCTION uuid_ns_x500(); Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON FUNCTION extensions.uuid_ns_x500() FROM postgres;
GRANT ALL ON FUNCTION extensions.uuid_ns_x500() TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION extensions.uuid_ns_x500() TO dashboard_user;


--
-- Name: FUNCTION graphql("operationName" text, query text, variables jsonb, extensions jsonb); Type: ACL; Schema: graphql_public; Owner: supabase_admin
--

GRANT ALL ON FUNCTION graphql_public.graphql("operationName" text, query text, variables jsonb, extensions jsonb) TO postgres;
GRANT ALL ON FUNCTION graphql_public.graphql("operationName" text, query text, variables jsonb, extensions jsonb) TO anon;
GRANT ALL ON FUNCTION graphql_public.graphql("operationName" text, query text, variables jsonb, extensions jsonb) TO authenticated;
GRANT ALL ON FUNCTION graphql_public.graphql("operationName" text, query text, variables jsonb, extensions jsonb) TO service_role;


--
-- Name: FUNCTION pg_reload_conf(); Type: ACL; Schema: pg_catalog; Owner: supabase_admin
--

GRANT ALL ON FUNCTION pg_catalog.pg_reload_conf() TO postgres WITH GRANT OPTION;


--
-- Name: FUNCTION get_auth(p_usename text); Type: ACL; Schema: pgbouncer; Owner: supabase_admin
--

REVOKE ALL ON FUNCTION pgbouncer.get_auth(p_usename text) FROM PUBLIC;
GRANT ALL ON FUNCTION pgbouncer.get_auth(p_usename text) TO pgbouncer;


--
-- Name: FUNCTION apply_rls(wal jsonb, max_record_bytes integer); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.apply_rls(wal jsonb, max_record_bytes integer) TO postgres;
GRANT ALL ON FUNCTION realtime.apply_rls(wal jsonb, max_record_bytes integer) TO dashboard_user;
GRANT ALL ON FUNCTION realtime.apply_rls(wal jsonb, max_record_bytes integer) TO anon;
GRANT ALL ON FUNCTION realtime.apply_rls(wal jsonb, max_record_bytes integer) TO authenticated;
GRANT ALL ON FUNCTION realtime.apply_rls(wal jsonb, max_record_bytes integer) TO service_role;


--
-- Name: FUNCTION broadcast_changes(topic_name text, event_name text, operation text, table_name text, table_schema text, new record, old record, level text); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.broadcast_changes(topic_name text, event_name text, operation text, table_name text, table_schema text, new record, old record, level text) TO postgres;
GRANT ALL ON FUNCTION realtime.broadcast_changes(topic_name text, event_name text, operation text, table_name text, table_schema text, new record, old record, level text) TO dashboard_user;


--
-- Name: FUNCTION build_prepared_statement_sql(prepared_statement_name text, entity regclass, columns realtime.wal_column[]); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.build_prepared_statement_sql(prepared_statement_name text, entity regclass, columns realtime.wal_column[]) TO postgres;
GRANT ALL ON FUNCTION realtime.build_prepared_statement_sql(prepared_statement_name text, entity regclass, columns realtime.wal_column[]) TO dashboard_user;
GRANT ALL ON FUNCTION realtime.build_prepared_statement_sql(prepared_statement_name text, entity regclass, columns realtime.wal_column[]) TO anon;
GRANT ALL ON FUNCTION realtime.build_prepared_statement_sql(prepared_statement_name text, entity regclass, columns realtime.wal_column[]) TO authenticated;
GRANT ALL ON FUNCTION realtime.build_prepared_statement_sql(prepared_statement_name text, entity regclass, columns realtime.wal_column[]) TO service_role;


--
-- Name: FUNCTION "cast"(val text, type_ regtype); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime."cast"(val text, type_ regtype) TO postgres;
GRANT ALL ON FUNCTION realtime."cast"(val text, type_ regtype) TO dashboard_user;
GRANT ALL ON FUNCTION realtime."cast"(val text, type_ regtype) TO anon;
GRANT ALL ON FUNCTION realtime."cast"(val text, type_ regtype) TO authenticated;
GRANT ALL ON FUNCTION realtime."cast"(val text, type_ regtype) TO service_role;


--
-- Name: FUNCTION check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text) TO postgres;
GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text) TO dashboard_user;
GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text) TO anon;
GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text) TO authenticated;
GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text) TO service_role;


--
-- Name: FUNCTION check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text, negate boolean); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text, negate boolean) TO postgres;
GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text, negate boolean) TO dashboard_user;
GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text, negate boolean) TO anon;
GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text, negate boolean) TO authenticated;
GRANT ALL ON FUNCTION realtime.check_equality_op(op realtime.equality_op, type_ regtype, val_1 text, val_2 text, negate boolean) TO service_role;


--
-- Name: FUNCTION is_visible_through_filters(columns realtime.wal_column[], filters realtime.user_defined_filter[]); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.is_visible_through_filters(columns realtime.wal_column[], filters realtime.user_defined_filter[]) TO postgres;
GRANT ALL ON FUNCTION realtime.is_visible_through_filters(columns realtime.wal_column[], filters realtime.user_defined_filter[]) TO dashboard_user;
GRANT ALL ON FUNCTION realtime.is_visible_through_filters(columns realtime.wal_column[], filters realtime.user_defined_filter[]) TO anon;
GRANT ALL ON FUNCTION realtime.is_visible_through_filters(columns realtime.wal_column[], filters realtime.user_defined_filter[]) TO authenticated;
GRANT ALL ON FUNCTION realtime.is_visible_through_filters(columns realtime.wal_column[], filters realtime.user_defined_filter[]) TO service_role;


--
-- Name: FUNCTION list_changes(publication name, slot_name name, max_changes integer, max_record_bytes integer); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.list_changes(publication name, slot_name name, max_changes integer, max_record_bytes integer) TO postgres;
GRANT ALL ON FUNCTION realtime.list_changes(publication name, slot_name name, max_changes integer, max_record_bytes integer) TO dashboard_user;


--
-- Name: FUNCTION quote_wal2json(entity regclass); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.quote_wal2json(entity regclass) TO postgres;
GRANT ALL ON FUNCTION realtime.quote_wal2json(entity regclass) TO dashboard_user;
GRANT ALL ON FUNCTION realtime.quote_wal2json(entity regclass) TO anon;
GRANT ALL ON FUNCTION realtime.quote_wal2json(entity regclass) TO authenticated;
GRANT ALL ON FUNCTION realtime.quote_wal2json(entity regclass) TO service_role;


--
-- Name: FUNCTION send(payload jsonb, event text, topic text, private boolean); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.send(payload jsonb, event text, topic text, private boolean) TO postgres;
GRANT ALL ON FUNCTION realtime.send(payload jsonb, event text, topic text, private boolean) TO dashboard_user;


--
-- Name: FUNCTION send_binary(payload bytea, event text, topic text, private boolean); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.send_binary(payload bytea, event text, topic text, private boolean) TO postgres;
GRANT ALL ON FUNCTION realtime.send_binary(payload bytea, event text, topic text, private boolean) TO dashboard_user;


--
-- Name: FUNCTION subscription_check_filters(); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.subscription_check_filters() TO postgres;
GRANT ALL ON FUNCTION realtime.subscription_check_filters() TO dashboard_user;
GRANT ALL ON FUNCTION realtime.subscription_check_filters() TO anon;
GRANT ALL ON FUNCTION realtime.subscription_check_filters() TO authenticated;
GRANT ALL ON FUNCTION realtime.subscription_check_filters() TO service_role;


--
-- Name: FUNCTION to_regrole(role_name text); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.to_regrole(role_name text) TO postgres;
GRANT ALL ON FUNCTION realtime.to_regrole(role_name text) TO dashboard_user;
GRANT ALL ON FUNCTION realtime.to_regrole(role_name text) TO anon;
GRANT ALL ON FUNCTION realtime.to_regrole(role_name text) TO authenticated;
GRANT ALL ON FUNCTION realtime.to_regrole(role_name text) TO service_role;


--
-- Name: FUNCTION topic(); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.topic() TO postgres;
GRANT ALL ON FUNCTION realtime.topic() TO dashboard_user;


--
-- Name: FUNCTION wal2json_escape_identifier(name text); Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON FUNCTION realtime.wal2json_escape_identifier(name text) TO postgres;
GRANT ALL ON FUNCTION realtime.wal2json_escape_identifier(name text) TO dashboard_user;


--
-- Name: FUNCTION _crypto_aead_det_decrypt(message bytea, additional bytea, key_id bigint, context bytea, nonce bytea); Type: ACL; Schema: vault; Owner: supabase_admin
--

GRANT ALL ON FUNCTION vault._crypto_aead_det_decrypt(message bytea, additional bytea, key_id bigint, context bytea, nonce bytea) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION vault._crypto_aead_det_decrypt(message bytea, additional bytea, key_id bigint, context bytea, nonce bytea) TO service_role;


--
-- Name: FUNCTION create_secret(new_secret text, new_name text, new_description text, new_key_id uuid); Type: ACL; Schema: vault; Owner: supabase_admin
--

GRANT ALL ON FUNCTION vault.create_secret(new_secret text, new_name text, new_description text, new_key_id uuid) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION vault.create_secret(new_secret text, new_name text, new_description text, new_key_id uuid) TO service_role;


--
-- Name: FUNCTION update_secret(secret_id uuid, new_secret text, new_name text, new_description text, new_key_id uuid); Type: ACL; Schema: vault; Owner: supabase_admin
--

GRANT ALL ON FUNCTION vault.update_secret(secret_id uuid, new_secret text, new_name text, new_description text, new_key_id uuid) TO postgres WITH GRANT OPTION;
GRANT ALL ON FUNCTION vault.update_secret(secret_id uuid, new_secret text, new_name text, new_description text, new_key_id uuid) TO service_role;


--
-- Name: TABLE audit_log_entries; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.audit_log_entries TO dashboard_user;
GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.audit_log_entries TO postgres;
GRANT SELECT ON TABLE auth.audit_log_entries TO postgres WITH GRANT OPTION;


--
-- Name: TABLE custom_oauth_providers; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.custom_oauth_providers TO postgres;
GRANT ALL ON TABLE auth.custom_oauth_providers TO dashboard_user;


--
-- Name: TABLE flow_state; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.flow_state TO postgres;
GRANT SELECT ON TABLE auth.flow_state TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.flow_state TO dashboard_user;


--
-- Name: TABLE identities; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.identities TO postgres;
GRANT SELECT ON TABLE auth.identities TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.identities TO dashboard_user;


--
-- Name: TABLE instances; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.instances TO dashboard_user;
GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.instances TO postgres;
GRANT SELECT ON TABLE auth.instances TO postgres WITH GRANT OPTION;


--
-- Name: TABLE mfa_amr_claims; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.mfa_amr_claims TO postgres;
GRANT SELECT ON TABLE auth.mfa_amr_claims TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.mfa_amr_claims TO dashboard_user;


--
-- Name: TABLE mfa_challenges; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.mfa_challenges TO postgres;
GRANT SELECT ON TABLE auth.mfa_challenges TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.mfa_challenges TO dashboard_user;


--
-- Name: TABLE mfa_factors; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.mfa_factors TO postgres;
GRANT SELECT ON TABLE auth.mfa_factors TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.mfa_factors TO dashboard_user;


--
-- Name: TABLE oauth_authorizations; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.oauth_authorizations TO postgres;
GRANT ALL ON TABLE auth.oauth_authorizations TO dashboard_user;


--
-- Name: TABLE oauth_client_states; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.oauth_client_states TO postgres;
GRANT ALL ON TABLE auth.oauth_client_states TO dashboard_user;


--
-- Name: TABLE oauth_clients; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.oauth_clients TO postgres;
GRANT ALL ON TABLE auth.oauth_clients TO dashboard_user;


--
-- Name: TABLE oauth_consents; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.oauth_consents TO postgres;
GRANT ALL ON TABLE auth.oauth_consents TO dashboard_user;


--
-- Name: TABLE one_time_tokens; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.one_time_tokens TO postgres;
GRANT SELECT ON TABLE auth.one_time_tokens TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.one_time_tokens TO dashboard_user;


--
-- Name: TABLE refresh_tokens; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.refresh_tokens TO dashboard_user;
GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.refresh_tokens TO postgres;
GRANT SELECT ON TABLE auth.refresh_tokens TO postgres WITH GRANT OPTION;


--
-- Name: SEQUENCE refresh_tokens_id_seq; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON SEQUENCE auth.refresh_tokens_id_seq TO dashboard_user;
GRANT ALL ON SEQUENCE auth.refresh_tokens_id_seq TO postgres;


--
-- Name: TABLE saml_providers; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.saml_providers TO postgres;
GRANT SELECT ON TABLE auth.saml_providers TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.saml_providers TO dashboard_user;


--
-- Name: TABLE saml_relay_states; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.saml_relay_states TO postgres;
GRANT SELECT ON TABLE auth.saml_relay_states TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.saml_relay_states TO dashboard_user;


--
-- Name: TABLE schema_migrations; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT SELECT ON TABLE auth.schema_migrations TO postgres WITH GRANT OPTION;


--
-- Name: TABLE sessions; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.sessions TO postgres;
GRANT SELECT ON TABLE auth.sessions TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.sessions TO dashboard_user;


--
-- Name: TABLE sso_domains; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.sso_domains TO postgres;
GRANT SELECT ON TABLE auth.sso_domains TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.sso_domains TO dashboard_user;


--
-- Name: TABLE sso_providers; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.sso_providers TO postgres;
GRANT SELECT ON TABLE auth.sso_providers TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE auth.sso_providers TO dashboard_user;


--
-- Name: TABLE users; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.users TO dashboard_user;
GRANT INSERT,REFERENCES,DELETE,TRIGGER,TRUNCATE,MAINTAIN,UPDATE ON TABLE auth.users TO postgres;
GRANT SELECT ON TABLE auth.users TO postgres WITH GRANT OPTION;


--
-- Name: TABLE webauthn_challenges; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.webauthn_challenges TO postgres;
GRANT ALL ON TABLE auth.webauthn_challenges TO dashboard_user;


--
-- Name: TABLE webauthn_credentials; Type: ACL; Schema: auth; Owner: supabase_auth_admin
--

GRANT ALL ON TABLE auth.webauthn_credentials TO postgres;
GRANT ALL ON TABLE auth.webauthn_credentials TO dashboard_user;


--
-- Name: TABLE pg_stat_statements; Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON TABLE extensions.pg_stat_statements FROM postgres;
GRANT ALL ON TABLE extensions.pg_stat_statements TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE extensions.pg_stat_statements TO dashboard_user;


--
-- Name: TABLE pg_stat_statements_info; Type: ACL; Schema: extensions; Owner: postgres
--

REVOKE ALL ON TABLE extensions.pg_stat_statements_info FROM postgres;
GRANT ALL ON TABLE extensions.pg_stat_statements_info TO postgres WITH GRANT OPTION;
GRANT ALL ON TABLE extensions.pg_stat_statements_info TO dashboard_user;


--
-- Name: TABLE audit_logs; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.audit_logs TO anon;
GRANT ALL ON TABLE public.audit_logs TO authenticated;
GRANT ALL ON TABLE public.audit_logs TO service_role;


--
-- Name: TABLE auth_group; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.auth_group TO anon;
GRANT ALL ON TABLE public.auth_group TO authenticated;
GRANT ALL ON TABLE public.auth_group TO service_role;


--
-- Name: SEQUENCE auth_group_id_seq; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON SEQUENCE public.auth_group_id_seq TO anon;
GRANT ALL ON SEQUENCE public.auth_group_id_seq TO authenticated;
GRANT ALL ON SEQUENCE public.auth_group_id_seq TO service_role;


--
-- Name: TABLE auth_group_permissions; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.auth_group_permissions TO anon;
GRANT ALL ON TABLE public.auth_group_permissions TO authenticated;
GRANT ALL ON TABLE public.auth_group_permissions TO service_role;


--
-- Name: SEQUENCE auth_group_permissions_id_seq; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON SEQUENCE public.auth_group_permissions_id_seq TO anon;
GRANT ALL ON SEQUENCE public.auth_group_permissions_id_seq TO authenticated;
GRANT ALL ON SEQUENCE public.auth_group_permissions_id_seq TO service_role;


--
-- Name: TABLE auth_permission; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.auth_permission TO anon;
GRANT ALL ON TABLE public.auth_permission TO authenticated;
GRANT ALL ON TABLE public.auth_permission TO service_role;


--
-- Name: SEQUENCE auth_permission_id_seq; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON SEQUENCE public.auth_permission_id_seq TO anon;
GRANT ALL ON SEQUENCE public.auth_permission_id_seq TO authenticated;
GRANT ALL ON SEQUENCE public.auth_permission_id_seq TO service_role;


--
-- Name: TABLE customers; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.customers TO anon;
GRANT ALL ON TABLE public.customers TO authenticated;
GRANT ALL ON TABLE public.customers TO service_role;


--
-- Name: TABLE django_admin_log; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.django_admin_log TO anon;
GRANT ALL ON TABLE public.django_admin_log TO authenticated;
GRANT ALL ON TABLE public.django_admin_log TO service_role;


--
-- Name: SEQUENCE django_admin_log_id_seq; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON SEQUENCE public.django_admin_log_id_seq TO anon;
GRANT ALL ON SEQUENCE public.django_admin_log_id_seq TO authenticated;
GRANT ALL ON SEQUENCE public.django_admin_log_id_seq TO service_role;


--
-- Name: TABLE django_content_type; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.django_content_type TO anon;
GRANT ALL ON TABLE public.django_content_type TO authenticated;
GRANT ALL ON TABLE public.django_content_type TO service_role;


--
-- Name: SEQUENCE django_content_type_id_seq; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON SEQUENCE public.django_content_type_id_seq TO anon;
GRANT ALL ON SEQUENCE public.django_content_type_id_seq TO authenticated;
GRANT ALL ON SEQUENCE public.django_content_type_id_seq TO service_role;


--
-- Name: TABLE django_migrations; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.django_migrations TO anon;
GRANT ALL ON TABLE public.django_migrations TO authenticated;
GRANT ALL ON TABLE public.django_migrations TO service_role;


--
-- Name: SEQUENCE django_migrations_id_seq; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON SEQUENCE public.django_migrations_id_seq TO anon;
GRANT ALL ON SEQUENCE public.django_migrations_id_seq TO authenticated;
GRANT ALL ON SEQUENCE public.django_migrations_id_seq TO service_role;


--
-- Name: TABLE django_session; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.django_session TO anon;
GRANT ALL ON TABLE public.django_session TO authenticated;
GRANT ALL ON TABLE public.django_session TO service_role;


--
-- Name: TABLE drafts; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.drafts TO anon;
GRANT ALL ON TABLE public.drafts TO authenticated;
GRANT ALL ON TABLE public.drafts TO service_role;


--
-- Name: TABLE employee_advances; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.employee_advances TO anon;
GRANT ALL ON TABLE public.employee_advances TO authenticated;
GRANT ALL ON TABLE public.employee_advances TO service_role;


--
-- Name: TABLE employee_attendance; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.employee_attendance TO anon;
GRANT ALL ON TABLE public.employee_attendance TO authenticated;
GRANT ALL ON TABLE public.employee_attendance TO service_role;


--
-- Name: TABLE employee_departments; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.employee_departments TO anon;
GRANT ALL ON TABLE public.employee_departments TO authenticated;
GRANT ALL ON TABLE public.employee_departments TO service_role;


--
-- Name: TABLE employee_designations; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.employee_designations TO anon;
GRANT ALL ON TABLE public.employee_designations TO authenticated;
GRANT ALL ON TABLE public.employee_designations TO service_role;


--
-- Name: TABLE employee_documents; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.employee_documents TO anon;
GRANT ALL ON TABLE public.employee_documents TO authenticated;
GRANT ALL ON TABLE public.employee_documents TO service_role;


--
-- Name: TABLE employee_ledger_entries; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.employee_ledger_entries TO anon;
GRANT ALL ON TABLE public.employee_ledger_entries TO authenticated;
GRANT ALL ON TABLE public.employee_ledger_entries TO service_role;


--
-- Name: TABLE employees; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.employees TO anon;
GRANT ALL ON TABLE public.employees TO authenticated;
GRANT ALL ON TABLE public.employees TO service_role;


--
-- Name: TABLE goods_receipt_items; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.goods_receipt_items TO anon;
GRANT ALL ON TABLE public.goods_receipt_items TO authenticated;
GRANT ALL ON TABLE public.goods_receipt_items TO service_role;


--
-- Name: TABLE goods_receipts; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.goods_receipts TO anon;
GRANT ALL ON TABLE public.goods_receipts TO authenticated;
GRANT ALL ON TABLE public.goods_receipts TO service_role;


--
-- Name: TABLE inventory_items; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.inventory_items TO anon;
GRANT ALL ON TABLE public.inventory_items TO authenticated;
GRANT ALL ON TABLE public.inventory_items TO service_role;


--
-- Name: TABLE inventory_stock; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.inventory_stock TO anon;
GRANT ALL ON TABLE public.inventory_stock TO authenticated;
GRANT ALL ON TABLE public.inventory_stock TO service_role;


--
-- Name: TABLE inventory_stock_movements; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.inventory_stock_movements TO anon;
GRANT ALL ON TABLE public.inventory_stock_movements TO authenticated;
GRANT ALL ON TABLE public.inventory_stock_movements TO service_role;


--
-- Name: TABLE inventory_stock_transfers; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.inventory_stock_transfers TO anon;
GRANT ALL ON TABLE public.inventory_stock_transfers TO authenticated;
GRANT ALL ON TABLE public.inventory_stock_transfers TO service_role;


--
-- Name: TABLE khata_adjustments; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.khata_adjustments TO anon;
GRANT ALL ON TABLE public.khata_adjustments TO authenticated;
GRANT ALL ON TABLE public.khata_adjustments TO service_role;


--
-- Name: TABLE khata_loan_documents; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.khata_loan_documents TO anon;
GRANT ALL ON TABLE public.khata_loan_documents TO authenticated;
GRANT ALL ON TABLE public.khata_loan_documents TO service_role;


--
-- Name: TABLE khata_loan_repayments; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.khata_loan_repayments TO anon;
GRANT ALL ON TABLE public.khata_loan_repayments TO authenticated;
GRANT ALL ON TABLE public.khata_loan_repayments TO service_role;


--
-- Name: TABLE khata_loans; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.khata_loans TO anon;
GRANT ALL ON TABLE public.khata_loans TO authenticated;
GRANT ALL ON TABLE public.khata_loans TO service_role;


--
-- Name: TABLE khata_payments; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.khata_payments TO anon;
GRANT ALL ON TABLE public.khata_payments TO authenticated;
GRANT ALL ON TABLE public.khata_payments TO service_role;


--
-- Name: TABLE login_history; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.login_history TO anon;
GRANT ALL ON TABLE public.login_history TO authenticated;
GRANT ALL ON TABLE public.login_history TO service_role;


--
-- Name: TABLE organizations; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.organizations TO anon;
GRANT ALL ON TABLE public.organizations TO authenticated;
GRANT ALL ON TABLE public.organizations TO service_role;


--
-- Name: TABLE owner_action_otps; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.owner_action_otps TO anon;
GRANT ALL ON TABLE public.owner_action_otps TO authenticated;
GRANT ALL ON TABLE public.owner_action_otps TO service_role;


--
-- Name: TABLE owner_verification_log; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.owner_verification_log TO anon;
GRANT ALL ON TABLE public.owner_verification_log TO authenticated;
GRANT ALL ON TABLE public.owner_verification_log TO service_role;


--
-- Name: TABLE password_reset_tokens; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.password_reset_tokens TO anon;
GRANT ALL ON TABLE public.password_reset_tokens TO authenticated;
GRANT ALL ON TABLE public.password_reset_tokens TO service_role;


--
-- Name: TABLE permissions; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.permissions TO anon;
GRANT ALL ON TABLE public.permissions TO authenticated;
GRANT ALL ON TABLE public.permissions TO service_role;


--
-- Name: TABLE purchase_items; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.purchase_items TO anon;
GRANT ALL ON TABLE public.purchase_items TO authenticated;
GRANT ALL ON TABLE public.purchase_items TO service_role;


--
-- Name: TABLE purchase_orders; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.purchase_orders TO anon;
GRANT ALL ON TABLE public.purchase_orders TO authenticated;
GRANT ALL ON TABLE public.purchase_orders TO service_role;


--
-- Name: TABLE purchase_payments; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.purchase_payments TO anon;
GRANT ALL ON TABLE public.purchase_payments TO authenticated;
GRANT ALL ON TABLE public.purchase_payments TO service_role;


--
-- Name: TABLE purchase_return_items; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.purchase_return_items TO anon;
GRANT ALL ON TABLE public.purchase_return_items TO authenticated;
GRANT ALL ON TABLE public.purchase_return_items TO service_role;


--
-- Name: TABLE purchase_returns; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.purchase_returns TO anon;
GRANT ALL ON TABLE public.purchase_returns TO authenticated;
GRANT ALL ON TABLE public.purchase_returns TO service_role;


--
-- Name: TABLE purchase_supplier_bills; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.purchase_supplier_bills TO anon;
GRANT ALL ON TABLE public.purchase_supplier_bills TO authenticated;
GRANT ALL ON TABLE public.purchase_supplier_bills TO service_role;


--
-- Name: TABLE role_permissions; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.role_permissions TO anon;
GRANT ALL ON TABLE public.role_permissions TO authenticated;
GRANT ALL ON TABLE public.role_permissions TO service_role;


--
-- Name: TABLE roles; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.roles TO anon;
GRANT ALL ON TABLE public.roles TO authenticated;
GRANT ALL ON TABLE public.roles TO service_role;


--
-- Name: TABLE sales_deliveries; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.sales_deliveries TO anon;
GRANT ALL ON TABLE public.sales_deliveries TO authenticated;
GRANT ALL ON TABLE public.sales_deliveries TO service_role;


--
-- Name: TABLE sales_delivery_items; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.sales_delivery_items TO anon;
GRANT ALL ON TABLE public.sales_delivery_items TO authenticated;
GRANT ALL ON TABLE public.sales_delivery_items TO service_role;


--
-- Name: TABLE sales_documents; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.sales_documents TO anon;
GRANT ALL ON TABLE public.sales_documents TO authenticated;
GRANT ALL ON TABLE public.sales_documents TO service_role;


--
-- Name: TABLE sales_items; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.sales_items TO anon;
GRANT ALL ON TABLE public.sales_items TO authenticated;
GRANT ALL ON TABLE public.sales_items TO service_role;


--
-- Name: TABLE sales_orders; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.sales_orders TO anon;
GRANT ALL ON TABLE public.sales_orders TO authenticated;
GRANT ALL ON TABLE public.sales_orders TO service_role;


--
-- Name: TABLE sales_payments; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.sales_payments TO anon;
GRANT ALL ON TABLE public.sales_payments TO authenticated;
GRANT ALL ON TABLE public.sales_payments TO service_role;


--
-- Name: TABLE sales_return_items; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.sales_return_items TO anon;
GRANT ALL ON TABLE public.sales_return_items TO authenticated;
GRANT ALL ON TABLE public.sales_return_items TO service_role;


--
-- Name: TABLE sales_returns; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.sales_returns TO anon;
GRANT ALL ON TABLE public.sales_returns TO authenticated;
GRANT ALL ON TABLE public.sales_returns TO service_role;


--
-- Name: TABLE settings; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.settings TO anon;
GRANT ALL ON TABLE public.settings TO authenticated;
GRANT ALL ON TABLE public.settings TO service_role;


--
-- Name: TABLE suppliers_materialcategory; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.suppliers_materialcategory TO anon;
GRANT ALL ON TABLE public.suppliers_materialcategory TO authenticated;
GRANT ALL ON TABLE public.suppliers_materialcategory TO service_role;


--
-- Name: TABLE suppliers_supplier; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.suppliers_supplier TO anon;
GRANT ALL ON TABLE public.suppliers_supplier TO authenticated;
GRANT ALL ON TABLE public.suppliers_supplier TO service_role;


--
-- Name: TABLE suppliers_suppliercategory; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.suppliers_suppliercategory TO anon;
GRANT ALL ON TABLE public.suppliers_suppliercategory TO authenticated;
GRANT ALL ON TABLE public.suppliers_suppliercategory TO service_role;


--
-- Name: TABLE suppliers_supplierdocument; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.suppliers_supplierdocument TO anon;
GRANT ALL ON TABLE public.suppliers_supplierdocument TO authenticated;
GRANT ALL ON TABLE public.suppliers_supplierdocument TO service_role;


--
-- Name: TABLE suppliers_suppliermaterial; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.suppliers_suppliermaterial TO anon;
GRANT ALL ON TABLE public.suppliers_suppliermaterial TO authenticated;
GRANT ALL ON TABLE public.suppliers_suppliermaterial TO service_role;


--
-- Name: TABLE token_blacklist_blacklistedtoken; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.token_blacklist_blacklistedtoken TO anon;
GRANT ALL ON TABLE public.token_blacklist_blacklistedtoken TO authenticated;
GRANT ALL ON TABLE public.token_blacklist_blacklistedtoken TO service_role;


--
-- Name: SEQUENCE token_blacklist_blacklistedtoken_id_seq; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON SEQUENCE public.token_blacklist_blacklistedtoken_id_seq TO anon;
GRANT ALL ON SEQUENCE public.token_blacklist_blacklistedtoken_id_seq TO authenticated;
GRANT ALL ON SEQUENCE public.token_blacklist_blacklistedtoken_id_seq TO service_role;


--
-- Name: TABLE token_blacklist_outstandingtoken; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.token_blacklist_outstandingtoken TO anon;
GRANT ALL ON TABLE public.token_blacklist_outstandingtoken TO authenticated;
GRANT ALL ON TABLE public.token_blacklist_outstandingtoken TO service_role;


--
-- Name: SEQUENCE token_blacklist_outstandingtoken_id_seq; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON SEQUENCE public.token_blacklist_outstandingtoken_id_seq TO anon;
GRANT ALL ON SEQUENCE public.token_blacklist_outstandingtoken_id_seq TO authenticated;
GRANT ALL ON SEQUENCE public.token_blacklist_outstandingtoken_id_seq TO service_role;


--
-- Name: TABLE two_factor_auth; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.two_factor_auth TO anon;
GRANT ALL ON TABLE public.two_factor_auth TO authenticated;
GRANT ALL ON TABLE public.two_factor_auth TO service_role;


--
-- Name: TABLE two_factor_backup_codes; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.two_factor_backup_codes TO anon;
GRANT ALL ON TABLE public.two_factor_backup_codes TO authenticated;
GRANT ALL ON TABLE public.two_factor_backup_codes TO service_role;


--
-- Name: TABLE two_factor_otps; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.two_factor_otps TO anon;
GRANT ALL ON TABLE public.two_factor_otps TO authenticated;
GRANT ALL ON TABLE public.two_factor_otps TO service_role;


--
-- Name: TABLE two_factor_trusted_devices; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.two_factor_trusted_devices TO anon;
GRANT ALL ON TABLE public.two_factor_trusted_devices TO authenticated;
GRANT ALL ON TABLE public.two_factor_trusted_devices TO service_role;


--
-- Name: TABLE user_roles; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.user_roles TO anon;
GRANT ALL ON TABLE public.user_roles TO authenticated;
GRANT ALL ON TABLE public.user_roles TO service_role;


--
-- Name: TABLE user_sessions; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.user_sessions TO anon;
GRANT ALL ON TABLE public.user_sessions TO authenticated;
GRANT ALL ON TABLE public.user_sessions TO service_role;


--
-- Name: TABLE users; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.users TO anon;
GRANT ALL ON TABLE public.users TO authenticated;
GRANT ALL ON TABLE public.users TO service_role;


--
-- Name: TABLE warehouses; Type: ACL; Schema: public; Owner: postgres
--

GRANT ALL ON TABLE public.warehouses TO anon;
GRANT ALL ON TABLE public.warehouses TO authenticated;
GRANT ALL ON TABLE public.warehouses TO service_role;


--
-- Name: TABLE messages; Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON TABLE realtime.messages TO postgres;
GRANT ALL ON TABLE realtime.messages TO dashboard_user;
GRANT SELECT,INSERT,UPDATE ON TABLE realtime.messages TO anon;
GRANT SELECT,INSERT,UPDATE ON TABLE realtime.messages TO authenticated;
GRANT SELECT,INSERT,UPDATE ON TABLE realtime.messages TO service_role;


--
-- Name: TABLE schema_migrations; Type: ACL; Schema: realtime; Owner: supabase_admin
--

GRANT ALL ON TABLE realtime.schema_migrations TO postgres;
GRANT ALL ON TABLE realtime.schema_migrations TO dashboard_user;


--
-- Name: TABLE subscription; Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON TABLE realtime.subscription TO postgres;
GRANT ALL ON TABLE realtime.subscription TO dashboard_user;
GRANT SELECT ON TABLE realtime.subscription TO anon;
GRANT SELECT ON TABLE realtime.subscription TO authenticated;
GRANT SELECT ON TABLE realtime.subscription TO service_role;


--
-- Name: SEQUENCE subscription_id_seq; Type: ACL; Schema: realtime; Owner: supabase_realtime_admin
--

GRANT ALL ON SEQUENCE realtime.subscription_id_seq TO postgres;
GRANT ALL ON SEQUENCE realtime.subscription_id_seq TO dashboard_user;
GRANT USAGE ON SEQUENCE realtime.subscription_id_seq TO anon;
GRANT USAGE ON SEQUENCE realtime.subscription_id_seq TO authenticated;
GRANT USAGE ON SEQUENCE realtime.subscription_id_seq TO service_role;


--
-- Name: TABLE buckets; Type: ACL; Schema: storage; Owner: supabase_storage_admin
--

REVOKE ALL ON TABLE storage.buckets FROM supabase_storage_admin;
GRANT ALL ON TABLE storage.buckets TO supabase_storage_admin WITH GRANT OPTION;
GRANT ALL ON TABLE storage.buckets TO service_role;
GRANT ALL ON TABLE storage.buckets TO authenticated;
GRANT ALL ON TABLE storage.buckets TO anon;
GRANT ALL ON TABLE storage.buckets TO postgres WITH GRANT OPTION;


--
-- Name: TABLE buckets_analytics; Type: ACL; Schema: storage; Owner: supabase_storage_admin
--

GRANT ALL ON TABLE storage.buckets_analytics TO service_role;
GRANT ALL ON TABLE storage.buckets_analytics TO authenticated;
GRANT ALL ON TABLE storage.buckets_analytics TO anon;


--
-- Name: TABLE buckets_vectors; Type: ACL; Schema: storage; Owner: supabase_storage_admin
--

GRANT SELECT ON TABLE storage.buckets_vectors TO service_role;
GRANT SELECT ON TABLE storage.buckets_vectors TO authenticated;
GRANT SELECT ON TABLE storage.buckets_vectors TO anon;


--
-- Name: TABLE objects; Type: ACL; Schema: storage; Owner: supabase_storage_admin
--

REVOKE ALL ON TABLE storage.objects FROM supabase_storage_admin;
GRANT ALL ON TABLE storage.objects TO supabase_storage_admin WITH GRANT OPTION;
GRANT ALL ON TABLE storage.objects TO service_role;
GRANT ALL ON TABLE storage.objects TO authenticated;
GRANT ALL ON TABLE storage.objects TO anon;
GRANT ALL ON TABLE storage.objects TO postgres WITH GRANT OPTION;


--
-- Name: TABLE s3_multipart_uploads; Type: ACL; Schema: storage; Owner: supabase_storage_admin
--

GRANT ALL ON TABLE storage.s3_multipart_uploads TO service_role;
GRANT SELECT ON TABLE storage.s3_multipart_uploads TO authenticated;
GRANT SELECT ON TABLE storage.s3_multipart_uploads TO anon;


--
-- Name: TABLE s3_multipart_uploads_parts; Type: ACL; Schema: storage; Owner: supabase_storage_admin
--

GRANT ALL ON TABLE storage.s3_multipart_uploads_parts TO service_role;
GRANT SELECT ON TABLE storage.s3_multipart_uploads_parts TO authenticated;
GRANT SELECT ON TABLE storage.s3_multipart_uploads_parts TO anon;


--
-- Name: TABLE vector_indexes; Type: ACL; Schema: storage; Owner: supabase_storage_admin
--

GRANT SELECT ON TABLE storage.vector_indexes TO service_role;
GRANT SELECT ON TABLE storage.vector_indexes TO authenticated;
GRANT SELECT ON TABLE storage.vector_indexes TO anon;


--
-- Name: TABLE secrets; Type: ACL; Schema: vault; Owner: supabase_admin
--

GRANT SELECT,REFERENCES,DELETE,TRUNCATE ON TABLE vault.secrets TO postgres WITH GRANT OPTION;
GRANT SELECT,DELETE ON TABLE vault.secrets TO service_role;


--
-- Name: TABLE decrypted_secrets; Type: ACL; Schema: vault; Owner: supabase_admin
--

GRANT SELECT,REFERENCES,DELETE,TRUNCATE ON TABLE vault.decrypted_secrets TO postgres WITH GRANT OPTION;
GRANT SELECT,DELETE ON TABLE vault.decrypted_secrets TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: auth; Owner: supabase_auth_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_auth_admin IN SCHEMA auth GRANT ALL ON SEQUENCES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_auth_admin IN SCHEMA auth GRANT ALL ON SEQUENCES TO dashboard_user;


--
-- Name: DEFAULT PRIVILEGES FOR FUNCTIONS; Type: DEFAULT ACL; Schema: auth; Owner: supabase_auth_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_auth_admin IN SCHEMA auth GRANT ALL ON FUNCTIONS TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_auth_admin IN SCHEMA auth GRANT ALL ON FUNCTIONS TO dashboard_user;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: auth; Owner: supabase_auth_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_auth_admin IN SCHEMA auth GRANT ALL ON TABLES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_auth_admin IN SCHEMA auth GRANT ALL ON TABLES TO dashboard_user;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: extensions; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA extensions GRANT ALL ON SEQUENCES TO postgres WITH GRANT OPTION;


--
-- Name: DEFAULT PRIVILEGES FOR FUNCTIONS; Type: DEFAULT ACL; Schema: extensions; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA extensions GRANT ALL ON FUNCTIONS TO postgres WITH GRANT OPTION;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: extensions; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA extensions GRANT ALL ON TABLES TO postgres WITH GRANT OPTION;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: graphql; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON SEQUENCES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON SEQUENCES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON SEQUENCES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON SEQUENCES TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR FUNCTIONS; Type: DEFAULT ACL; Schema: graphql; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON FUNCTIONS TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON FUNCTIONS TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON FUNCTIONS TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON FUNCTIONS TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: graphql; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON TABLES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON TABLES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON TABLES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql GRANT ALL ON TABLES TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: graphql_public; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON SEQUENCES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON SEQUENCES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON SEQUENCES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON SEQUENCES TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR FUNCTIONS; Type: DEFAULT ACL; Schema: graphql_public; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON FUNCTIONS TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON FUNCTIONS TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON FUNCTIONS TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON FUNCTIONS TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: graphql_public; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON TABLES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON TABLES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON TABLES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA graphql_public GRANT ALL ON TABLES TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: public; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON SEQUENCES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON SEQUENCES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON SEQUENCES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON SEQUENCES TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: public; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON SEQUENCES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON SEQUENCES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON SEQUENCES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON SEQUENCES TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR FUNCTIONS; Type: DEFAULT ACL; Schema: public; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON FUNCTIONS TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON FUNCTIONS TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON FUNCTIONS TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON FUNCTIONS TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR FUNCTIONS; Type: DEFAULT ACL; Schema: public; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON FUNCTIONS TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON FUNCTIONS TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON FUNCTIONS TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON FUNCTIONS TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: public; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON TABLES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON TABLES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON TABLES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON TABLES TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: public; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON TABLES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON TABLES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON TABLES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA public GRANT ALL ON TABLES TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: realtime; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA realtime GRANT ALL ON SEQUENCES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA realtime GRANT ALL ON SEQUENCES TO dashboard_user;


--
-- Name: DEFAULT PRIVILEGES FOR FUNCTIONS; Type: DEFAULT ACL; Schema: realtime; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA realtime GRANT ALL ON FUNCTIONS TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA realtime GRANT ALL ON FUNCTIONS TO dashboard_user;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: realtime; Owner: supabase_admin
--

ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA realtime GRANT ALL ON TABLES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE supabase_admin IN SCHEMA realtime GRANT ALL ON TABLES TO dashboard_user;


--
-- Name: DEFAULT PRIVILEGES FOR SEQUENCES; Type: DEFAULT ACL; Schema: storage; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON SEQUENCES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON SEQUENCES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON SEQUENCES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON SEQUENCES TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR FUNCTIONS; Type: DEFAULT ACL; Schema: storage; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON FUNCTIONS TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON FUNCTIONS TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON FUNCTIONS TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON FUNCTIONS TO service_role;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: storage; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON TABLES TO postgres;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON TABLES TO anon;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON TABLES TO authenticated;
ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA storage GRANT ALL ON TABLES TO service_role;


--
-- Name: issue_graphql_placeholder; Type: EVENT TRIGGER; Schema: -; Owner: supabase_admin
--

CREATE EVENT TRIGGER issue_graphql_placeholder ON sql_drop
         WHEN TAG IN ('DROP EXTENSION')
   EXECUTE FUNCTION extensions.set_graphql_placeholder();


ALTER EVENT TRIGGER issue_graphql_placeholder OWNER TO supabase_admin;

--
-- Name: issue_pg_cron_access; Type: EVENT TRIGGER; Schema: -; Owner: supabase_admin
--

CREATE EVENT TRIGGER issue_pg_cron_access ON ddl_command_end
         WHEN TAG IN ('CREATE EXTENSION')
   EXECUTE FUNCTION extensions.grant_pg_cron_access();


ALTER EVENT TRIGGER issue_pg_cron_access OWNER TO supabase_admin;

--
-- Name: issue_pg_graphql_access; Type: EVENT TRIGGER; Schema: -; Owner: supabase_admin
--

CREATE EVENT TRIGGER issue_pg_graphql_access ON ddl_command_end
         WHEN TAG IN ('CREATE EXTENSION')
   EXECUTE FUNCTION extensions.grant_pg_graphql_access();


ALTER EVENT TRIGGER issue_pg_graphql_access OWNER TO supabase_admin;

--
-- Name: issue_pg_net_access; Type: EVENT TRIGGER; Schema: -; Owner: supabase_admin
--

CREATE EVENT TRIGGER issue_pg_net_access ON ddl_command_end
         WHEN TAG IN ('CREATE EXTENSION')
   EXECUTE FUNCTION extensions.grant_pg_net_access();


ALTER EVENT TRIGGER issue_pg_net_access OWNER TO supabase_admin;

--
-- Name: pgrst_ddl_watch; Type: EVENT TRIGGER; Schema: -; Owner: supabase_admin
--

CREATE EVENT TRIGGER pgrst_ddl_watch ON ddl_command_end
   EXECUTE FUNCTION extensions.pgrst_ddl_watch();


ALTER EVENT TRIGGER pgrst_ddl_watch OWNER TO supabase_admin;

--
-- Name: pgrst_drop_watch; Type: EVENT TRIGGER; Schema: -; Owner: supabase_admin
--

CREATE EVENT TRIGGER pgrst_drop_watch ON sql_drop
   EXECUTE FUNCTION extensions.pgrst_drop_watch();


ALTER EVENT TRIGGER pgrst_drop_watch OWNER TO supabase_admin;

--
-- PostgreSQL database dump complete
--

\unrestrict HdWMiqhALqQkuCR5oo2T2bMv7Mvy06no8XYBKq8Kg7kO5Oqseb6opTvSrdigdXS

