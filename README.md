<div align="center">

# 📺 李大霄视频解读

![Auto](https://github.com/forexample2/daxiao-brief/actions/workflows/daxiao.yml/badge.svg)
![Python](https://img.shields.io/badge/Python-3.12-blue?logo=python&logoColor=white)
![Maintenance](https://img.shields.io/badge/maintenance-none%20needed-success)

**李大霄每发一期新视频，这里自动多一篇文本解读。只存文字，不存音视频。**

</div>

---

## 这是什么

监控李大霄的 [B 站官方号](https://space.bilibili.com/2137589551)，每 3 小时检查一次（GitHub Actions 机房 IP 被 B 站 412 拦截视频页，实际由本地助手定时执行同一流水线，Actions 作为备用）：

1. 发现新视频 → 下载音频（临时文件，用完即删）；
2. Whisper 语音转文字；
3. 大模型生成解读：**一句话结论 / 核心观点 / 暗示解读 / 我的理解 / 关键词**；
4. 存成 Markdown 按年月归档，自动更新索引。

他爱用隐喻、暗示多于明说，所以单独设了「暗示解读」一栏，把「闻到牛味」「曙光」这类话背后的指向拎出来说清楚。

<!-- LIST:START -->

### 最近更新（共 4 期）

- [2026-12-28 · 基本面或比投资者情绪要好一些](posts/2026/12/2026-12-28-BV1Rv2HzDEP8.md)
- [2026-12-28 · 进一步完善资本市场稳市机制](posts/2026/12/2026-12-28-BV1AL2HzvERk.md)
- [2026-12-28 · 加力发挥“国家队”稳市作用](posts/2026/12/2026-12-28-BV1A72HzPE8u.md)
- [2026-12-14 · 2026年最悲观的时期或已过去](posts/2026/12/2026-12-14-BV1MiCQzQEsd.md)

<!-- LIST:END -->

完整索引见 [INDEX.md](INDEX.md)。

## 说明

- 解读由 AI 自动生成，含主观理解，仅供娱乐与信息整理，**不构成投资建议**。
- 转文字稿由语音识别生成，可能有同音字错误；每篇附原文稿可对照。
- 全自动运行，无需人工维护；单篇几 KB，仓库体积增长极慢。

## 手动跑一次

Actions 标签 → **📺 李大霄视频解读** → Run workflow。

---

<sub>Generated automatically · Powered by GitHub Actions</sub>
