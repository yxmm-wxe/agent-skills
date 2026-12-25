# Release Roadmap

Turn a JSON release schedule into a single, presentation-ready annual timeline. Run the Python script directly or use it as an agent skill to update milestones in plain language.

![Fictional release schedule showing completed, confirmed, and tentative milestones on May 15, 2032](assets/preview.png)

## Try it locally

Use Python 3.10 or newer. The renderer runs locally with Pillow.

```sh
git clone https://github.com/yxmm-wxe/release-roadmap.git
cd release-roadmap
python -m pip install -r requirements.txt
python scripts/generate_roadmap.py assets/example.json --as-of 2032-05-15 -o preview.png
```

Open `preview.png` to see the example above. The product, versions, and dates are fictional.

## Use your own schedule

Copy [the example](assets/example.json) to `roadmap.json` in your working directory. Edit the product, year, and releases, then run this command from the repository root.

```sh
python scripts/generate_roadmap.py roadmap.json -o roadmap.png
```

The PNG shows the date it was generated. Run the command again to refresh it. Use `--as-of YYYY-MM-DD` to simulate another day.

| Field | Example | Meaning |
| --- | --- | --- |
| `date` | `"2032-06-03"` | A specific day |
| `window` | `["2032-09", "2032-10"]` | A range of months |
| `from_month` | `"2032-11"` | November or later |

Use one date field per milestone. Set `stage` to `CC` for code complete, `DEV` for development release, or `MKT` for market release. A release can have just one milestone. For overlapping releases, set one `side` to `above` and the other to `below`. Two milestones on the same day need opposite sides.

- **Blue** marks confirmed milestones on or after the reference date.
- **Mint with a check** marks earlier confirmed milestones. Completion is inferred from the schedule. The script does not query a release tracker.
- **Dashed outlines** mark tentative plans. Month ranges, open-ended dates, `Plan`, `Target`, and `MKT est.` default to tentative. Set `"tentative": true` for an unconfirmed exact date.

The header highlights the next confirmed `MKT` date in the selected year. Try `--width 2160` for dense schedules or `--scale 3` for a higher-resolution image. Run `python scripts/generate_roadmap.py --help` for more options.

## Use as an agent skill

For an agent that supports `SKILL.md`, put this repository in a folder named `release-roadmap` under its skills directory. Keep `scripts/` and `assets/` alongside [SKILL.md](SKILL.md). Install Pillow in the Python environment used by the agent.

Try this prompt with the example schedule copied into your project.

> Use release-roadmap to move the Beacon 2.0 market release to June 10, 2032. Keep the other dates and render a preview as of May 15, 2032.

## Feedback

[Open an issue](https://github.com/yxmm-wxe/release-roadmap/issues) to share how you use the roadmap or report a layout problem. A small fictional schedule, the command you ran, and a screenshot help reproduce rendering issues.
