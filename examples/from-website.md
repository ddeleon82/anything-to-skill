---
name: supabase-auth-setup
description: Configures Supabase Auth in a web application including email/password sign-up, session handling, and protected route middleware. Use when bootstrapping auth for a new project or migrating from a custom auth implementation to Supabase. Do NOT use for OAuth provider setup or enterprise SSO flows.
---

# supabase-auth-setup

Add email/password authentication to a web app using Supabase Auth with session persistence and server-side route protection.

## Overview

This skill covers the full Supabase Auth integration path: initializing the Supabase client, wiring up sign-up and sign-in forms, handling session state on both client and server, and protecting routes via middleware. Uses the `@supabase/ssr` package for Next.js App Router compatibility.

## When to Use

- Starting a new project that needs user authentication
- Replacing a custom JWT or session implementation with managed auth
- Building on Next.js App Router and need SSR-compatible session handling
- Do NOT use if you only need anonymous access or social OAuth without email/password

## Prerequisites

- A Supabase project created at supabase.com with Auth enabled (enabled by default)
- `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY` values from Project Settings > API
- Next.js 13.4+ with App Router
- Packages installed: `@supabase/supabase-js` and `@supabase/ssr`

## Workflow

1. Add your Supabase project URL and anon key to `.env.local` as `NEXT_PUBLIC_SUPABASE_URL` and `NEXT_PUBLIC_SUPABASE_ANON_KEY`.
2. Create a server-side Supabase client utility at `utils/supabase/server.ts` using `createServerClient` from `@supabase/ssr`, passing cookie handlers from `next/headers`.
3. Create a browser-side client utility at `utils/supabase/client.ts` using `createBrowserClient` for use in client components.
4. Create `middleware.ts` at the project root. Use `createServerClient` there to call `supabase.auth.getUser()` and redirect unauthenticated users away from protected routes.
5. Add the protected path patterns to the `matcher` config in `middleware.ts` so it only runs on relevant routes.
6. Build a sign-up form as a client component that calls `supabase.auth.signUp({ email, password })` on submit and handles the confirmation email step.
7. Build a sign-in form that calls `supabase.auth.signInWithPassword({ email, password })` and redirects to the dashboard on success.
8. Add a sign-out button that calls `supabase.auth.signOut()` and redirects to the home page.
9. In server components that need the current user, call `supabase.auth.getUser()` using the server client — never rely on `getSession()` alone for security-sensitive decisions.
10. Enable email confirmation in the Supabase dashboard under Authentication > Email Templates if you want to verify addresses before allowing sign-in.
11. Test the full flow: sign up, confirm email (or disable confirmation for dev), sign in, access a protected route, sign out, verify redirect.

## Gotchas

- `getSession()` reads from the cookie without re-validating with the server — use `getUser()` for any server-side authorization check to prevent JWT spoofing.
- The anon key is safe to expose client-side. The service role key is NOT — never put it in `NEXT_PUBLIC_` variables or ship it to the browser.
- Supabase Auth emails (confirmation, password reset) come from a shared Supabase domain on free plans. Set up a custom SMTP provider before going to production to avoid deliverability issues.
- Session cookies are HTTP-only and handled by `@supabase/ssr` automatically — do not manually set or read auth cookies.
- If middleware runs on API routes, confirm requests will be blocked before they reach the handler — ensure your matcher excludes `_next/static`, `_next/image`, and `favicon.ico`.

## Verification

- Signing up with a new email creates a row in the `auth.users` table visible in the Supabase dashboard
- Accessing a protected route without a session redirects to the sign-in page
- After sign-in, the session persists across page refreshes
- `supabase.auth.getUser()` returns the correct user object in a server component on the protected route
- Signing out clears the session cookie and redirects as expected

## Source

Supabase Docs: "Set up Auth with Next.js" — https://supabase.com/docs/guides/auth/server-side/nextjs
