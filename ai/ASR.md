# 本地短录音转写

从仓库根目录运行，使用 Python 3.12。先安装依赖。

    python -m pip install -r ai/requirements-audio.txt -r ai/requirements-sensevoice.txt numpy

从 [SenseVoice 模型目录](https://huggingface.co/csukuangfj/sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17/tree/main) 下载 model.int8.onnx 和 tokens.txt 到 models/sensevoice/。模型与测试录音不会随 Git 传输。此接口使用 CPU，无需安装 Whisper。

    from ai.asr_service import transcribe
    result = transcribe("test_data/audio/002.wav", language="yue")
    if result["success"]:
        print(result["text"])
    else:
        print(result["error"])

传入后端已校验权限、大小和时长的本地短录音，勿直接接收客户端指定的文件路径。同步函数，异步后端应放到工作线程执行。默认粤语 yue，也可用 auto。language 只反映请求设置。duration 为秒，无法读取时为 None。返回整段文字，不含分句时间戳。

先保存原声及照片关联，再调用转写。失败时保留录音并允许重试。临时 WAV 自动清理，调用方负责保存返回值。

普通话模式使用 language="zh"，与粤语共用 SenseVoiceSmall 模型。命令行示例为 `python -m ai.asr_service path/to/recording.wav --language zh`。手机端接入时，后端的 Language 枚举也需接受 zh。
