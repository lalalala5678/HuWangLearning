from __future__ import annotations

import argparse
import gc
import json
import math
import os
import re
import subprocess
import sys
import time
import wave
from dataclasses import dataclass
from difflib import SequenceMatcher
from pathlib import Path

import numpy as np
import torch
import whisper


VIDEO_EXTS = {".mp4", ".mkv", ".mov", ".avi", ".flv", ".webm"}
PUNCTUATION = "。！？；;!?"

PROMPT = (
    "以下是网络安全、蓝队护网、应急响应课程的中文口语转写，讲师可能带四川重庆贵州口音。"
    "课程常见词包括：网站、站点、架构、搭建、原生应用、小程序、抓包技术、数据包、请求头、状态码。"
    "请保留技术名词：WebShell、Postman、HTTP、HTTPS、WAF、CDN、DNS、Docker、"
    "C2、Rootkit、Windows、Linux、JVM、Class、ELK、Yara、Elkeid、Wazuh、"
    "ATT&CK、FRP、NPS、reGeorg、Venom、哥斯拉、冰蝎、天蝎、蚁剑、OpenArk。"
)


@dataclass
class Job:
    index: int
    video: Path
    output_dir: Path
    audio_path: Path
    existing_subtitle: Path | None


def log(message: str) -> None:
    print(time.strftime("[%Y-%m-%d %H:%M:%S]"), message, flush=True)


def sanitize_filename(value: str, max_len: int = 90) -> str:
    value = re.sub(r'[<>:"/\\|?*\x00-\x1f]', "_", value)
    value = re.sub(r"\s+", " ", value).strip(" .")
    return value[:max_len] or "untitled"


def format_timestamp(seconds: float, sep: str = ",") -> str:
    seconds = max(0.0, float(seconds))
    millis = int(round((seconds - math.floor(seconds)) * 1000.0))
    whole = int(math.floor(seconds))
    if millis >= 1000:
        whole += 1
        millis -= 1000
    h = whole // 3600
    m = (whole % 3600) // 60
    s = whole % 60
    return f"{h:02d}:{m:02d}:{s:02d}{sep}{millis:03d}"


def format_clock(seconds: float) -> str:
    return format_timestamp(seconds, ".")


def load_wav_mono_float32(path: Path) -> np.ndarray:
    with wave.open(str(path), "rb") as wf:
        channels = wf.getnchannels()
        sample_width = wf.getsampwidth()
        sample_rate = wf.getframerate()
        if channels != 1 or sample_width != 2 or sample_rate != 16000:
            raise ValueError(
                f"Expected 16 kHz mono int16 WAV, got "
                f"{sample_rate} Hz, {channels} channel(s), {sample_width} byte samples"
            )
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0


def run_ffmpeg(ffmpeg: Path, video: Path, audio_path: Path, overwrite: bool) -> None:
    if audio_path.exists() and not overwrite:
        return
    audio_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = audio_path.with_suffix(".tmp.wav")
    if tmp.exists():
        tmp.unlink()
    cmd = [
        str(ffmpeg),
        "-hide_banner",
        "-nostdin",
        "-y",
        "-i",
        str(video),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-sample_fmt",
        "s16",
        str(tmp),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    tmp.replace(audio_path)


def to_srt(segments: list[dict]) -> str:
    blocks: list[str] = []
    for i, seg in enumerate(segments, 1):
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        start = format_timestamp(float(seg["start"]), ",")
        end = format_timestamp(float(seg["end"]), ",")
        blocks.append(f"{i}\n{start} --> {end}\n{text}\n")
    return "\n".join(blocks).strip() + "\n"


def to_vtt(segments: list[dict]) -> str:
    blocks = ["WEBVTT\n"]
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        start = format_timestamp(float(seg["start"]), ".")
        end = format_timestamp(float(seg["end"]), ".")
        blocks.append(f"{start} --> {end}\n{text}\n")
    return "\n".join(blocks).strip() + "\n"


def merge_plain_text(segments: list[dict], target_len: int = 180) -> str:
    paragraphs: list[str] = []
    current = ""
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        if current and len(current) + len(text) > target_len:
            paragraphs.append(current)
            current = text
        else:
            current = current + text if current else text
        if current and current[-1] in PUNCTUATION and len(current) >= 80:
            paragraphs.append(current)
            current = ""
    if current:
        paragraphs.append(current)
    return "\n\n".join(paragraphs).strip() + "\n"


def normalize_text(text: str) -> str:
    replacements = {
        "抓捕技术": "抓包技术",
        "Web Shell": "WebShell",
        "web shell": "WebShell",
        "webshell": "WebShell",
        "Post Man": "Postman",
        "post man": "Postman",
        "Root Kit": "Rootkit",
        "root kit": "Rootkit",
    }
    for src, dst in replacements.items():
        text = text.replace(src, dst)
    return text.strip()


def is_obvious_hallucination(text: str) -> bool:
    compact = re.sub(r"[\s,，。.!！?？、]+", "", text)
    if not compact:
        return True
    repeated_stock = ("谢谢", "感谢观看", "再见", "拜拜", "字幕由Amaraorg社区提供")
    for phrase in repeated_stock:
        if compact.count(phrase) >= 4 and not compact.replace(phrase, ""):
            return True
    return bool(re.fullmatch(r"(.{1,8})\1{5,}", compact))


def postprocess_result(result: dict) -> tuple[dict, list[dict]]:
    cleaned_segments = []
    removed = []
    for seg in result.get("segments", []):
        item = dict(seg)
        item["text"] = normalize_text(str(item.get("text", "")).strip())
        if is_obvious_hallucination(item["text"]):
            removed.append(
                {
                    "start": float(item.get("start", 0.0)),
                    "end": float(item.get("end", 0.0)),
                    "text": item["text"],
                }
            )
            continue
        cleaned_segments.append(item)

    cleaned = dict(result)
    cleaned["segments"] = cleaned_segments
    cleaned["text"] = "".join(str(seg.get("text", "")).strip() for seg in cleaned_segments)
    return cleaned, removed


def timestamped_text(segments: list[dict]) -> str:
    lines = []
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if text:
            lines.append(f"[{format_clock(seg['start'])} --> {format_clock(seg['end'])}] {text}")
    return "\n".join(lines).strip() + "\n"


def parse_ass_dialogue(path: Path) -> str:
    text = path.read_text(encoding="utf-8", errors="ignore")
    lines = []
    for raw in text.splitlines():
        if not raw.startswith("Dialogue:"):
            continue
        parts = raw.split(",", 9)
        if len(parts) < 10:
            continue
        line = re.sub(r"\{[^}]*\}", "", parts[9])
        line = line.replace(r"\N", "\n").replace(r"\n", "\n")
        line = re.sub(r"<[^>]+>", "", line)
        line = line.strip()
        if line:
            lines.append(line)
    return "\n".join(lines).strip()


def write_markdown(
    path: Path,
    video: Path,
    model_name: str,
    device: str,
    duration: float,
    result: dict,
) -> None:
    segments = result.get("segments", [])
    plain = merge_plain_text(segments)
    stamped = timestamped_text(segments)
    body = [
        f"# {video.stem}",
        "",
        f"- Source: `{video}`",
        f"- Model: `{model_name}`",
        f"- Device: `{device}`",
        f"- Duration: `{format_clock(duration)}`",
        f"- Language: `{result.get('language', 'zh')}`",
        "",
        "## Plain Transcript",
        "",
        plain.rstrip(),
        "",
        "## Timestamped Transcript",
        "",
        stamped.rstrip(),
        "",
    ]
    path.write_text("\n".join(body), encoding="utf-8")


def segment_quality(segments: list[dict]) -> dict:
    suspicious = []
    for seg in segments:
        text = str(seg.get("text", "")).strip()
        if not text:
            continue
        avg_logprob = float(seg.get("avg_logprob", 0.0))
        compression = float(seg.get("compression_ratio", 0.0))
        no_speech = float(seg.get("no_speech_prob", 0.0))
        reasons = []
        if avg_logprob < -0.85:
            reasons.append(f"avg_logprob={avg_logprob:.2f}")
        if compression > 2.8:
            reasons.append(f"compression={compression:.2f}")
        if no_speech > 0.65:
            reasons.append(f"no_speech={no_speech:.2f}")
        if re.search(r"(.{2,8})\1{4,}", text):
            reasons.append("possible repetition")
        if reasons:
            suspicious.append(
                {
                    "start": float(seg["start"]),
                    "end": float(seg["end"]),
                    "text": text,
                    "reasons": reasons,
                }
            )
    return {
        "segment_count": len(segments),
        "suspicious_count": len(suspicious),
        "suspicious": suspicious[:30],
    }


def build_jobs(video_root: Path, output_root: Path, cache_root: Path) -> list[Job]:
    videos = sorted(
        [p for p in video_root.rglob("*") if p.is_file() and p.suffix.lower() in VIDEO_EXTS],
        key=lambda p: str(p).lower(),
    )
    jobs: list[Job] = []
    for idx, video in enumerate(videos, 1):
        stem = sanitize_filename(video.stem)
        slug = f"{idx:02d}_{stem}"
        subtitles = sorted(video.parent.glob(video.stem + "*.ass"))
        jobs.append(
            Job(
                index=idx,
                video=video,
                output_dir=output_root / slug,
                audio_path=cache_root / f"{slug}.wav",
                existing_subtitle=subtitles[0] if subtitles else None,
            )
        )
    return jobs


def save_outputs(job: Job, model_name: str, device: str, audio_duration: float, result: dict) -> dict:
    job.output_dir.mkdir(parents=True, exist_ok=True)
    segments = result.get("segments", [])
    normalized = {
        "source": str(job.video),
        "model": model_name,
        "device": device,
        "duration": audio_duration,
        "language": result.get("language", "zh"),
        "text": result.get("text", "").strip(),
        "segments": segments,
    }
    (job.output_dir / "transcript.json").write_text(
        json.dumps(normalized, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (job.output_dir / "transcript.txt").write_text(merge_plain_text(segments), encoding="utf-8")
    (job.output_dir / "transcript_timestamps.txt").write_text(timestamped_text(segments), encoding="utf-8")
    (job.output_dir / "transcript.srt").write_text(to_srt(segments), encoding="utf-8")
    (job.output_dir / "transcript.vtt").write_text(to_vtt(segments), encoding="utf-8")
    write_markdown(job.output_dir / "transcript.md", job.video, model_name, device, audio_duration, result)

    qa = segment_quality(segments)
    if result.get("removed_hallucinations"):
        qa["removed_hallucinations"] = result["removed_hallucinations"]
    if job.existing_subtitle and job.existing_subtitle.exists():
        ass_text = parse_ass_dialogue(job.existing_subtitle)
        (job.output_dir / "existing_ass_extracted.txt").write_text(ass_text + "\n", encoding="utf-8")
        asr_text = re.sub(r"\s+", "", result.get("text", ""))
        cmp_text = re.sub(r"\s+", "", ass_text)
        qa["existing_subtitle"] = str(job.existing_subtitle)
        qa["ass_similarity"] = SequenceMatcher(None, asr_text[:20000], cmp_text[:20000]).ratio()
    (job.output_dir / "quality.json").write_text(
        json.dumps(qa, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    return qa


def write_manifest(output_root: Path, entries: list[dict]) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    (output_root / "manifest.json").write_text(
        json.dumps(entries, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


def write_quality_report(output_root: Path, entries: list[dict]) -> None:
    lines = [
        "# 转写质量检查报告",
        "",
        "说明：此报告基于 Whisper 片段置信度、疑似重复文本、静音概率，以及已有 ASS 字幕的文本相似度生成。"
        "标记为可疑不代表一定错误，但建议优先回看这些时间点。",
        "",
        "| # | 视频 | 时长 | 可疑片段 | ASS相似度 | 输出目录 |",
        "|---:|---|---:|---:|---:|---|",
    ]
    for item in entries:
        qa = item.get("quality", {})
        ass = qa.get("ass_similarity")
        ass_value = f"{ass:.3f}" if isinstance(ass, float) else "-"
        lines.append(
            f"| {item['index']} | {item['name']} | {format_clock(item.get('duration', 0))} | "
            f"{qa.get('suspicious_count', 0)} | {ass_value} | `{item['output_dir']}` |"
        )
    lines.append("")
    lines.append("## 重点复查片段")
    any_suspicious = False
    for item in entries:
        suspicious = item.get("quality", {}).get("suspicious", [])
        if not suspicious:
            continue
        any_suspicious = True
        lines.append("")
        lines.append(f"### {item['index']}. {item['name']}")
        for seg in suspicious[:10]:
            reasons = "; ".join(seg["reasons"])
            lines.append(
                f"- `{format_clock(seg['start'])} --> {format_clock(seg['end'])}` "
                f"({reasons}): {seg['text']}"
            )
    if not any_suspicious:
        lines.append("")
        lines.append("未发现明显低置信度或重复异常片段。")
    (output_root / "quality_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


def is_cuda_oom(exc: BaseException) -> bool:
    text = str(exc).lower()
    return "cuda" in text and "out of memory" in text


def clear_cuda() -> None:
    gc.collect()
    if torch.cuda.is_available():
        torch.cuda.empty_cache()
        try:
            torch.cuda.ipc_collect()
        except Exception:
            pass


def transcribe_with_retry(model, audio: np.ndarray, device: str, job_label: str) -> dict:
    kwargs = {
        "language": "zh",
        "task": "transcribe",
        "initial_prompt": PROMPT,
        "fp16": (device == "cuda"),
        "verbose": False,
        "temperature": (0.0, 0.2, 0.4, 0.6),
        "condition_on_previous_text": True,
    }
    clear_cuda()
    try:
        return model.transcribe(audio, **kwargs)
    except Exception as exc:
        if device != "cuda" or not is_cuda_oom(exc):
            raise
        log(f"{job_label} CUDA OOM; clearing cache and retrying once")
        clear_cuda()
        time.sleep(5)
        return model.transcribe(audio, **kwargs)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--video-root", type=Path, default=Path("原始视频素材"))
    parser.add_argument("--output-root", type=Path, default=Path("transcripts"))
    parser.add_argument("--cache-root", type=Path, default=Path(".asr_cache") / "audio")
    parser.add_argument("--ffmpeg", type=Path, required=True)
    parser.add_argument("--model", default="large-v3-turbo")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--audio-only", action="store_true")
    args = parser.parse_args()

    ffmpeg = args.ffmpeg.resolve()
    if not ffmpeg.exists():
        raise FileNotFoundError(ffmpeg)

    jobs = build_jobs(args.video_root, args.output_root, args.cache_root)
    if not jobs:
        log(f"No video files found under {args.video_root}")
        return 1

    log(f"Found {len(jobs)} video file(s)")
    args.output_root.mkdir(parents=True, exist_ok=True)
    args.cache_root.mkdir(parents=True, exist_ok=True)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    log(f"Using device: {device}")
    model = None
    if not args.audio_only:
        log(f"Loading Whisper model: {args.model}")
        model = whisper.load_model(args.model, device=device)
        log("Model loaded")

    manifest: list[dict] = []
    manifest_path = args.output_root / "manifest.json"
    if manifest_path.exists() and not args.overwrite:
        try:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            manifest = []
    by_source = {item.get("source"): item for item in manifest}

    for job in jobs:
        out_json = job.output_dir / "transcript.json"
        existing_entry = by_source.get(str(job.video))
        if out_json.exists() and not args.overwrite and existing_entry:
            log(f"[{job.index}/{len(jobs)}] skip existing: {job.video.name}")
            continue

        log(f"[{job.index}/{len(jobs)}] extract audio: {job.video.name}")
        run_ffmpeg(ffmpeg, job.video, job.audio_path, overwrite=args.overwrite)
        audio = load_wav_mono_float32(job.audio_path)
        duration = len(audio) / 16000.0

        if args.audio_only:
            log(f"[{job.index}/{len(jobs)}] audio ready: {format_clock(duration)}")
            continue

        assert model is not None
        log(f"[{job.index}/{len(jobs)}] transcribe: {format_clock(duration)}")
        result = transcribe_with_retry(model, audio, device, f"[{job.index}/{len(jobs)}]")
        result, removed = postprocess_result(result)
        result["removed_hallucinations"] = removed
        qa = save_outputs(job, args.model, device, duration, result)
        entry = {
            "index": job.index,
            "name": job.video.name,
            "source": str(job.video),
            "output_dir": str(job.output_dir),
            "audio": str(job.audio_path),
            "duration": duration,
            "quality": qa,
            "completed_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        }
        by_source[str(job.video)] = entry
        manifest = sorted(by_source.values(), key=lambda x: int(x.get("index", 999999)))
        write_manifest(args.output_root, manifest)
        write_quality_report(args.output_root, manifest)
        log(
            f"[{job.index}/{len(jobs)}] done: suspicious={qa.get('suspicious_count', 0)} "
            f"output={job.output_dir}"
        )
        del audio
        del result
        clear_cuda()

    write_manifest(args.output_root, manifest)
    write_quality_report(args.output_root, manifest)
    log("All done")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except KeyboardInterrupt:
        log("Interrupted")
        raise
