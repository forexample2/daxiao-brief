#!/usr/bin/env python3
"""李大霄 B 站新视频 -> 语音转文字 -> AI 解读 -> Markdown 归档。

只存文本，不存音视频，仓库体积增长极慢。
数据源: Bilibili UID 2137589551 (李大霄官方号)
解读模型: GitHub Models (Actions 内置免费额度)，失败时降级为模板记录。
"""
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.request
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATE = ROOT / "state.json"
POSTS = ROOT / "posts"
UID = "2137589551"
SPACE_URL = f"https://space.bilibili.com/{UID}/video"
MAX_PER_RUN = int(os.environ.get("MAX_PER_RUN", "3"))
CST = timezone(timedelta(hours=8))

PROMPT = """你是一位熟悉中国股市和李大霄话语体系的财经评论员。李大霄是前券商首席经济学家，长期看多，爱用隐喻（如"闻到牛味""曙光""钻石底""做好人买好股得好报"），说话经常留有余地、暗示多于明说。

下面是他最新一期视频的语音转文字稿（可能有同音字错误，请结合语境理解）。请写一篇解读，严格按以下结构输出 Markdown，不要输出结构之外的开场白：

## 一句话结论
用一句话概括他这期到底想说什么（看多/看空/中性，程度如何）。

## 核心观点
- 逐条列出他的主要论点，每条一两句，尽量引用原话关键词。

## 暗示解读
他没明说但暗示了什么：隐喻背后的指向、语气变化、和他以往观点相比的微妙转向（如从进攻转防御）、对散户的操作暗示。逐条写，标注"暗示强度：强/中/弱"。

## 我的理解
以评论员身份给出独立判断：他的逻辑成立吗？哪些是情绪安抚、哪些有数据支撑？和当前市场环境是否吻合？可以有理有据地吐槽，但不要人身攻击，不要给出具体的买卖建议。

## 关键词
列出本期出现的标志性词汇/隐喻，逗号分隔。

视频标题：{title}
发布时间：{date}

转文字稿：
{transcript}
"""


def sh(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=900, **kw)


def list_latest(n=30):
    r = sh(["yt-dlp", "--flat-playlist", "--playlist-end", str(n), "-J", SPACE_URL])
    if r.returncode != 0:
        print("list failed:", r.stderr[-500:], file=sys.stderr)
        return []
    data = json.loads(r.stdout)
    return [e["id"] for e in data.get("entries", []) if e.get("id")]


def video_meta(bvid):
    url = f"https://www.bilibili.com/video/{bvid}"
    r = sh(["yt-dlp", "-J", url])
    if r.returncode != 0:
        print(f"meta failed {bvid}:", r.stderr[-300:], file=sys.stderr)
        return None
    d = json.loads(r.stdout)
    return {
        "bvid": bvid,
        "title": d.get("title") or bvid,
        "timestamp": d.get("timestamp"),
        "duration": d.get("duration"),
        "url": url,
    }


def transcribe(bvid, workdir):
    url = f"https://www.bilibili.com/video/{bvid}"
    out = str(Path(workdir) / f"{bvid}.%(ext)s")
    r = sh(["yt-dlp", "-f", "ba", "-o", out, url])
    files = list(Path(workdir).glob(f"{bvid}.*"))
    if r.returncode != 0 or not files:
        print(f"audio failed {bvid}:", r.stderr[-300:], file=sys.stderr)
        return ""
    from faster_whisper import WhisperModel

    model = WhisperModel(os.environ.get("WHISPER_MODEL", "small"),
                         device="cpu", compute_type="int8")
    segs, _info = model.transcribe(str(files[0]), language="zh", vad_filter=True)
    lines = [f"[{int(s.start)//60:02d}:{int(s.start)%60:02d}] {s.text.strip()}"
             for s in segs if s.text.strip()]
    return "\n".join(lines)


def interpret(meta, transcript, date_str):
    token = os.environ.get("GITHUB_TOKEN", "")
    model = os.environ.get("LLM_MODEL", "openai/gpt-4o-mini")
    if not token or not transcript:
        return None
    body = json.dumps({
        "model": model,
        "messages": [{"role": "user", "content": PROMPT.format(
            title=meta["title"], date=date_str, transcript=transcript[:12000])}],
        "temperature": 0.7,
    }).encode()
    req = urllib.request.Request(
        "https://models.github.ai/inference/chat/completions", data=body,
        headers={"Authorization": f"Bearer {token}",
                 "Content-Type": "application/json",
                 "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(req, timeout=180) as resp:
            data = json.loads(resp.read())
        return data["choices"][0]["message"]["content"].strip()
    except Exception as e:  # noqa: BLE001
        print("LLM failed:", e, file=sys.stderr)
        return None


def fallback(meta, transcript):
    return ("## 一句话结论\n\n（本期 AI 解读生成失败，以下为自动记录，待补解读。）\n\n"
            "## 核心观点\n\n- 见下方转文字稿。\n\n"
            "## 暗示解读\n\n- 待补。\n\n## 我的理解\n\n- 待补。\n\n"
            "## 关键词\n\n待补\n")


def write_post(meta, transcript, analysis, dt):
    date_str = dt.strftime("%Y-%m-%d")
    folder = POSTS / dt.strftime("%Y") / dt.strftime("%m")
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{date_str}-{meta['bvid']}.md"
    dur = meta.get("duration") or 0
    content = f"""# {meta['title']}

> 李大霄 · {dt.strftime('%Y-%m-%d %H:%M')}（北京时间）· 时长 {int(dur)//60}分{int(dur)%60}秒 · [原视频]({meta['url']})

{analysis}

<details>
<summary>语音转文字稿（自动生成，可能有同音字错误）</summary>

{transcript or '（无语音内容或转写失败）'}

</details>
"""
    path.write_text(content, encoding="utf-8")
    return path


def rebuild_index():
    posts = sorted(POSTS.rglob("*.md"), reverse=True)
    lines = ["# 🗂 解读索引", "", f"已收录 **{len(posts)}** 期 · 自动更新", "",
             "| 日期 | 标题 |", "| :--- | :--- |"]
    for p in posts:
        first = p.read_text(encoding="utf-8").splitlines()[0].lstrip("# ").strip()
        date = p.name[:10]
        rel = p.relative_to(ROOT).as_posix()
        lines.append(f"| {date} | [{first}]({rel}) |")
    (ROOT / "INDEX.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    recent = "\n".join(
        f"- [{p.name[:10]} · {p.read_text(encoding='utf-8').splitlines()[0].lstrip('# ').strip()}]"
        f"({p.relative_to(ROOT).as_posix()})" for p in posts[:10])
    block = f"### 最近更新（共 {len(posts)} 期）\n\n{recent}\n"
    text = re.sub(r"<!-- LIST:START -->.*?<!-- LIST:END -->",
                  f"<!-- LIST:START -->\n\n{block}\n<!-- LIST:END -->",
                  text, flags=re.S)
    readme.write_text(text, encoding="utf-8")


def main():
    state = json.loads(STATE.read_text()) if STATE.exists() else {"processed": []}
    processed = set(state["processed"])
    latest = list_latest(30)
    if not latest:
        print("no videos listed, abort")
        return
    new = [b for b in latest if b not in processed]
    print(f"latest={len(latest)} new={len(new)}")
    # 从旧到新处理，单次限量，避免积压时一次跑太久
    todo = list(reversed(new))[:MAX_PER_RUN]
    done = 0
    for bvid in todo:
        meta = video_meta(bvid)
        if not meta:
            continue
        ts = meta.get("timestamp") or datetime.now(timezone.utc).timestamp()
        dt = datetime.fromtimestamp(ts, CST)
        with tempfile.TemporaryDirectory() as td:
            transcript = transcribe(bvid, td)
        analysis = interpret(meta, transcript, dt.strftime("%Y-%m-%d")) \
            or fallback(meta, transcript)
        path = write_post(meta, transcript, analysis, dt)
        print("wrote", path.relative_to(ROOT))
        processed.add(bvid)
        done += 1
    if done:
        state["processed"] = sorted(processed)
        STATE.write_text(json.dumps(state, ensure_ascii=False, indent=1))
        rebuild_index()
    print(f"done={done}")


if __name__ == "__main__":
    main()
