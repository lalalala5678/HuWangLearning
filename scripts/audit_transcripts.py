from __future__ import annotations

import json
import math
import re
import shutil
from pathlib import Path


VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".avi", ".flv", ".webm"}
VIDEO_ROOT = Path("原始视频素材")
TRANSCRIPT_ROOT = Path("transcripts")
AI_READY_ROOT = Path("ai_ready_transcripts")

BAD_PATTERNS = [
    "WARB",
    "WARBO",
    "WABB",
    "WABO",
    "WAP",
    "BUB",
    "bub",
    "八部数",
    "buff书",
    "报复数字",
    "茶杯",
    "查背",
    "查别",
    "查杯",
    "FIDER",
    "FIDEL",
    "软理",
    "软硬",
    "软音",
    "反变译",
    "离箱",
    "立香",
    "帧数",
    "真数",
    "热瘦",
    "热酬",
    "热水病毒",
    "网口病毒",
    "挖框",
    "瓦矿",
    "冰毒",
    "难对",
    "难队",
    "男队",
    "蓝堆",
    "红对",
    "加瓦",
    "�",
    "利箱",
    "一箱",
    "立箱",
    "逆箱",
    "理想知识点",
    "酸法",
    "偏意量",
    "便宜量",
    "密思",
    "迷吻",
    "谜文",
    "渔民",
    "IPT",
    "IPD",
    "档口",
    "短口",
    "加估",
    "夹壳",
    "lilux",
    "TOMCARD",
    "TOMCUT",
    "支点",
    "Burpshut",
    "Burpshuter",
    "WiShake",
    "PROXIFR",
    "PROXIFIER",
    "HPS",
    "HP和",
    "HP的",
    "非HP",
    "APS",
    "ADP",
    "HDP",
    "HTP",
    "内存嘛",
    "类似码",
    "类似马",
    "webshow",
    "RootKid",
    "Rootkey",
    "rootkey",
    "Ruki",
    "CR号门",
    "CR后门",
    "CR软件",
    "cl后门",
    "cl通讯",
    "Sale后门",
    "share后门",
    "定心",
    "商界课",
    "商气",
    "商界科",
    "商商界",
    "热素",
    "热索",
    "那时候病毒",
    "那所病毒",
    "烙素病毒",
    "包泼",
    "包拨",
    "报复世界",
    "鬼隧道",
    "精尘",
    "精源",
    "日式",
    "日资",
    "SMP协议",
    "SMP数据包",
    "真正表达",
    "真折枯",
    "规则枯",
    "Waffle",
    "增数",
    "代Y",
    "微秀工具",
    "名领",
    "命领",
    "执行命运",
    "其他图形打进来",
    "其他图形来测试",
    "修除了",
    "ATP",
    "ATPS",
    "HTDP",
    "bubsuit",
    "Bubb",
    "抓捕工具",
    "抓捕技术",
    "真吻",
    "真文",
    "流浪器",
    "生态元素",
    "低子",
    "商权",
    "商线",
    "软码",
    "圆码",
    "原码里面",
    "精程",
    "精诚",
    "精神网络",
    "罚送",
    "热水病毒",
    "热氏病毒",
    "TOMACAT",
    "GSP后门",
    "WAPSHOW",
    "我不修",
    "Bub数字",
    "C型",
    "cooking",
]

LOW_CONFIDENCE_WARN = 100
LOW_CONFIDENCE_FAIL = 220


def format_clock(seconds: float) -> str:
    seconds = max(0.0, float(seconds))
    whole = int(seconds)
    millis = int(round((seconds - whole) * 1000))
    if millis >= 1000:
        whole += 1
        millis -= 1000
    h = whole // 3600
    m = (whole % 3600) // 60
    s = whole % 60
    return f"{h:02d}:{m:02d}:{s:02d}.{millis:03d}"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def find_repetition(text: str) -> list[str]:
    compact = re.sub(r"\s+", "", text)
    hits = []
    for match in re.finditer(r"(.{2,12})\1{4,}", compact):
        sample = match.group(0)
        hits.append(sample[:80])
        if len(hits) >= 20:
            break
    return hits


def max_gap(segments: list[dict]) -> float:
    if not segments:
        return math.inf
    gaps = []
    last = float(segments[0].get("end", 0))
    for seg in segments[1:]:
        start = float(seg.get("start", 0))
        gaps.append(max(0.0, start - last))
        last = max(last, float(seg.get("end", last)))
    return max(gaps) if gaps else 0.0


def bad_term_counts(text: str) -> dict[str, int]:
    counts = {}
    for pattern in BAD_PATTERNS:
        count = text.count(pattern)
        if count:
            counts[pattern] = count
    return counts


def audit_one(json_path: Path) -> dict:
    data = load_json(json_path)
    segments = data.get("segments", [])
    text = data.get("text") or "\n".join(str(s.get("text", "")) for s in segments)
    duration = float(data.get("duration", 0.0))
    last_end = max([float(s.get("end", 0.0)) for s in segments] or [0.0])
    chars_per_min = len(text) / (duration / 60.0) if duration else 0.0
    quality_path = json_path.parent / "quality.json"
    quality = load_json(quality_path) if quality_path.exists() else {}
    suspicious_count = int(quality.get("suspicious_count", 0))
    ass_similarity = quality.get("ass_similarity")
    bad_terms = bad_term_counts(text)
    repetitions = find_repetition(text)

    issues = []
    if not text.strip():
        issues.append("empty transcript")
    if len(segments) < 10:
        issues.append("too few segments")
    if duration > 0 and last_end / duration < 0.92:
        issues.append(f"coverage only {last_end / duration:.1%}")
    gap = max_gap(segments)
    if gap > 180:
        issues.append(f"long timeline gap {format_clock(gap)}")
    if chars_per_min < 70:
        issues.append(f"low text density {chars_per_min:.1f} chars/min")
    if chars_per_min > 420:
        issues.append(f"high text density {chars_per_min:.1f} chars/min")
    if suspicious_count >= LOW_CONFIDENCE_FAIL:
        issues.append(f"many suspicious segments {suspicious_count}")
    elif suspicious_count >= LOW_CONFIDENCE_WARN:
        issues.append(f"suspicious segments need sampling {suspicious_count}")
    if ass_similarity is not None and float(ass_similarity) < 0.62:
        issues.append(f"ASS similarity low {float(ass_similarity):.3f}")
    if bad_terms:
        issues.append(f"unfixed suspect terms {sum(bad_terms.values())}")
    if repetitions:
        issues.append(f"possible repeated hallucination {len(repetitions)}")

    status = "fail" if any(i.startswith(("empty", "too few", "coverage only", "unfixed suspect")) for i in issues) else "review"
    if not issues:
        status = "pass"

    return {
        "name": Path(data.get("source", json_path.parent.name)).name,
        "source": data.get("source", ""),
        "dir": str(json_path.parent),
        "duration": duration,
        "last_end": last_end,
        "segments": len(segments),
        "chars": len(text),
        "chars_per_min": chars_per_min,
        "suspicious_count": suspicious_count,
        "ass_similarity": ass_similarity,
        "bad_terms": bad_terms,
        "repetitions": repetitions[:10],
        "issues": issues,
        "status": status,
    }


def write_ai_ready(json_path: Path, index: int) -> Path:
    data = load_json(json_path)
    source = Path(data.get("source", json_path.parent.name))
    title = source.stem
    segments = data.get("segments", [])
    lines = [
        f"# {title}",
        "",
        f"- Source video: `{source.name}`",
        f"- Duration: `{format_clock(float(data.get('duration', 0.0)))}`",
        f"- ASR model: `{data.get('model', '')}`",
        "- Transcript type: cleaned Chinese transcript with timestamps",
        "",
        "## Transcript",
        "",
    ]
    paragraph = ""
    paragraph_start = None
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        if paragraph_start is None:
            paragraph_start = float(seg.get("start", 0.0))
        paragraph = paragraph + text if paragraph else text
        if len(paragraph) >= 260 or (paragraph and paragraph[-1] in "。！？；;!?"):
            lines.append(f"[{format_clock(paragraph_start)}] {paragraph}")
            lines.append("")
            paragraph = ""
            paragraph_start = None
    if paragraph:
        lines.append(f"[{format_clock(paragraph_start or 0)}] {paragraph}")
        lines.append("")

    AI_READY_ROOT.mkdir(parents=True, exist_ok=True)
    out = AI_READY_ROOT / f"{index:02d}_{safe_name(title)}.md"
    out.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    return out


def safe_name(value: str) -> str:
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value)
    value = re.sub(r"\s+", " ", value).strip(" .")
    return value[:100] or "untitled"


def main() -> int:
    videos = sorted([p for p in VIDEO_ROOT.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS], key=lambda p: str(p).lower())
    json_paths = sorted(TRANSCRIPT_ROOT.glob("*/transcript.json"))
    reports = [audit_one(path) for path in json_paths]

    if AI_READY_ROOT.exists():
        shutil.rmtree(AI_READY_ROOT)
    ai_ready = []
    for idx, path in enumerate(json_paths, 1):
        ai_ready.append(str(write_ai_ready(path, idx)))

    summary = {
        "video_count": len(videos),
        "transcript_count": len(json_paths),
        "pass": sum(1 for r in reports if r["status"] == "pass"),
        "review": sum(1 for r in reports if r["status"] == "review"),
        "fail": sum(1 for r in reports if r["status"] == "fail"),
        "reports": reports,
        "ai_ready_files": ai_ready,
    }
    (TRANSCRIPT_ROOT / "audit.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# 文稿完整性与可用性检测报告",
        "",
        f"- 视频数量：{len(videos)}",
        f"- 文稿数量：{len(json_paths)}",
        f"- 通过：{summary['pass']}",
        f"- 需抽查：{summary['review']}",
        f"- 失败：{summary['fail']}",
        f"- AI-ready 输出目录：`{AI_READY_ROOT}`",
        "",
        "| # | 状态 | 视频 | 时长 | 段数 | 字/分钟 | 可疑片段 | ASS相似度 | 问题 |",
        "|---:|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for idx, report in enumerate(reports, 1):
        ass = report["ass_similarity"]
        ass_text = f"{float(ass):.3f}" if ass is not None else "-"
        issues = "; ".join(report["issues"]) if report["issues"] else "OK"
        lines.append(
            f"| {idx} | {report['status']} | {report['name']} | {format_clock(report['duration'])} | "
            f"{report['segments']} | {report['chars_per_min']:.1f} | {report['suspicious_count']} | "
            f"{ass_text} | {issues} |"
        )
    lines.append("")
    lines.append("## 未修正疑似术语")
    any_terms = False
    for report in reports:
        if not report["bad_terms"]:
            continue
        any_terms = True
        lines.append("")
        lines.append(f"### {report['name']}")
        for key, value in sorted(report["bad_terms"].items(), key=lambda kv: (-kv[1], kv[0])):
            lines.append(f"- {key}: {value}")
    if not any_terms:
        lines.append("")
        lines.append("未发现预设疑似术语残留。")

    lines.append("")
    lines.append("## 疑似重复片段")
    any_rep = False
    for report in reports:
        if not report["repetitions"]:
            continue
        any_rep = True
        lines.append("")
        lines.append(f"### {report['name']}")
        for rep in report["repetitions"][:5]:
            lines.append(f"- {rep}")
    if not any_rep:
        lines.append("")
        lines.append("未发现明显长重复。")
    (TRANSCRIPT_ROOT / "audit_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("video_count", "transcript_count", "pass", "review", "fail")}, ensure_ascii=False))
    return 0 if len(json_paths) == len(videos) and summary["fail"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
