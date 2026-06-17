# 耳朵风格蒸馏 Skill

> 基于计算语言学方法，从海量口播视频中蒸馏出的结构化风格系统。把方法论变成可执行的 AI Skill。

## 这是什么

一套完整的中文口播内容风格系统——包含说服链、Hook 原型库、框架命名法、节奏引擎、CTA 分层策略、中文平台适配指南。既可以作为**人类创作者的手册**，也可以作为 **AI Skill 的知识库**让 AI 学会这套风格。

核心能力：
- **analyze（诊断）**：输入一篇稿件 → 7 维度打分 + 句子级修改建议
- **generate（生成）**：输入主题 + 平台 → 按说服链生成完整口播稿

## 安装

### Claude Code Skill

```bash
# 克隆到 Claude Code skills 目录
git clone https://github.com/erduo1998-cell/erduo-style.git ~/.claude/skills/erduo-style
```

安装后，在 Claude Code 中直接说「帮我诊断这篇稿子」或「帮我把XX写成口播稿」即可自动触发。

### 独立使用

即使没有 Claude Code，你也可以直接阅读 `knowledge/` 目录下的手册，手动应用这套方法论。

## 目录结构

```
erduo-style/
├── SKILL.md                     ← Skill 主入口（路由到 analyze / generate）
├── README.md                    ← 你在这
├── s1_analyze.py                ← 计算语言学分析脚本（方法论参考）
├── tools/
│   ├── analyze.md               ← 风格诊断器：7 维度打分流程
│   └── generate.md              ← 风格生成器：按说服链逐段生成
└── knowledge/
    ├── erduo_stylebook.md       ← 完整风格手册（Hook / Framework / CTA / Rhythm / Story）
    ├── chinese_adaptation.md    ← 中文平台适配指南（抖音/B站/视频号/小红书）
    └── narrative_handbook.md    ← 叙事模式深度分析手册
```

## 核心方法论

### 说服七步链

```
HOOK (0-5%)        → 权威堆叠 + 好奇心缺口
AUTHORITY (5-10%)  → 量化资历 + 个人故事碎片
DIAGNOSIS (10-20%) → 给观众的问题命名
PRESCRIPTION (20-70%) → 命名框架 + 编号步骤 + 证明故事
PROOF (70-85%)     → 具体数字 + 名字 + 结果
URGENCY (85-92%)   → 不行动的代价
ACTION (92-100%)   → 分层 CTA
```

### 一句话总结

> **耳朵风格 = 极端脆弱性开场 → 命名框架的权威处方 → 分层 CTA 的零摩擦转化。说人话：先把衣服脱光，再教你穿什么，最后告诉你去哪买。全程"你"字当头，没有一句废话。**

## 触发词

在 Claude Code 中，以下任意关键词均可触发此 Skill：
- "耳朵风格"、"耳朵式"、"耳朵味"
- "像耳朵那样写"、"耳朵口播"
- "风格诊断"、"口播稿诊断"

## License

MIT — 详见 [LICENSE](./LICENSE)

## 致谢

本系统的核心方法论框架提炼自大量商业口播内容的系统化分析。中文适配层和平台策略为原创贡献。

---

*Made with ❤️ by 耳朵*
