# 方言转写准备

使用 PyCharm 打开仓库根目录，选择已有解释器 `.venv\Scripts\python.exe`。当前脚本只用 Python 标准库。

1. 把获得同意的原声放在根目录的 test_data/audio，照片放在 test_data/images。
2. 在 test_data/labels.json 填写每段录音的文件名、方言和逐字听写。按真实文件名修改，纯语音的 image 填 null。每条记录使用不同 id。
3. 在项目根目录运行 `.\.venv\Scripts\python.exe tests\check_data.py`。它只检查文件和标注，不上传素材，也不执行 AI 识别。

首次先检查一条，再补齐五组图音和一段完整讲述。已有图音绑定由后端保存，转写失败时保留原声。
