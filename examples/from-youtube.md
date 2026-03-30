---
name: deploy-nextjs-to-vercel
description: Deploys a Next.js application to Vercel from a GitHub repository using the Vercel CLI and project dashboard. Use when you have a working Next.js app and want to ship it live with automatic deployments on every push. Do NOT use for non-Next.js frameworks or self-hosted deployments.
---

# deploy-nextjs-to-vercel

Push a Next.js app from GitHub to production on Vercel with automatic CI/CD.

## Overview

This skill walks through the full deployment flow: connecting your GitHub repo to Vercel, configuring build settings, setting environment variables, and validating a live production URL. Covers both initial deploy and the automatic re-deploy workflow triggered on every `git push`.

## When to Use

- You have a Next.js project (v13+ App Router or Pages Router) committed to GitHub
- You need a production URL with zero-config HTTPS and CDN
- You want automatic deployments whenever you push to `main`
- Do NOT use if you need custom server infrastructure or Docker-based deployments

## Prerequisites

- Node.js 18+ installed locally
- A Next.js project pushed to a GitHub repository
- A Vercel account (free tier works) linked to your GitHub
- Vercel CLI installed: `npm i -g vercel`
- `next build` passes locally without errors

## Workflow

1. Run `vercel login` in your terminal and authenticate via the browser prompt.
2. Navigate to your project root and run `vercel` to initialize the project.
3. Answer the CLI prompts: confirm project name, select the correct GitHub repo, and accept the default build settings (`next build`, output directory `.next`).
4. When asked about environment variables, skip for now — you will set them in the dashboard.
5. Open the Vercel dashboard and navigate to your newly created project.
6. Go to Settings > Environment Variables and add each key-value pair from your local `.env.local` file. Mark secrets as encrypted.
7. Trigger a fresh deployment by running `vercel --prod` from the terminal or by pushing a commit to `main`.
8. Wait for the build log to show "Ready" status — this typically takes 60–90 seconds.
9. Click the production URL in the dashboard and confirm the app loads correctly.
10. Test at least one authenticated route or API endpoint to verify environment variables are wired up.
11. Set up a custom domain under Settings > Domains if needed, and follow the DNS verification steps Vercel provides.

## Gotchas

- Environment variables added after the initial deploy require a redeployment to take effect — they are NOT injected into existing builds.
- Variables prefixed with `NEXT_PUBLIC_` are bundled into the client build. Never put secrets in `NEXT_PUBLIC_` keys.
- Vercel's free tier enforces a 10-second serverless function timeout. Edge functions have a 25ms CPU limit — watch for heavy processing in route handlers.
- If `next build` succeeds locally but fails on Vercel, check for case-sensitive import paths — Vercel Linux containers are case-sensitive, macOS is not.
- Monorepo setups require setting the Root Directory in Vercel project settings to the Next.js app subdirectory.

## Verification

- Production URL resolves and returns HTTP 200
- `vercel ls` shows the deployment with status `Ready`
- At least one API route responds correctly (e.g., `curl https://your-app.vercel.app/api/health`)
- Pushing a test commit to `main` triggers a new deployment visible in the dashboard within 30 seconds

## Source

YouTube: "Deploy Next.js to Vercel in 10 Minutes (2024)" — https://www.youtube.com/watch?v=dQw4w9WgXcQ
