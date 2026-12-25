# Agent Skills

[English](README.md)

面向软件团队的个人技能集合。每个技能都可以独立使用，目录内包含操作说明、示例和依赖清单。

## [Release Roadmap · 年度发布路线图](skills/release-roadmap/README.md)

将版本排期绘制成一张全年时间轴，突出下一次市场发布，区分已完成、已确认和待定节点。可以用自然语言调整排期，也可以直接运行 Python 脚本生成 PNG。

![虚构产品的年度发布路线图](skills/release-roadmap/assets/preview.png)

### 运行示例

准备 Python 3.10 或更高版本，在终端运行以下命令。

```sh
git clone https://github.com/yxmm-wxe/agent-skills.git
cd agent-skills/skills/release-roadmap
python -m pip install -r requirements.txt
python scripts/generate_roadmap.py assets/example.json --as-of 2032-05-15 -o preview.png
```

打开 `preview.png` 即可查看示例。图中产品、版本及排期均为虚构数据。早于参考日期的已确认节点会按计划推定为已完成。

### 在智能体中使用

将 `skills/release-roadmap` 整个文件夹复制到智能体的技能目录，在智能体使用的 Python 环境中安装该目录下 `requirements.txt` 列出的依赖。自己的排期文件保存在项目中。

> 使用 release-roadmap 为 Example Product 生成 2032 年路线图。Beacon 2.0 的 CC 是 5 月 6 日，DEV 是 5 月 20 日，MKT 是 6 月 3 日。请展示截至 5 月 15 日的进度。

[排期字段和命令参数](skills/release-roadmap/README.md) · [技能说明](skills/release-roadmap/SKILL.md)

## 使用反馈

欢迎在 [Issues](https://github.com/yxmm-wxe/agent-skills/issues/new/choose) 分享使用场景、遇到的问题或改进建议。请用虚构数据制作截图和复现示例。

提交 PR 前，请阅读[贡献指南](CONTRIBUTING.md)。

## 许可证

[MIT 许可证](LICENSE)
