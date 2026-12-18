# 有声照片成片联调

`ai/storyboard.py` 负责根据已配对的图片和录音生成分镜，可复用其中的 `build_storyboard(pairs)`。`ai/render_video.py` 读取分镜 JSON，导出竖屏 MP4。已有字幕和录音时长时，后端也可以直接构造下面的 JSON。直接导出无需安装或加载语音模型。

## 在 C 的电脑上试跑

从仓库根目录执行：

```powershell
python -m pip install -r ai/requirements-audio.txt
```

用获准测试的素材填写 JSON，保存到 `results/your-storyboard.json`。下面的路径和 4.100 秒是示例，请替换成实际文件名和录音时长。

```json
{
  "duration": 4.100,
  "scenes": [
    {
      "image": "test_data/images/sample.jpg",
      "audio": "test_data/audio/sample.wav",
      "start": 0.000,
      "end": 4.100,
      "subtitle": "这是一段测试字幕"
    }
  ]
}
```

- `image` 和 `audio` 用后端已保存并验证访问权限的路径。相对路径从仓库根目录计算。手机端可传记录编号，由后端查找实际路径。
- `start` 和 `end` 是整部视频中的秒数，首段从 0 开始，下一段的 `start` 接上一段的 `end`。镜头时长按对应录音设置。
- `subtitle` 是当前镜头的整段字幕。可以填空字符串。总 `duration` 等于最后一个 `end`。

```powershell
python -m ai.render_video results/your-storyboard.json results/your-video.mp4
```

输出文件已存在时请换名字。后端可用 `from ai.render_video import render_video` 导入，并传入两个 `pathlib.Path` 对象。导出是同步任务，异步后端可放入工作线程，每次使用独立的输出文件名。中文硬字幕需部署机器具备可显示中文的字体，Windows 当前脚本使用 Microsoft YaHei。

先用一组素材检查图片、原声和字幕，再用两组素材检查换图是否同步。导出成功后把视频保存为后端可访问的作品，向手机端返回可播放的 URL。测试照片、录音、分镜结果和导出文件保存在本地忽略目录。

## 分句字幕与字幕修订

镜头可增加 captions 数组，每项包含 start、end 和 text。时间以整部视频的开头为 0，字幕范围需在该镜头内。没有 captions 字段时使用整段 subtitle。传空数组可以隐藏该镜头的字幕。

修改某句 text 后，用新的输出文件名重新调用 render_video。保留该句的开始和结束时间，就能只替换字幕内容。
