from __future__ import annotations

import json
from pathlib import Path


TRANSCRIPT_ROOT = Path("transcripts")


def clock(seconds: float) -> str:
    whole = int(seconds)
    h = whole // 3600
    m = (whole % 3600) // 60
    s = whole % 60
    return f"{h:02d}:{m:02d}:{s:02d}"


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def sample_suspicious(quality: dict, limit: int = 8) -> list[dict]:
    suspicious = quality.get("suspicious", [])
    if len(suspicious) <= limit:
        return suspicious
    indices = sorted({0, 1, len(suspicious) // 4, len(suspicious) // 2, (len(suspicious) * 3) // 4, len(suspicious) - 2, len(suspicious) - 1})
    samples = [suspicious[i] for i in indices if 0 <= i < len(suspicious)]
    return samples[:limit]


def context_for(segments: list[dict], start: float, radius: int = 2) -> str:
    nearest = min(range(len(segments)), key=lambda i: abs(float(segments[i].get("start", 0)) - start))
    lo = max(0, nearest - radius)
    hi = min(len(segments), nearest + radius + 1)
    lines = []
    for seg in segments[lo:hi]:
        text = str(seg.get("text", "")).strip()
        if text:
            lines.append(f"[{clock(float(seg.get('start', 0)))}] {text}")
    return "\n".join(lines)


def main() -> int:
    audit = load_json(TRANSCRIPT_ROOT / "audit.json")
    lines = [
        "# Review 文件低置信片段抽样",
        "",
        "说明：这些文件没有完整性失败或术语残留，进入 review 的原因主要是 Whisper 低置信片段数量较多。下面抽取每份文件的代表片段，并给出清理后文稿的上下文，便于判断是否可用。",
        "",
    ]
    for report in audit.get("reports", []):
        if report.get("status") != "review":
            continue
        out_dir = Path(report["dir"])
        quality = load_json(out_dir / "quality.json")
        transcript = load_json(out_dir / "transcript.json")
        segments = transcript.get("segments", [])
        lines.append(f"## {report['name']}")
        lines.append("")
        lines.append(f"- 可疑片段数：{report['suspicious_count']}")
        lines.append(f"- 字/分钟：{report['chars_per_min']:.1f}")
        if report.get("ass_similarity") is not None:
            lines.append(f"- ASS相似度：{float(report['ass_similarity']):.3f}")
        lines.append("")
        for sample in sample_suspicious(quality):
            reasons = "; ".join(sample.get("reasons", []))
            lines.append(f"### {clock(float(sample['start']))} - {clock(float(sample['end']))} ({reasons})")
            lines.append("")
            lines.append("```text")
            lines.append(context_for(segments, float(sample["start"])))
            lines.append("```")
            lines.append("")
    (TRANSCRIPT_ROOT / "review_samples.md").write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    print("wrote transcripts/review_samples.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
