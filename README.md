# Agent Skills

[简体中文](README.zh-CN.md)

A collection of reusable skills for software teams. Each skill has its own instructions, examples, and dependencies.

## [Release Roadmap](skills/release-roadmap/README.md)

Turn a release schedule into an annual PNG timeline. Show the next market release, confirmed milestones, and tentative plans. Update the schedule with a prompt or run the Python script directly.

![Example Product roadmap with fictional releases](skills/release-roadmap/assets/preview.png)

### Try the example

Use Python 3.10 or newer. Run these commands in a terminal.

```sh
git clone https://github.com/yxmm-wxe/agent-skills.git
cd agent-skills/skills/release-roadmap
python -m pip install -r requirements.txt
python scripts/generate_roadmap.py assets/example.json --as-of 2032-05-15 -o preview.png
```

Open `preview.png` to see the sample. All product names and dates are fictional. Completion is inferred from the reference date.

### Use with an agent

Copy the entire `skills/release-roadmap` folder into your agent's skills directory. Install the dependencies from that folder in the agent's Python environment. Keep your own schedule in your project.

> Use release-roadmap to create a 2032 timeline for Example Product. Beacon 2.0 reaches code complete on May 6, dev release on May 20, and market release on June 3. Show progress as of May 15.

[Schedule format and options](skills/release-roadmap/README.md) · [Skill instructions](skills/release-roadmap/SKILL.md)

## Feedback

[Open an issue](https://github.com/yxmm-wxe/agent-skills/issues/new/choose) to tell me what you tried, where you got stuck, or what would make the skill more useful. Use fictional data in screenshots and examples.

Read the [contribution guide](CONTRIBUTING.md) before submitting a pull request.

## License

[MIT License](LICENSE)
