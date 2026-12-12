
create or replace function public.apply_recovery_schedule(
    p_plan_id uuid,
    p_actions jsonb,
    p_reason text default 'manual',
    p_summary text default null
)
returns jsonb
language plpgsql
security invoker
set search_path = ''
as $$
declare
    v_user_id uuid;
    v_plan_end_date date;
    v_today date;

    v_action jsonb;
    v_task_id uuid;

    v_expected_due_date date;
    v_expected_status text;
    v_new_due_date date;

    v_old_due_date date;
    v_task_status text;

    v_updated_count integer := 0;
    v_missed_task_ids uuid[] := array[]::uuid[];
    v_event_id uuid;

    v_actions jsonb := '[]'::jsonb;
    v_seen_ids uuid[] := array[]::uuid[];
begin
    v_user_id := auth.uid();

    if v_user_id is null then
        raise exception 'Authentication is required.';
    end if;

    -- Resolve "today" in the student's own timezone. src/services/
    -- recovery_service.py builds the preview from profiles.timezone too, so
    -- both sides agree on which day the recovery starts. Comparing the
    -- client's dates against the server's current_date instead would reject
    -- every suggested date as "in the past" whenever the two timezones
    -- disagree. An unusable timezone string must not block recovery, so fall
    -- back to UTC rather than failing the whole operation.
    begin
        select (now() at time zone coalesce(
                    nullif(btrim(p.timezone), ''),
                    'UTC'
                ))::date
        into v_today
        from public.profiles p
        where p.id = v_user_id;
    exception
        when others then
            v_today := null;
    end;

    if v_today is null then
        v_today := (now() at time zone 'UTC')::date;
    end if;

    if p_plan_id is null then
        raise exception 'Study plan ID is required.';
    end if;

    if p_actions is null
       or jsonb_typeof(p_actions) <> 'array'
       or jsonb_array_length(p_actions) = 0 then
        raise exception 'Recovery actions must be a non-empty JSON array.';
    end if;

    if p_reason is null
       or p_reason not in (
            'missed_tasks',
            'low_adherence',
            'exam_pressure',
            'manual'
       ) then
        raise exception 'Invalid recovery reason.';
    end if;

    if p_summary is not null
       and length(p_summary) > 1000 then
        raise exception 'Recovery summary is too long.';
    end if;

    -- Lock and validate the active plan.
    select sp.end_date
    into v_plan_end_date
    from public.study_plans sp
    where sp.id = p_plan_id
      and sp.user_id = v_user_id
      and sp.status = 'active'
    for update;

    if not found then
        raise exception 'Active study plan not found.';
    end if;

    -- Validate and apply each action.
    for v_action in
        select value
        from jsonb_array_elements(p_actions)
    loop
        if jsonb_typeof(v_action) <> 'object'
           or not (v_action ? 'task_id')
           or not (v_action ? 'expected_due_date')
           or not (v_action ? 'expected_status')
           or not (v_action ? 'suggested_due_date') then
            raise exception
                'Each action must contain task_id, expected_due_date, expected_status and suggested_due_date.';
        end if;

        begin
            v_task_id := (v_action ->> 'task_id')::uuid;

            v_expected_due_date :=
                (v_action ->> 'expected_due_date')::date;

            v_expected_status :=
                v_action ->> 'expected_status';

            v_new_due_date :=
                (v_action ->> 'suggested_due_date')::date;

        exception
            when others then
                raise exception
                    'Invalid task ID, expected state or suggested due date.';
        end;

        if v_task_id = any(v_seen_ids) then
            raise exception 'Duplicate task IDs are not allowed.';
        end if;

        v_seen_ids := array_append(v_seen_ids, v_task_id);

        if v_expected_due_date is null
           or v_expected_status is null
           or v_new_due_date is null then
            raise exception 'Recovery action contains missing values.';
        end if;

        if v_new_due_date < v_today then
            raise exception 'A suggested due date cannot be in the past.';
        end if;

        if v_new_due_date > v_plan_end_date then
            raise exception
                'A suggested due date cannot exceed the study plan end date.';
        end if;

        -- Lock the task and read its current state.
        select
            st.due_date,
            st.status
        into
            v_old_due_date,
            v_task_status
        from public.study_tasks st
        where st.id = v_task_id
          and st.user_id = v_user_id
          and st.plan_id = p_plan_id
        for update;

        if not found then
            raise exception
                'A recovery task was not found in this study plan.';
        end if;

        -- Reject outdated previews.
        if v_old_due_date <> v_expected_due_date
           or v_task_status <> v_expected_status then
            raise exception
                'A task changed after this recovery preview was generated. Generate a new preview.';
        end if;

        if v_task_status not in (
            'pending',
            'missed',
            'in_progress'
        ) then
            raise exception
                'A task is no longer eligible for recovery.';
        end if;

        -- Update when the date changes, and also when a missed task is
        -- recovered onto the day it already carries: leaving status =
        -- 'missed' next to a future due date would keep the task in every
        -- later recovery run and in the student's missed-task count.
        if v_new_due_date <> v_old_due_date
           or v_task_status = 'missed' then
            update public.study_tasks
            set
                original_due_date = case
                    when v_new_due_date <> v_old_due_date
                        then coalesce(original_due_date, due_date)
                    else original_due_date
                end,
                due_date = v_new_due_date,
                -- A recovered task is pending work again. completed_at is
                -- already null for 'missed' rows, so the
                -- study_tasks_completed_at_matches_status check still holds.
                status = case
                    when v_task_status = 'missed' then 'pending'
                    else status
                end,
                reschedule_count = case
                    when v_new_due_date <> v_old_due_date
                        then reschedule_count + 1
                    else reschedule_count
                end
            where id = v_task_id
              and user_id = v_user_id
              and plan_id = p_plan_id;

            if v_new_due_date <> v_old_due_date then
                v_updated_count := v_updated_count + 1;
            end if;
        end if;

        if v_task_status = 'missed' then
            v_missed_task_ids := array_append(
                v_missed_task_ids,
                v_task_id
            );
        end if;

        v_actions := v_actions || jsonb_build_array(
            jsonb_build_object(
                'task_id', v_task_id,
                'action', 'rescheduled',
                'previous_due_date', v_old_due_date,
                'suggested_due_date', v_new_due_date
            )
        );
    end loop;

    -- Record the recovery operation.
    insert into public.recovery_events (
        user_id,
        plan_id,
        reason,
        missed_task_ids,
        actions,
        summary,
        ai_message,
        ai_source
    )
    values (
        v_user_id,
        p_plan_id,
        case
            when cardinality(v_missed_task_ids) > 0
                then 'missed_tasks'
            else p_reason
        end,
        v_missed_task_ids,
        v_actions,
        p_summary,
        null,
        'none'
    )
    returning id into v_event_id;

    return jsonb_build_object(
        'success', true,
        'event_id', v_event_id,
        'updated_count', v_updated_count,
        'action_count', jsonb_array_length(v_actions)
    );
end;
$$;

revoke all on function public.apply_recovery_schedule(
    uuid, jsonb, text, text
) from public;

revoke all on function public.apply_recovery_schedule(
    uuid, jsonb, text, text
) from anon;

grant execute on function public.apply_recovery_schedule(
    uuid, jsonb, text, text
) to authenticated;
