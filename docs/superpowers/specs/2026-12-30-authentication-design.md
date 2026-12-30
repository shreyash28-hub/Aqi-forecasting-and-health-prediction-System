# Sign-in and accounts: design and build plan

Approved 30 Dec 2026.

**Why:** anyone who finds Airware should be able to create an account, get back into it, and
trust it with health details. Before this, Supabase's built-in mailer reached only the project
team, a forgotten password meant a lost account, and an account could not be deleted.

**Not included:** two-step login, phone codes, other social logins, changing the email address.

## Behaviour

| Area | Rule |
|---|---|
| Google | "Continue with Google" above the email form, shown only while the provider is on in Supabase |
| Sign up | New passwords need 8+ characters (older, shorter ones still sign in). An email that already has an account says so |
| Confirmation email | Can be sent again after 60 seconds, from "Check your email", after "confirm your email first", and after an expired link |
| Forgot password | Same answer whether or not the account exists. The link opens `/reset-password`; saving signs out other devices |
| Account page (`/account`) | Change password (asks for the current one), sign out on all devices, delete account (type DELETE) |
| Sign out (menu) | This device only |
| `next=` redirects | Only to a path on this site |

## Approaches

- **Deleting an account:** a database function that deletes only its caller (chosen), or the API
  holding the service-role key. The key can read and delete everyone's data, so the API stays without it.
- **Link flow:** the current token-in-link flow (kept) or PKCE. PKCE links open only in the browser
  that asked for them, which breaks opening the email on a phone.
- **Email:** Google sign-in needs none; email accounts need an SMTP service set in the dashboard.

## Build steps

1. `supabase/migrations/20261230141223_delete_account.sql`, `SupabaseClient.delete_account`,
   `DELETE /api/me/account`; tests: only the caller's data goes, the token stops working at once,
   sign-in is required, a missing function gives a clear 503.
2. `lib/auth-redirect.ts` (what an email link brought back), `lib/auth.ts` (error wording, rules,
   Google check), sign-in page, `/reset-password`.
3. `/account` and the menu entry; landing page privacy text.
4. Browser check of every flow against a local stand-in for Supabase Auth; lint, types, build.
5. `docs/authentication.md`: dashboard steps.
