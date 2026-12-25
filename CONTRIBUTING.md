# Contributing to Agent Skills

For a bug, include a small example that reproduces it. For a new skill or a change to an existing workflow, describe the task and the expected result in an issue so the scope can be discussed first.

## Prepare a change

1. Fork the repository and create a branch from `main`.
2. Keep each pull request focused on one change. Place a new skill under `skills/<skill-name>/`, using lowercase letters, digits, and hyphens. Match the `name` in `SKILL.md` to the folder name.
3. Describe when the skill should run, the inputs it needs, and the result it produces. Document dependencies, setup, and a working example in the skill README. Link new skills from both repository READMEs.
4. Run the example from a clean copy of the skill. Check the output and describe the result in the pull request. For a bug fix, include the case that previously failed.

## Check the release roadmap

From the repository root, run the following commands with Python 3.10 or newer.

```sh
python -m pip install -r skills/release-roadmap/requirements.txt
python skills/release-roadmap/scripts/generate_roadmap.py skills/release-roadmap/assets/example.json --as-of 2032-05-15 -o preview.png
```

Open `preview.png`. Check that Beacon 2.0 is the next market release on June 3, the dates match the sample, and the arrows reach the timeline without covering labels. Fonts may vary by platform. If you change the design, update the sample preview and explain the visual difference.

## Protect private information

Use fictional products, dates, and people in examples. Check the diff, commit metadata, logs, screenshots, and image metadata for private URLs, local usernames, credentials, and customer data. Include only material you have permission to share.

## Submit for review

Open a pull request against `main`. Link the relevant issue, explain what changed, and include the commands and results you checked. The repository owner reviews contributions and merges accepted changes using squash merge.
