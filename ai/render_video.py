"""按分镜合成本地 MP4。"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]


def srt_time(seconds):
    whole, ms = divmod(round(seconds * 1000), 1000)
    minutes, sec = divmod(whole, 60)
    hour, minute = divmod(minutes, 60)
    return f"{hour:02d}:{minute:02d}:{sec:02d},{ms:03d}"


def render_video(storyboard, output):
    board = json.loads(storyboard.read_text(encoding="utf-8-sig"))
    scenes = board["scenes"]
    transition = board.get("transition", "fade")
    if transition not in ("fade", "slide", "cut"):
        raise ValueError("transition 只能是 fade、slide 或 cut")
    if not scenes:
        raise ValueError("分镜没有镜头")
    output = output.resolve()
    if output.exists():
        raise FileExistsError(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        folder = Path(temp)
        args, filters, tracks, captions = [], [], [], []
        elapsed = 0.0
        for i, scene in enumerate(scenes):
            start, end = scene["start"], scene["end"]
            if abs(start - elapsed) > 0.002 or end <= start:
                raise ValueError(f"第 {i + 1} 个镜头时间无效")
            duration = end - start
            image = (ROOT / scene["image"]).resolve(strict=True)
            audio = (ROOT / scene["audio"]).resolve(strict=True)
            args.extend(["-loop", "1", "-framerate", "30", "-i", str(image), "-i", str(audio)])
            # Only fade the picture around a cut. Audio and captions keep their timeline.
            fades = ""
            if transition == "fade" and duration >= 0.2:
                fade_time = min(0.22, duration / 4)
                if i > 0:
                    fades += f",fade=t=in:st=0:d={fade_time:.6f}"
                if i < len(scenes) - 1:
                    fades += f",fade=t=out:st={duration - fade_time:.6f}:d={fade_time:.6f}"
            picture = f"[v{i}]"
            slide = transition == "slide" and i > 0 and duration >= 0.2
            if slide:
                picture = f"[picture{i}]"
            filters.extend([
                f"[{i*2}:v]scale=720:1280:force_original_aspect_ratio=decrease:force_divisible_by=2,pad=720:1280:(ow-iw)/2:(oh-ih)/2,setsar=1,trim=duration={duration:.6f},setpts=PTS-STARTPTS{fades}{picture}",
                f"[{i*2+1}:a]aformat=sample_rates=48000:channel_layouts=stereo,apad,atrim=duration={duration:.6f},asetpts=PTS-STARTPTS[a{i}]",
            ])
            if slide:
                slide_time = min(0.4, duration / 2)
                filters.extend([
                    f"color=c=black:s=720x1280:r=30:d={duration:.6f}[backdrop{i}]",
                    f"[backdrop{i}]{picture}overlay=x='W*max(0,1-t/{slide_time:.6f})^2':"
                    f"y=0:shortest=1:eval=frame[v{i}]",
                ])
            tracks.append(f"[v{i}][a{i}]")

            scene_captions = scene.get("captions")
            if scene_captions is None:
                scene_captions = [
                    {"start": start, "end": end, "text": scene.get("subtitle", "")}
                ]

            for cue in scene_captions:
                cue_start, cue_end = cue["start"], cue["end"]
                if not start <= cue_start < cue_end <= end:
                    raise ValueError(f"第 {i + 1} 个镜头的字幕超出镜头时间范围")

                text = " ".join(cue["text"].split())
                if text:
                    captions.append(
                        f"{len(captions) + 1}\n"
                        f"{srt_time(cue_start)} --> {srt_time(cue_end)}\n"
                        f"{text}"
                    )
            elapsed = end
        filters.append("".join(tracks) + f"concat=n={len(scenes)}:v=1:a=1[video][audio]")
        video = "[video]"
        if captions:
            (folder / "captions.srt").write_text("\n\n".join(captions) + "\n", encoding="utf-8")
            filters.append("[video]subtitles=captions.srt:force_style='FontName=Microsoft YaHei,FontSize=16,MarginV=24'[captioned]")
            video = "[captioned]"
        result = folder / "render.mp4"
        subprocess.run([
            imageio_ffmpeg.get_ffmpeg_exe(), "-hide_banner", "-loglevel", "error", "-nostdin",
            *args, "-filter_complex_threads", "2", "-filter_complex", ";".join(filters),
            "-map", video, "-map", "[audio]", "-r", "30",
            "-c:v", "libx264", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-movflags", "+faststart", str(result),
        ], check=True, cwd=folder)
        result.rename(output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("storyboard", nargs="?", type=Path, default=ROOT / "results/storyboard-yue-six.json")
    parser.add_argument("output", nargs="?", type=Path, default=ROOT / "results/storyboard-yue-six.mp4")
    args = parser.parse_args()
    print(render_video(args.storyboard, args.output))
