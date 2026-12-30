# Sign-in and accounts: dashboard setup

The code is in `frontend/src/components/auth/`, `frontend/src/components/account/` and
`src/api/me.py`; the design is in `docs/superpowers/specs/2026-12-30-authentication-design.md`.
These settings live in dashboards, so they have to be made by hand. Type every secret
straight into Supabase: none belongs in the repository, on Render or on Vercel.

## 1. Account deletion (done on the live project on 30 Dec 2026)

For a new Supabase project:

Supabase > **SQL Editor** > New query: paste `supabase/migrations/20261230141223_delete_account.sql` and **Run**.
Without it, "Delete my account" shows an error and deletes nothing.

## 2. Google sign-in

1. https://console.cloud.google.com > create a project (e.g. `airware`).
2. **Google Auth Platform** (OAuth consent screen): app name Airware, audience **External**, your support email.
   Only the basic scopes are needed: `openid`, `email`, `profile`.
3. **Clients** > Create client > **Web application**:
   - Authorised JavaScript origins: the Vercel address, and `http://localhost:3000`.
   - Authorised redirect URI: `https://<project-ref>.supabase.co/auth/v1/callback`
     (Supabase shows the exact address in the next step).
4. Supabase > **Authentication** > **Sign In / Providers** > **Google**: turn it on, paste the client ID and secret, save.
5. Back in Google, **Branding**: leave the logo empty (adding one can trigger a review); home page = the site address; privacy policy = `https://<your-site>/privacy`; authorised domains = the site and `<project-ref>.supabase.co`.
6. **Audience** > **Publish app**. While it is in testing, only the test users you list can sign in.

The "Continue with Google" button appears on the site by itself once step 4 is saved.

## 3. Email delivery

Supabase's built-in email service delivers only to members of the Supabase team, a few an hour. For
everyone else, connect an SMTP service:

- **You own a domain:** Resend, Brevo or similar; verify the domain by adding the DNS records they show.
- **No domain:** choose a service that lets you verify a single sender address (Brevo does, for example).
  More of these emails land in spam, so Google sign-in is the safer route for visitors.

Then Supabase > **Authentication** > **Emails** > **SMTP Settings**: enable custom SMTP and enter the host, port,
user, password and sender. The limit becomes 30 emails an hour; change it under **Rate Limits**.

## 4. Other settings to check

- **URL Configuration**: Site URL = the Vercel address; Redirect URLs include `https://<your-site>/**` and
  `http://localhost:3000/**`. Reset links use `/reset-password`, which the first pattern covers.
- **Sign In / Providers** > **Email**: keep **Confirm email** on and set the minimum password length to **8**, to match the site.

## 5. Try it on the live site

1. Create an account with an address outside your Supabase team; open the link.
2. Sign out, use **Forgot password?**, open the link and set a new password.
3. Sign in with Google.
4. **Account** > **Delete my account**; signing in again should fail.
