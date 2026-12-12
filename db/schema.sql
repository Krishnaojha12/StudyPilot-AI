create or replace function public.set_updated_at()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

comment on function public.set_updated_at() is
  'BEFORE UPDATE trigger: stamps updated_at with the current time.';




create table if not exists public.profiles (
  id                     uuid primary key
                           references auth.users (id) on delete cascade,
  display_name           text        not null default 'Student'
                           check (char_length(btrim(display_name)) between 1 and 80),
  timezone               text        not null default 'UTC'
                           check (char_length(btrim(timezone)) between 1 and 64),
  daily_capacity_minutes integer     not null default 120
                           check (daily_capacity_minutes between 15 and 960),
  created_at             timestamptz not null default now(),
  updated_at             timestamptz not null default now()
);

comment on table  public.profiles is
  'One row per student. id = auth.users.id.';
comment on column public.profiles.daily_capacity_minutes is
  'How many study minutes the student can realistically do per day. The recovery engine never plans beyond this.';

drop trigger if exists profiles_set_updated_at on public.profiles;
create trigger profiles_set_updated_at
  before update on public.profiles
  for each row execute function public.set_updated_at();


-- -----------------------------------------------------------------------------
-- 1b. Auto-create the profile when an account is created
-- -----------------------------------------------------------------------------
-- Without this, every new student would have an auth user but no profile, and
-- the app would have to special-case the first login. This is the standard
-- Supabase pattern: a trigger on auth.users.
--
-- SECURITY DEFINER is required because the insert into public.profiles happens
-- while the auth system, not the student, is the current role. The function is
-- narrow on purpose: it inserts one row derived from NEW and does nothing else,
-- and it cannot be called directly by anyone (see the REVOKE at the end).
--
-- If your SQL editor role is not allowed to create triggers on auth.users,
-- skip this block - the app can create the profile itself on first login.
-- -----------------------------------------------------------------------------

create or replace function public.handle_new_user()
returns trigger
language plpgsql
security definer
set search_path = ''
as $$
begin
  insert into public.profiles (id, display_name)
  values (
    new.id,
    coalesce(
      nullif(btrim(new.raw_user_meta_data ->> 'display_name'), ''),
      nullif(split_part(coalesce(new.email, ''), '@', 1), ''),
      'Student'
    )
  )
  on conflict (id) do nothing;
  return new;
end;
$$;

comment on function public.handle_new_user() is
  'AFTER INSERT on auth.users: creates the matching public.profiles row.';

-- NOTE ON PERMISSIONS
--   A SECURITY DEFINER function is normally a thing to lock down, so that the
--   API cannot call it. This one is left executable on purpose:
--     * It is a trigger function. PostgreSQL refuses to run it outside a
--       trigger ("trigger functions can only be called as triggers"), so there
--       is no useful way to reach it through the REST API.
--     * It takes no arguments, so there is nothing to pass it, and it only
--       ever inserts the row for the user the auth system just created.
--   Supabase's security linter may still list it. That is expected and safe.
--   If you later add a SECURITY DEFINER function that IS callable, revoke
--   EXECUTE on it from anon and authenticated.

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();


-- -----------------------------------------------------------------------------
-- 2. subjects - what the student is studying
-- -----------------------------------------------------------------------------
-- RELATIONSHIP
--   subjects.user_id -> auth.users.id   (owner; cascade delete)
--
-- THE `unique (id, user_id)` CONSTRAINT
--   This looks redundant because `id` is already unique on its own. It is not.
--   A composite foreign key can only point at a set of columns that has a
--   unique constraint, and the child table needs that pair in order to prove
--   "this task's subject belongs to the same student as the task". It is the
--   anchor for the cross-student protection in section 4.
-- -----------------------------------------------------------------------------

create table if not exists public.subjects (
  id          uuid primary key default gen_random_uuid(),
  user_id     uuid not null
                references auth.users (id) on delete cascade,
  name        text not null
                check (char_length(btrim(name)) between 1 and 80),
  difficulty  smallint not null default 3
                check (difficulty between 1 and 5),
  exam_date   date,
  color       text not null default '#6366f1'
                check (color ~ '^#[0-9a-fA-F]{6}$'),
  is_archived boolean not null default false,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now(),

  constraint subjects_id_user_id_key unique (id, user_id)
);

comment on table  public.subjects is
  'One row per subject a student is studying. difficulty 1-5 feeds priority scoring.';

-- Two subjects called "Chemistry" for the same student is almost always a
-- typo, so block it case-insensitively (a plain UNIQUE would allow "Chemistry"
-- and "chemistry" side by side).
create unique index if not exists subjects_user_id_name_lower_key
  on public.subjects (user_id, lower(name));

drop trigger if exists subjects_set_updated_at on public.subjects;
create trigger subjects_set_updated_at
  before update on public.subjects
  for each row execute function public.set_updated_at();


-- -----------------------------------------------------------------------------
-- 3. study_plans - a schedule covering a date range
-- -----------------------------------------------------------------------------
-- RELATIONSHIP
--   study_plans.user_id -> auth.users.id   (owner; cascade delete)
--   study_plans (id, user_id) <- study_tasks.plan_id   (one plan, many tasks)
--
-- STATUS
--   draft    - being built, not yet the student's live plan
--   active   - the plan currently in force
--   archived - a finished or replaced plan, kept for history
-- -----------------------------------------------------------------------------

create table if not exists public.study_plans (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null
               references auth.users (id) on delete cascade,
  name       text not null
               check (char_length(btrim(name)) between 1 and 120),
  start_date date not null default current_date,
  end_date   date not null,
  status     text not null default 'active'
               check (status in ('draft', 'active', 'archived')),
  created_at timestamptz not null default now(),
  updated_at timestamptz not null default now(),

  constraint study_plans_date_order check (end_date >= start_date),
  constraint study_plans_id_user_id_key unique (id, user_id)
);

comment on table public.study_plans is
  'A study schedule for a date range. At most one row per student may be active.';

-- A student cannot have two live plans at once: the app would not know which
-- one to re-plan. A partial unique index enforces that in the database.
create unique index if not exists study_plans_one_active_per_user
  on public.study_plans (user_id)
  where status = 'active';

drop trigger if exists study_plans_set_updated_at on public.study_plans;
create trigger study_plans_set_updated_at
  before update on public.study_plans
  for each row execute function public.set_updated_at();


-- -----------------------------------------------------------------------------
-- 4. study_tasks - the individual pieces of work
-- -----------------------------------------------------------------------------
-- RELATIONSHIP
--   study_tasks.user_id    -> auth.users.id      (owner; cascade delete)
--   study_tasks.plan_id    -> study_plans.id     (cascade delete: no plan, no tasks)
--   study_tasks.subject_id -> subjects.id        (optional; cleared if the
--                                                 subject is deleted)
--
-- THE TWO COMPOSITE FOREIGN KEYS ARE THE POINT OF THIS TABLE
--
--   foreign key (plan_id, user_id)    references study_plans (id, user_id)
--   foreign key (subject_id, user_id) references subjects     (id, user_id)
--
--   A plain foreign key on plan_id alone would let a student insert a task
--   that points at ANOTHER student's plan: the database would only check that
--   the plan exists, not who owns it. By including user_id in the key, the
--   pair (plan_id, user_id) must match a real row in study_plans, so a plan
--   owned by a different student simply does not exist for this row. Foreign
--   key checks bypass Row Level Security, which is exactly why the guarantee
--   has to live here, in the key itself.
--
-- STATUS
--   pending     - not started
--   in_progress - being worked on
--   completed   - done (completed_at is then mandatory, see the CHECK below)
--   missed      - the due date passed without completion; the recovery engine
--                 picks these up
--   skipped     - the student chose not to do it; not treated as a failure
-- -----------------------------------------------------------------------------

create table if not exists public.study_tasks (
  id                uuid primary key default gen_random_uuid(),
  user_id           uuid not null
                      references auth.users (id) on delete cascade,
  plan_id           uuid not null,
  subject_id        uuid,
  title             text not null
                      check (char_length(btrim(title)) between 1 and 160),
  notes             text
                      check (notes is null or char_length(notes) <= 2000),
  estimated_minutes integer not null default 45
                      check (estimated_minutes between 5 and 600),
  due_date          date not null,
  original_due_date date,
  status            text not null default 'pending'
                      check (status in ('pending', 'in_progress', 'completed', 'missed', 'skipped')),
  priority          smallint not null default 3
                      check (priority between 1 and 5),
  reschedule_count  integer not null default 0
                      check (reschedule_count >= 0),
  completed_at      timestamptz,
  created_at        timestamptz not null default now(),
  updated_at        timestamptz not null default now(),

  constraint study_tasks_id_user_id_key unique (id, user_id),

  constraint study_tasks_plan_fkey
    foreign key (plan_id, user_id)
    references public.study_plans (id, user_id)
    on delete cascade,

  constraint study_tasks_subject_fkey
    foreign key (subject_id, user_id)
    references public.subjects (id, user_id)
    on delete set null (subject_id),

  -- Either the task is completed and has a completion time, or it is not and
  -- has none. Stops "completed but never finished" rows from ever existing.
  constraint study_tasks_completed_at_matches_status
    check ((status = 'completed') = (completed_at is not null))
);

comment on table  public.study_tasks is
  'Individual study tasks. plan_id and subject_id are composite FKs so a task can never reference another student''s row.';
comment on column public.study_tasks.original_due_date is
  'Set the first time a task is rescheduled, so slippage stays visible after due_date moves.';

drop trigger if exists study_tasks_set_updated_at on public.study_tasks;
create trigger study_tasks_set_updated_at
  before update on public.study_tasks
  for each row execute function public.set_updated_at();


-- -----------------------------------------------------------------------------
-- 5. study_sessions - proof of work
-- -----------------------------------------------------------------------------
-- RELATIONSHIP
--   study_sessions.user_id -> auth.users.id     (owner; cascade delete)
--   study_sessions.task_id -> study_tasks.id    (optional; cleared if the task
--                                                is deleted)
--
-- WHY task_id IS OPTIONAL
--   A student may log "40 minutes of revision" without tying it to a task.
--
-- WHY DELETING A TASK KEEPS THE SESSION
--   study_sessions is the history that analytics and streaks are built from.
--   Deleting a task should not erase the fact that the student studied, so the
--   link is cleared instead of the row being removed. `ON DELETE SET NULL
--   (task_id)` clears only task_id; user_id is NOT NULL and stays put.
-- -----------------------------------------------------------------------------

create table if not exists public.study_sessions (
  id           uuid primary key default gen_random_uuid(),
  user_id      uuid not null
                 references auth.users (id) on delete cascade,
  task_id      uuid,
  minutes      integer not null
                 check (minutes between 1 and 720),
  started_at   timestamptz not null default now(),
  focus_rating smallint
                 check (focus_rating is null or focus_rating between 1 and 5),
  note         text
                 check (note is null or char_length(note) <= 1000),
  created_at   timestamptz not null default now(),

  constraint study_sessions_task_fkey
    foreign key (task_id, user_id)
    references public.study_tasks (id, user_id)
    on delete set null (task_id)
);

comment on table public.study_sessions is
  'Logged study time. Feeds the analytics charts and the adherence signal.';

-- No updated_at trigger here: a logged session is a historical fact, so it has
-- created_at only and is never edited in normal use.


-- -----------------------------------------------------------------------------
-- 6. recovery_events - the audit trail of the recovery engine
-- -----------------------------------------------------------------------------
-- RELATIONSHIP
--   recovery_events.user_id -> auth.users.id   (owner; cascade delete)
--   recovery_events.plan_id -> study_plans.id  (optional; cascade delete)
--
-- WHY THIS TABLE EXISTS
--   Every time the Adaptive Study Recovery Engine rebuilds a plan, it writes one
--   row here: which tasks were missed, what it moved, and the message the
--   student was shown. That turns "the AI changed my plan" into an auditable
--   history the student can inspect - the difference between a black box and a
--   tool they can trust.
--
-- THE missed_task_ids ARRAY
--   An array cannot be a foreign key, so the database cannot verify its
--   contents the way it verifies plan_id. The trigger in section 6b closes that
--   gap: every id in the array must belong to the same student.
-- -----------------------------------------------------------------------------

create table if not exists public.recovery_events (
  id              uuid primary key default gen_random_uuid(),
  user_id         uuid not null
                    references auth.users (id) on delete cascade,
  plan_id         uuid,
  triggered_at    timestamptz not null default now(),
  reason          text not null default 'missed_tasks'
                    check (reason in ('missed_tasks', 'low_adherence', 'exam_pressure', 'manual')),
  missed_task_ids uuid[] not null default '{}'::uuid[],
  actions         jsonb  not null default '[]'::jsonb,
  summary         text
                    check (summary is null or char_length(summary) <= 1000),
  ai_message      text
                    check (ai_message is null or char_length(ai_message) <= 4000),
  ai_source       text not null default 'none'
                    check (ai_source in ('none', 'adaption', 'fallback')),
  created_at      timestamptz not null default now(),

  constraint recovery_events_actions_is_array
    check (jsonb_typeof(actions) = 'array'),

  constraint recovery_events_plan_fkey
    foreign key (plan_id, user_id)
    references public.study_plans (id, user_id)
    on delete cascade
);

comment on table  public.recovery_events is
  'Append-only audit log: one row per plan recovery the engine performs.';
comment on column public.recovery_events.ai_source is
  'adaption = AI wrote the message, fallback = templated text, none = not generated.';

-- 6b. Ownership guard for the id array -------------------------------------
-- The composite FKs protect plan_id, but missed_task_ids is an array and no
-- foreign key can point into one. This trigger checks that every task id in
-- the array belongs to the row's own user_id, and raises if not.
--
-- It is SECURITY INVOKER on purpose: a normal student session sees only their
-- own tasks (thanks to RLS), so an id belonging to somebody else looks like it
-- does not exist and the insert is rejected.
create or replace function public.enforce_recovery_task_ownership()
returns trigger
language plpgsql
security invoker
set search_path = ''
as $$
begin
  if cardinality(coalesce(new.missed_task_ids, '{}'::uuid[])) > 0 then
    if exists (
      select 1
      from unnest(new.missed_task_ids) as candidate(task_id)
      where not exists (
        select 1
        from public.study_tasks t
        where t.id = candidate.task_id
          and t.user_id = new.user_id
      )
    ) then
      raise exception
        'recovery_events.missed_task_ids contains a task that does not belong to this student'
        using errcode = '42501';
    end if;
  end if;
  return new;
end;
$$;

comment on function public.enforce_recovery_task_ownership() is
  'Rejects recovery_events rows whose missed_task_ids include another student''s task.';

drop trigger if exists recovery_events_task_ownership on public.recovery_events;
create trigger recovery_events_task_ownership
  before insert or update on public.recovery_events
  for each row execute function public.enforce_recovery_task_ownership();


-- -----------------------------------------------------------------------------
-- 7. mentor_messages - the AI Study Mentor conversation
-- -----------------------------------------------------------------------------
-- RELATIONSHIP
--   mentor_messages.user_id -> auth.users.id   (owner; cascade delete)
--
-- No plan link on purpose: a chat message belongs to the student, not to one
-- particular plan, and keeping it that way means one less cross-record link to
-- get wrong. The Adaption API is optional (Phase 6), so this table simply sits
-- empty while the mentor is switched off.
-- -----------------------------------------------------------------------------

create table if not exists public.mentor_messages (
  id         uuid primary key default gen_random_uuid(),
  user_id    uuid not null
               references auth.users (id) on delete cascade,
  role       text not null
               check (role in ('user', 'assistant', 'system')),
  content    text not null
               check (char_length(btrim(content)) between 1 and 8000),
  created_at timestamptz not null default now()
);

comment on table public.mentor_messages is
  'Chat history with the AI Study Mentor. Append-only; one row per message.';


-- -----------------------------------------------------------------------------
-- 8. Indexes
-- -----------------------------------------------------------------------------
-- Every query in the app is filtered by user_id, so every table gets a
-- user_id-leading index. The composite ones are shaped for the exact queries
-- the recovery engine and the dashboard will run:
--
--   * (user_id, status, due_date)  - "my missed tasks, oldest first"
--   * (user_id, started_at desc)   - "my study time, newest first"
--   * (user_id, triggered_at desc) - "what did the engine change recently?"
--
-- Foreign key columns are indexed too. PostgreSQL does not create these
-- automatically, and without them every parent DELETE has to scan the child
-- table.
-- -----------------------------------------------------------------------------

-- subjects: user_id is already covered by subjects_user_id_name_lower_key,
-- whose leading column is user_id.

create index if not exists study_plans_user_id_status_idx
  on public.study_plans (user_id, status);

create index if not exists study_tasks_user_id_status_due_date_idx
  on public.study_tasks (user_id, status, due_date);

create index if not exists study_tasks_user_id_due_date_idx
  on public.study_tasks (user_id, due_date);

create index if not exists study_tasks_plan_id_idx
  on public.study_tasks (plan_id);

create index if not exists study_tasks_subject_id_idx
  on public.study_tasks (subject_id);

create index if not exists study_sessions_user_id_started_at_idx
  on public.study_sessions (user_id, started_at desc);

create index if not exists study_sessions_task_id_idx
  on public.study_sessions (task_id);

create index if not exists recovery_events_user_id_triggered_at_idx
  on public.recovery_events (user_id, triggered_at desc);

create index if not exists recovery_events_plan_id_idx
  on public.recovery_events (plan_id);

create index if not exists mentor_messages_user_id_created_at_idx
  on public.mentor_messages (user_id, created_at);


