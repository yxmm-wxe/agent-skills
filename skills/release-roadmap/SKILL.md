---
name: release-roadmap
description: Create or update a yearly release roadmap PNG from product schedules. Use for release timelines, milestone changes, CC, DEV and MKT dates, tentative release windows, and dated previews for product or engineering reviews. Also applies to 发布路线图、版本排期、里程碑更新 and Roadmap 图片.
---

# Release roadmap

Use `scripts/generate_roadmap.py` relative to this skill. The renderer requires Python 3.10+ and Pillow. Reply in the user's language and use English labels in the image.

## Prepare the schedule

1. Use the requested JSON file or locate the matching product and year in the working project. Ask for the target if several files match. For a new schedule, use `assets/example.json` as a schema reference and save the user's data in their working project. The bundled example is fictional.
2. Set `product`, `year`, and `releases`. Give each release a `name`, distinct dark hex `color`, `side` (`above` or `below`), and `milestones`. Keep existing colors and dates unless the user requests changes. Put overlapping releases on opposite sides. A milestone can override its release's `side`.
3. Give each milestone a `stage` and exactly one date field in the selected year. Use `date` for `YYYY-MM-DD`, `window` for two ascending `YYYY-MM` strings, or `from_month` for a starting month. Split cross-year plans by year.
4. Use `CC` for code complete, `DEV` for development release, and `MKT` for market release. Keep estimates explicit. `MKT est.`, `Plan`, `Target`, month windows and open-ended dates default to tentative. A milestone's `tentative` boolean overrides its release's setting. When confirmed, use the exact date and formal stage and clear obsolete estimates.

## Render and verify

Run `python <skill-dir>/scripts/generate_roadmap.py <project-dir>/roadmap.json` with resolved paths. The default PNG is saved beside the configuration. Use `--as-of YYYY-MM-DD` for a separate dated preview or `--output` for a specific destination.

Use the default `tiles` layout and `status` theme. Keep the product title, Next Market Release, As of date, divider, and equal-width months. Blue indicates confirmed milestones. Earlier confirmed dates are treated as completed and shown in mint with a check. Dashed frames mark tentative dates. Treat these as schedule-based statuses.

Inspect the PNG. Verify dates, the next confirmed market release, and arrow alignment. Resolve same-day conflicts by moving a milestone to the opposite side. Try `--width 2160` for dense layouts. Preserve dates when adjusting placement. Return links to the PNG and any updated schedule, and summarize changes and pending dates.
