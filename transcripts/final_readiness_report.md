# 最终文稿可用性说明

- 生成时间：2026-05-17 05:11:47
- 原始视频数量：20
- 已生成文稿数量：20
- AI-ready Markdown 数量：20
- 审计结果：pass 15 / review 5 / fail 0
- 最终使用目录：`ai_ready_transcripts`

## 质量处理

- 使用 Whisper large-v3-turbo 进行中文 ASR，并加入安全课程术语提示。
- 针对四川、重庆、贵州口音及安全术语误听做了多轮规范化。
- 统一修正了 HTTP/HTTPS、Burp Suite、Charles、Fiddler、Wireshark、Proxifier、WebShell、Rootkit、内存马、勒索病毒、ICMP、JA3/JA3S、证书、正则表达式等高频误听。
- 已生成 txt、timestamp txt、srt、vtt、md、json，并额外生成适合直接喂给 AI 的 Markdown。
- 审计检查覆盖：数量一致性、时间轴覆盖、字数密度、低置信片段、ASS 字幕相似度、术语残留、乱码字符、长重复幻觉。

## Review 说明

以下文件被标为 review，是因为原始 ASR 低置信片段数量偏高；它们没有完整性失败，没有预设疑似术语残留，也没有明显长重复。已生成 `transcripts/review_samples.md` 供抽样查看。

- P177-第214-215天：应急响应篇&C2后门&权限维持手法&Windows&Linux基线检查&排查封锁清理.mp4：可疑片段 133
- P178-第216-217天：应急响应篇&勒索病毒&系统样本家族&解密渠道&寄生入口&异常定性&处置封锁.mp4：可疑片段 177
- P181-第222-223天：应急响应篇&Rookit后门&进程提取&网络发现&隐藏技术&Linux杀毒&OpenArk.mp4：可疑片段 180，ASS 相似度 0.700
- P183-第226-227天：设备部署篇&HIDS入侵检测&Elkeid&Wazuh&ATT&CK行为&日志采集&基线检查.mp4：可疑片段 255，ASS 相似度 0.744
- P184-第228-229天：流量分析篇&WebShell工具类&数据解密&特征研判&哥斯拉&天蝎&冰蝎&蚁剑.mp4：可疑片段 143

## 结论

当前 `ai_ready_transcripts` 下 20 份 Markdown 是最终可用版本，可直接作为后续 AI 学习材料输入。
