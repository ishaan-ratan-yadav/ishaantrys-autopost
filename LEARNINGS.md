# @ishaantrys learning loop (read before making ANY new reel or caption)

Every batch must beat the last one. This file holds what the data has proven. Update it after every batch report.

## How the loop works
1. `tools/ig_scheduler.py` (every 10 min) posts due trials and pulls insights at 24/48/72 h into `ready/posted.json`. It writes `ready/REPORT.md`.
2. After all 3 versions of a reel reach 48 h: winner = lowest `reels_skip_rate`, then highest `ig_reels_avg_watch_time`, then shares. Ishaan shares the winner to everyone in the app; the API can't do that step.
3. Every week (or when a batch finishes), Claude reads REPORT.md and updates the scoreboard below:
   - which lever wins (A scenario / B question / C contrarian)
   - which hook words, lengths and topics win
4. The next batch uses the winners as the default and spends about 1/3 of trials on a new challenger. Never stop testing.
5. When a lever wins 4 of 5 reels, it becomes the template for NEW content (phase 2). Keep testing hooks inside it.

## Scoreboard (fill from REPORT.md)
| batch | reel | A scenario | B question | C contrarian | winner | note |
|---|---|---|---|---|---|---|
| 1 | R1 free sample | | | | | |
| 1 | R2 drive portfolio | | | | | |
| 1 | R3 invoice | | | | | |
| 1 | R4 IG proposal | | | | | |
| 1 | R5 sales | | | | | |

## Proven rules (only add with data)
- (none yet; batch 1 posts 30 Nov – 3 Dec 2026, 4 a day; full results Sun 6 Dec)

## Starting assumptions (from research, not yet proven on this account)
- Frame 0 = face or card + text, never a flash or effect. Text on screen from frame 0, spoken hook by 1 s.
- Look: serif italic hook + yellow label pill, lowercase Inter captions, soft shadow, no outline (research/04).
- Length: contrarian 7–15 s, scenario/question 15–30 s.
- Caption: line 1 = hook + search words, 1 CTA, 5 hashtags max.
- Times: 13:00 / 18:30 / 21:30 IST. Check the app's "Most active times" and adjust.

## Platform facts checked (30 Nov 2026 research)
- Scheduling / API posting does NOT cut reach: Mosseri, Mar 2025 Q&A ("will not affect your reach one way or the other"). The Hootsuite 2025 test found no penalty. Posting by hand from the phone is no boost.
- Edits app: a small boost "for now" (Mosseri), not permanent. Instagram first said the "Made with Edits" tag gets no ranking. A cheap optional extra, not a lever.
- Real penalties: other apps' watermarks (TikTok/CapCut logos) and reposted or unoriginal content. Our re-edits are Ishaan's own footage with no watermarks, so they're fine.
- The API (Instagram Login) can't add IG library music. That doesn't matter while reels are voice-only; use the app if a trending sound is ever needed.

## Next batches queued
- Batch 2: the next 2024 reels (contract, email campaigns, scope of work, pricing, leads). The transcripts in work/transcripts_v3.json need a gap check first.
- Phase 2 new content: series ideas in PLAYBOOK §8.
