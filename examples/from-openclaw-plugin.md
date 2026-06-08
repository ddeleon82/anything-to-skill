---
name: tweetclaw-openclaw-workflow
description: Build an approval-aware X/Twitter agent workflow with TweetClaw in OpenClaw. Use when converting OpenClaw plugin docs into a reusable social research or posting skill. Do NOT use for direct X API calls or credential sharing.
source: https://github.com/Xquik-dev/tweetclaw
extracted: 2026-06-08
source_age: "current repository docs"
---

# tweetclaw-openclaw-workflow

Build an OpenClaw workflow that uses TweetClaw for X/Twitter research, account lookup, follower export, and
approval-gated posting while keeping OpenClaw responsible for tool approval.

## Overview

This skill turns TweetClaw's OpenClaw plugin documentation into a reusable agent workflow. Use it to collect public
X/Twitter context, prepare source packets, and route write-like actions through OpenClaw approval prompts instead of
copying credentials or bypassing the plugin.

## When to Use

- You need an agent workflow for searching tweets or tweet replies.
- You need user lookup, follower export, media context, monitors, webhooks, or giveaway draw inputs.
- You want an OpenClaw plugin boundary around posting, replying, or direct-message actions.
- Do NOT use for raw X API calls, local CLI auth, scraping private sessions, or moving credentials between tools.

## Prerequisites

- OpenClaw is installed and available on the user's machine.
- TweetClaw is installed as the OpenClaw plugin from the current documented package source.
- The user has configured the required TweetClaw and Xquik account settings outside the generated skill.
- The workflow has a clear user request, search target, account, or posting draft.

## Workflow

1. Confirm whether the request is read-only research or a write-like action such as posting, replying, or direct
   messaging.
2. For read-only research, ask TweetClaw for the smallest useful data set first, such as tweet search results, reply
   search results, user lookup data, or follower export rows.
3. Save the returned source context as a dated source packet with query, account, capture time, and result IDs.
4. Use the source packet to support the downstream task, such as summarization, CRM enrichment, moderation triage, or
   campaign planning.
5. For write-like actions, keep the draft and target explicit, then let OpenClaw display the TweetClaw approval prompt
   before execution.
6. After an approved write action, record the tool result, post ID when present, and any follow-up monitoring request.
7. Do not reuse stale source packets for unrelated requests. Regenerate them when the topic, account, or capture date
   no longer matches.

## Gotchas

- TweetClaw is an OpenClaw plugin surface, not an `xr`, browser-cookie, or raw X API backend.
- Do not copy API keys, cookies, tokens, or account secrets into the generated skill.
- Do not claim reach, impressions, or ranking outcomes from the collected source packet.
- Keep scheduling, analytics, scoring, and drafting decisions in the downstream workflow that owns them.

## Verification

- The generated workflow separates read-only source collection from write-like actions.
- Every write-like action stays behind the OpenClaw approval prompt.
- Source packets include query or account context plus capture time.
- No credentials or private session material appear in `SKILL.md`, diagnostics, or examples.
- Links in the source section resolve successfully.

## Source

- **URL:** https://github.com/Xquik-dev/tweetclaw
- **Title:** TweetClaw OpenClaw plugin documentation
- **Date:** current repository docs checked 2026-06-08
- **Extracted:** 2026-06-08
