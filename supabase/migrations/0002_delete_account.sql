-- ============================================================================
-- Let signed-in users delete their own account.
-- Run once in the Supabase SQL editor, after 0001_init.sql. Safe to re-run.
--
-- Takes no arguments: it can only ever delete the caller (auth.uid()). The user's profile,
-- saved forecasts and risk predictions go with it (ON DELETE CASCADE in 0001_init.sql).
-- SECURITY DEFINER because users have no rights on auth.users themselves; this keeps the
-- service-role key, which can touch everyone's data, out of the API. Supabase's security
-- advisor lists such functions as a warning; here it is intended.
-- ============================================================================

create or replace function public.delete_my_account()
returns void
language plpgsql
security definer
set search_path = ''
as $$
declare
  caller uuid := auth.uid();
begin
  if caller is null then
    raise exception 'Not signed in' using errcode = '42501';
  end if;
  delete from auth.users where id = caller;
end;
$$;

revoke all on function public.delete_my_account() from public, anon;
grant execute on function public.delete_my_account() to authenticated;
