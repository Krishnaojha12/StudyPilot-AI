-- =============================================================================
-- StudyPilot AI - demo seed data (Phase 1, optional)
-- =============================================================================
--
-- WHAT THIS FILE IS FOR
--   Gives one already-existing student a realistic week of study data so the
--   dashboard and the recovery engine have something to work with before any
--   application code exists.
--
-- WHAT THIS FILE DELIBERATELY DOES NOT CONTAIN
--   * No email addresses, passwords, API keys, tokens or connection strings.
--   * No user accounts. It cannot create one, by design: accounts belong to
--     Supabase Auth and are created by a human through the sign-up flow or the
--     dashboard. Seeding a fake account would mean inventing a credential,
--     which is exactly what this project must never do.
--   * No `auth.users` inserts. Only the student's own content.
--
-- HOW TO USE IT (manual, one student at a time)
--   1. Create the student account first:
--        Supabase dashboard -> Authentication -> Users -> Add user
--      (or sign up through the app once Phase 2 exists).
--   2. Copy that user's UUID from the Users table.
--   3. In the SQL Editor run:
--        select public.seed_demo_data('<paste-the-uuid-here>');
--   4. It returns a one-line report. Running it twice is safe - it skips
--      anything that already exists.
--
-- WHY IT IS A FUNCTION AND NOT PLAIN INSERT STATEMENTS
--   Every row in this schema is owned by a user, and `user_id` is a foreign key
--   to auth.users. Plain INSERTs would need a hard-coded user id, which would
--   either be somebody's real account or an account that does not exist. A
--   function takes the id as a parameter, so the file stays free of personal
--   data and works for any student.
--
-- WHO CAN CALL IT
--   Only privileged roles (the SQL Editor / service role). EXECUTE is revoked
--   from `anon` and `authenticated` at the end of this file, so a signed-in
--   student cannot use it to write data into another student's account.
-- =============================================================================

create or replace function public.seed_demo_data(p_user_id uuid)
returns text
language plpgsql
security definer
set search_path = ''
as $$
declare
  v_plan_id    uuid;
  v_missed_ids uuid[];
  v_tasks      integer;
begin
  -- --- Guard rails ---------------------------------------------------------
  if p_user_id is null then
    raise exception 'seed_demo_data: p_user_id must not be null'
      using errcode = '22004';
  end if;

  if not exists (select 1 from auth.users u where u.id = p_user_id) then
    raise exception 'seed_demo_data: no auth user exists with id %', p_user_id
      using errcode = '23503',
            hint = 'Create the account first (Dashboard -> Authentication -> Users), then copy its UUID.';
  end if;

  -- --- Profile -------------------------------------------------------------
  -- Usually already created by the handle_new_user trigger; this covers the
  -- case where that trigger was skipped.
  insert into public.profiles (id, display_name, timezone, daily_capacity_minutes)
  values (p_user_id, 'Demo Student', 'UTC', 180)
  on conflict (id) do nothing;

  -- --- One active plan -----------------------------------------------------
  select p.id into v_plan_id
  from public.study_plans p
  where p.user_id = p_user_id
    and p.status = 'active'
  limit 1;

  if v_plan_id is null then
    insert into public.study_plans (user_id, name, start_date, end_date, status)
    values (p_user_id, 'Semester recovery plan', current_date - 7, current_date + 28, 'active')
    returning id into v_plan_id;
  end if;

  -- --- Subjects ------------------------------------------------------------
  -- `on conflict do nothing` with no target: the unique index is on
  -- (user_id, lower(name)), which a plain column target cannot name.
  insert into public.subjects (user_id, name, difficulty, exam_date, color)
  values
    (p_user_id, 'Organic Chemistry', 5, current_date + 12, '#e11d48'),
    (p_user_id, 'Linear Algebra',    4, current_date + 19, '#2563eb'),
    (p_user_id, 'World History',     3, current_date + 26, '#16a34a')
  on conflict do nothing;

  -- --- Tasks ---------------------------------------------------------------
  -- Two are already missed, which is what makes the recovery engine demo-able.
  -- Note the completed rows carry completed_at: the schema refuses a completed
  -- task without a completion time.
  insert into public.study_tasks
    (user_id, plan_id, subject_id, title, estimated_minutes, due_date,
     original_due_date, status, priority, completed_at)
  select
    p_user_id,
    v_plan_id,
    s.id,
    d.title,
    d.estimated_minutes,
    d.due_date,
    d.due_date,
    d.status,
    d.priority,
    d.completed_at
  from (values
    ('Organic Chemistry', 'Read chapter 4: stereochemistry', 60, current_date - 3, 'missed',    5::smallint, null::timestamptz),
    ('Organic Chemistry', 'Problem set 5 (reaction mechanisms)', 90, current_date - 1, 'missed', 5, null),
    ('Linear Algebra',    'Eigenvalues practice set',            45, current_date + 1, 'pending', 4, null),
    ('Linear Algebra',    'Watch lecture 9 recap',               30, current_date + 2, 'pending', 3, null),
    ('World History',     'Essay outline: Cold War',             50, current_date + 3, 'pending', 3, null),
    ('World History',     'Flashcards: 1945-1962',               25, current_date - 2, 'completed', 2, now() - interval '2 days'),
    ('Linear Algebra',    'Matrix multiplication drill',         35, current_date - 4, 'completed', 3, now() - interval '4 days'),
    ('Organic Chemistry', 'Lab report draft',                    75, current_date + 5, 'pending', 4, null)
  ) as d(subject_name, title, estimated_minutes, due_date, status, priority, completed_at)
  join public.subjects s
    on s.user_id = p_user_id
   and s.name = d.subject_name
  where not exists (
    select 1
    from public.study_tasks t
    where t.user_id = p_user_id
      and t.title = d.title
  );

  -- --- Study sessions ------------------------------------------------------
  insert into public.study_sessions (user_id, task_id, minutes, started_at, focus_rating, note)
  select
    p_user_id,
    t.id,
    d.minutes,
    now() - d.ago,
    d.focus_rating,
    d.note
  from (values
    ('Flashcards: 1945-1962',        25, interval '2 days',  4::smallint, 'Library, good focus'),
    ('Matrix multiplication drill',  35, interval '4 days',  3,           'Interrupted twice'),
    ('Eigenvalues practice set',     20, interval '1 day',   2,           'Partial session')
  ) as d(task_title, minutes, ago, focus_rating, note)
  join public.study_tasks t
    on t.user_id = p_user_id
   and t.title = d.task_title
  where not exists (
    select 1
    from public.study_sessions s
    where s.user_id = p_user_id
      and s.task_id = t.id
      and s.minutes = d.minutes
  );

  -- --- One recovery event --------------------------------------------------
  -- Shows what the audit trail looks like before the engine exists. The ids
  -- are read from the student's own missed tasks, so the ownership trigger in
  -- db/schema.sql is satisfied.
  select coalesce(array_agg(t.id), '{}'::uuid[])
    into v_missed_ids
  from public.study_tasks t
  where t.user_id = p_user_id
    and t.status = 'missed';

  if not exists (
    select 1
    from public.recovery_events e
    where e.user_id = p_user_id
      and e.plan_id = v_plan_id
  ) then
    insert into public.recovery_events
      (user_id, plan_id, reason, missed_task_ids, actions, summary, ai_source)
    values (
      p_user_id,
      v_plan_id,
      'missed_tasks',
      v_missed_ids,
      jsonb_build_array(
        jsonb_build_object(
          'task',  'Read chapter 4: stereochemistry',
          'action', 'move',
          'from',  current_date - 3,
          'to',    current_date + 2
        ),
        jsonb_build_object(
          'task',  'Problem set 5 (reaction mechanisms)',
          'action', 'split',
          'from',  current_date - 1,
          'to',    current_date + 4
        )
      ),
      'Demo data: two missed chemistry tasks were moved to the next free slots.',
      'fallback'
    );
  end if;

  -- --- Report --------------------------------------------------------------
  select count(*)
    into v_tasks
  from public.study_tasks
  where user_id = p_user_id;

  return format(
    'Demo data ready for user %s: plan %s, %s task(s) total.',
    p_user_id, v_plan_id, v_tasks
  );
end;
$$;

comment on function public.seed_demo_data(uuid) is
  'Idempotent demo dataset for one existing student. Privileged roles only; creates no accounts and holds no credentials.';

-- A signed-in student must not be able to run this against somebody else's id.
revoke all on function public.seed_demo_data(uuid) from public, anon, authenticated;


-- =============================================================================
-- Removing the demo data again
-- =============================================================================
-- Deleting the plan removes its tasks and recovery events (ON DELETE CASCADE);
-- subjects go separately because a task's subject link is only cleared, not
-- cascaded.
--
--   delete from public.study_plans
--   where user_id = '<uuid>' and name = 'Semester recovery plan';
--
--   delete from public.subjects
--   where user_id = '<uuid>'
--     and name in ('Organic Chemistry', 'Linear Algebra', 'World History');
--
-- =============================================================================
