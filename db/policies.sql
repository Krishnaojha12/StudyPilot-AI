-- =============================================================================
-- StudyPilot AI - Row Level Security policies (Phase 1)
-- =============================================================================
--
-- WHAT ROW LEVEL SECURITY (RLS) IS, IN ONE PARAGRAPH
--   RLS is a filter that PostgreSQL applies to every row, for every query,
--   based on who is asking. It is not something the Python code opts into: if a
--   policy says "you may only see your own rows", the database will refuse to
--   return anybody else's rows even if the application accidentally asks for
--   all of them. Isolation therefore does not depend on the app being bug-free.
--
-- THE RULE THIS FILE ENFORCES
--   A signed-in student may SELECT, INSERT, UPDATE and DELETE only rows they
--   own. Ownership is `id = auth.uid()` on profiles and `user_id = auth.uid()`
--   on every other table. `auth.uid()` is the id inside the caller's Supabase
--   JWT, set by Supabase's auth system - the app cannot fake it.
--
-- THE FOUR POLICIES PER TABLE
--   USING      decides which EXISTING rows the statement can see or touch.
--              It applies to SELECT, UPDATE and DELETE.
--   WITH CHECK decides which rows the statement is allowed to WRITE.
--              It applies to INSERT and UPDATE.
--   Using only USING on an INSERT would let a student create a row stamped
--   with somebody else's user_id, which is why INSERT and UPDATE get an
--   explicit WITH CHECK here.
--
-- WHY `(select auth.uid())` AND NOT JUST `auth.uid()`
--   Wrapping the call in a scalar subselect lets PostgreSQL evaluate it once
--   per statement instead of once per row. On a table with thousands of rows
--   that is the difference between one function call and thousands. This is
--   Supabase's documented recommendation.
--
-- HOW TO RUN IT
--   Supabase dashboard -> SQL Editor -> paste this whole file -> Run.
--   Run db/schema.sql first. This file is idempotent.
--
-- =============================================================================


-- -----------------------------------------------------------------------------
-- 1. Turn RLS on for every table
-- -----------------------------------------------------------------------------
-- `enable row level security` does not create any access rule by itself. The
-- moment it is on, the default is DENY: with zero policies, a table returns
-- nothing to anon and authenticated. The policies below are the only thing that
-- re-opens access, row by row.
-- -----------------------------------------------------------------------------

alter table public.profiles        enable row level security;
alter table public.subjects        enable row level security;
alter table public.study_plans     enable row level security;
alter table public.study_tasks     enable row level security;
alter table public.study_sessions  enable row level security;
alter table public.recovery_events enable row level security;
alter table public.mentor_messages enable row level security;


-- -----------------------------------------------------------------------------
-- 2. Close the door on anonymous requests
-- -----------------------------------------------------------------------------
-- Supabase gives the `anon` role table privileges by default, on the assumption
-- that RLS will filter it. That is true, but it relies on every policy being
-- right. StudyPilot has no public or shared data at all - every table is
-- per-student - so anonymous callers have no legitimate reason to hold any
-- privilege on these tables. Removing the grant as well as the policy means two
-- independent layers have to fail before a stranger sees a row.
--
-- `authenticated` keeps its normal privileges; RLS still limits it to the
-- student's own rows.
-- -----------------------------------------------------------------------------

revoke all on table public.profiles        from anon;
revoke all on table public.subjects        from anon;
revoke all on table public.study_plans     from anon;
revoke all on table public.study_tasks     from anon;
revoke all on table public.study_sessions  from anon;
revoke all on table public.recovery_events from anon;
revoke all on table public.mentor_messages from anon;

grant select, insert, update, delete on table public.profiles        to authenticated;
grant select, insert, update, delete on table public.subjects        to authenticated;
grant select, insert, update, delete on table public.study_plans     to authenticated;
grant select, insert, update, delete on table public.study_tasks     to authenticated;
grant select, insert, update, delete on table public.study_sessions  to authenticated;
grant select, insert, update, delete on table public.recovery_events to authenticated;
grant select, insert, update, delete on table public.mentor_messages to authenticated;


-- =============================================================================
-- 3. profiles
-- =============================================================================
-- Owner column: id (which IS the auth user id).
--
-- WITH CHECK on INSERT is what stops a student from creating a profile row for
-- a different account id. On UPDATE it stops them from changing their own id to
-- somebody else's, which would otherwise hand them that student's data.
-- =============================================================================

drop policy if exists profiles_select_own on public.profiles;
create policy profiles_select_own
  on public.profiles
  for select
  to authenticated
  using ((select auth.uid()) = id);

drop policy if exists profiles_insert_own on public.profiles;
create policy profiles_insert_own
  on public.profiles
  for insert
  to authenticated
  with check ((select auth.uid()) = id);

drop policy if exists profiles_update_own on public.profiles;
create policy profiles_update_own
  on public.profiles
  for update
  to authenticated
  using ((select auth.uid()) = id)
  with check ((select auth.uid()) = id);

drop policy if exists profiles_delete_own on public.profiles;
create policy profiles_delete_own
  on public.profiles
  for delete
  to authenticated
  using ((select auth.uid()) = id);


-- =============================================================================
-- 4. subjects
-- =============================================================================
-- Owner column: user_id.
-- =============================================================================

drop policy if exists subjects_select_own on public.subjects;
create policy subjects_select_own
  on public.subjects
  for select
  to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists subjects_insert_own on public.subjects;
create policy subjects_insert_own
  on public.subjects
  for insert
  to authenticated
  with check (user_id = (select auth.uid()));

drop policy if exists subjects_update_own on public.subjects;
create policy subjects_update_own
  on public.subjects
  for update
  to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists subjects_delete_own on public.subjects;
create policy subjects_delete_own
  on public.subjects
  for delete
  to authenticated
  using (user_id = (select auth.uid()));


-- =============================================================================
-- 5. study_plans
-- =============================================================================
-- Owner column: user_id.
--
-- The UPDATE policy matters more than it looks. `using` says "you may only
-- update plans you already own"; `with check` says "the result must still be
-- yours". Without the second half, a student could take a plan they own and
-- reassign user_id to another student - a write that hands their data away and
-- pollutes the other student's plan list.
-- =============================================================================

drop policy if exists study_plans_select_own on public.study_plans;
create policy study_plans_select_own
  on public.study_plans
  for select
  to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists study_plans_insert_own on public.study_plans;
create policy study_plans_insert_own
  on public.study_plans
  for insert
  to authenticated
  with check (user_id = (select auth.uid()));

drop policy if exists study_plans_update_own on public.study_plans;
create policy study_plans_update_own
  on public.study_plans
  for update
  to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists study_plans_delete_own on public.study_plans;
create policy study_plans_delete_own
  on public.study_plans
  for delete
  to authenticated
  using (user_id = (select auth.uid()));


-- =============================================================================
-- 6. study_tasks
-- =============================================================================
-- Owner column: user_id.
--
-- RLS and the composite foreign keys work as a pair here, and both are needed:
--   * RLS stops a student from READING or WRITING another student's task rows.
--   * The composite FK (plan_id, user_id) and (subject_id, user_id) stop a
--     student from pointing their own task at somebody else's plan or subject.
-- Either one alone leaves a hole. Together, a task can only ever hang off the
-- student's own plan and own subject.
-- =============================================================================

drop policy if exists study_tasks_select_own on public.study_tasks;
create policy study_tasks_select_own
  on public.study_tasks
  for select
  to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists study_tasks_insert_own on public.study_tasks;
create policy study_tasks_insert_own
  on public.study_tasks
  for insert
  to authenticated
  with check (user_id = (select auth.uid()));

drop policy if exists study_tasks_update_own on public.study_tasks;
create policy study_tasks_update_own
  on public.study_tasks
  for update
  to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists study_tasks_delete_own on public.study_tasks;
create policy study_tasks_delete_own
  on public.study_tasks
  for delete
  to authenticated
  using (user_id = (select auth.uid()));


-- =============================================================================
-- 7. study_sessions
-- =============================================================================
-- Owner column: user_id.
-- =============================================================================

drop policy if exists study_sessions_select_own on public.study_sessions;
create policy study_sessions_select_own
  on public.study_sessions
  for select
  to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists study_sessions_insert_own on public.study_sessions;
create policy study_sessions_insert_own
  on public.study_sessions
  for insert
  to authenticated
  with check (user_id = (select auth.uid()));

drop policy if exists study_sessions_update_own on public.study_sessions;
create policy study_sessions_update_own
  on public.study_sessions
  for update
  to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists study_sessions_delete_own on public.study_sessions;
create policy study_sessions_delete_own
  on public.study_sessions
  for delete
  to authenticated
  using (user_id = (select auth.uid()));


-- =============================================================================
-- 8. recovery_events
-- =============================================================================
-- Owner column: user_id.
--
-- This table is an audit log, so the intended usage is "insert once, read
-- many". It still gets the full four policies, because a student deleting an
-- entry from their own history is a legitimate action - and because a table
-- with an unlisted operation is a table someone will later assume is safe to
-- leave open.
--
-- The array of missed task ids is not covered by a foreign key, so a trigger in
-- db/schema.sql checks every id in it against the row's own user_id.
-- =============================================================================

drop policy if exists recovery_events_select_own on public.recovery_events;
create policy recovery_events_select_own
  on public.recovery_events
  for select
  to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists recovery_events_insert_own on public.recovery_events;
create policy recovery_events_insert_own
  on public.recovery_events
  for insert
  to authenticated
  with check (user_id = (select auth.uid()));

drop policy if exists recovery_events_update_own on public.recovery_events;
create policy recovery_events_update_own
  on public.recovery_events
  for update
  to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists recovery_events_delete_own on public.recovery_events;
create policy recovery_events_delete_own
  on public.recovery_events
  for delete
  to authenticated
  using (user_id = (select auth.uid()));


-- =============================================================================
-- 9. mentor_messages
-- =============================================================================
-- Owner column: user_id.
-- =============================================================================

drop policy if exists mentor_messages_select_own on public.mentor_messages;
create policy mentor_messages_select_own
  on public.mentor_messages
  for select
  to authenticated
  using (user_id = (select auth.uid()));

drop policy if exists mentor_messages_insert_own on public.mentor_messages;
create policy mentor_messages_insert_own
  on public.mentor_messages
  for insert
  to authenticated
  with check (user_id = (select auth.uid()));

drop policy if exists mentor_messages_update_own on public.mentor_messages;
create policy mentor_messages_update_own
  on public.mentor_messages
  for update
  to authenticated
  using (user_id = (select auth.uid()))
  with check (user_id = (select auth.uid()));

drop policy if exists mentor_messages_delete_own on public.mentor_messages;
create policy mentor_messages_delete_own
  on public.mentor_messages
  for delete
  to authenticated
  using (user_id = (select auth.uid()));


-- =============================================================================
-- 10. Verification queries
-- =============================================================================
-- Run these in the SQL Editor after the file completes. They are read-only.
--
-- (a) Every table must report rowsecurity = true. A `false` here means that
--     table is readable by anyone holding the public anon key.
--
--     select tablename, rowsecurity
--     from pg_tables
--     where schemaname = 'public'
--     order by tablename;
--
-- (b) There must be exactly 28 policies: 7 tables x 4 operations. Anything
--     missing shows up as a NULL in this grid.
--
--     select tablename, cmd, policyname
--     from pg_policies
--     where schemaname = 'public'
--     order by tablename, cmd;
--
-- (c) Prove the isolation with two accounts (the real test):
--
--     -- as student A
--     select auth.uid(), count(*) from public.study_tasks;   -- only A's rows
--     -- in another browser/incognito window, signed in as student B
--     select auth.uid(), count(*) from public.study_tasks;   -- only B's rows
--
--     If both queries return the same count and the same rows, stop: RLS is
--     not doing its job.
--
-- (d) Prove the cross-link protection. Signed in as student A, replace the
--     UUID with a plan that belongs to student B. This must fail with a
--     foreign key violation - A's task cannot point at B's plan.
--
--     insert into public.study_tasks (user_id, plan_id, title, due_date)
--     values (auth.uid(), '<B-plan-id>', 'sneaky', current_date + 1);
--
-- =============================================================================
