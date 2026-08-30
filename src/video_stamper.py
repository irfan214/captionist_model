import os
import time
import subprocess
from src.utils import timestamp_to_seconds

def generate_ass_file(captions: list[dict], ass_path: str, video_w: int, video_h: int):
    CAPTION_DELAY = 0.60
    
    # CENTER-SCREEN PLACEMENT MATH:
    # A vertical video is 1920 pixels tall. The absolute center is 960px.
    # We keep Alignment=2 (Bottom-Center anchor) but push the MarginV up to the middle.
    # - Line 2 (PunchLine) sits at MarginV=900 (Just below center)
    # - Line 1 (SetupLine) sits at MarginV=1040 (Just above center)
    
    ass_header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {video_w}
PlayResY: {video_h}
WrapStyle: 1

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: SetupLine,Proxima Nova Cond Medium,80,&H00FFFFFF,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,0,5,2,30,30,1040,1
Style: PunchLine,Europa Grotesk SH,140,&H00FFE563,&H000000FF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,0,6,2,30,30,900,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    
    with open(ass_path, "w", encoding="utf-8") as f:
        f.write(ass_header)
        
        for item in captions:
            start_sec = max(0, timestamp_to_seconds(item["start_time"]) + CAPTION_DELAY)
            end_sec = max(0.1, timestamp_to_seconds(item["end_time"]) + CAPTION_DELAY)
            
            line1 = item.get("line_1_text", "").strip()
            line2 = item.get("line_2_text", "").strip()
            
            if end_sec <= start_sec or (not line1 and not line2):
                continue
                
            def format_ass_time(sec):
                h = int(sec // 3600)
                m = int((sec % 3600) // 60)
                s = int(sec % 60)
                cs = int((sec - int(sec)) * 100)
                return f"{h}:{m:02d}:{s:02d}.{cs:02d}"
                
            ass_start = format_ass_time(start_sec)
            ass_end = format_ass_time(end_sec)
            
            if line1:
                f.write(f"Dialogue: 0,{ass_start},{ass_end},SetupLine,,0,0,0,,{line1}\n")
            if line2:
                f.write(f"Dialogue: 0,{ass_start},{ass_end},PunchLine,,0,0,0,,{line2}\n")

def stamp_captions_on_video(input_video_path: str, output_video_path: str, captions: list[dict], font_size: int = 65) -> str:
    render_start_time = time.time()
    print(f"\n[Renderer] Burning dynamic center-screen micro-captions via Hardware NVENC...")
    
    os.makedirs(os.path.dirname(output_video_path), exist_ok=True)
    ass_path = "temp_subs.ass"
    fonts_dir = "fonts"
    
    video_w, video_h = 1080, 1920
    generate_ass_file(captions, ass_path, video_w, video_h)
    
    safe_ass_path = ass_path.replace("\\", "/")
    safe_fonts_dir = fonts_dir.replace("\\", "/")
    
    ffmpeg_cmd = [
        "ffmpeg", "-y", "-hwaccel", "cuda", 
        "-i", input_video_path,
        "-vf", f"ass='{safe_ass_path}':fontsdir='{safe_fonts_dir}'",
        "-c:v", "h264_nvenc",
        "-pix_fmt", "yuv420p",
        "-preset", "p6",
        "-b:v", "20000k",
        "-c:a", "copy", 
        output_video_path
    ]
    
    try:
        subprocess.run(ffmpeg_cmd, check=True, capture_output=True, text=True)
    except FileNotFoundError:
        print("\n❌ [RENDER FATAL ERROR]: Python cannot find FFmpeg!")
        print("Your IDE terminal has not loaded the new Windows PATH variables yet.")
        raise RuntimeError("Please completely restart VS Code so it can see FFmpeg.")
    except subprocess.CalledProcessError as e:
        print("\n❌ [RENDER FATAL ERROR]: FFmpeg crashed during rendering.")
        print("\n--- RAW FFMPEG CRASH LOG ---")
        print(e.stderr)
        print("----------------------------\n")
        raise RuntimeError("Hardware render failed. Check the FFmpeg crash log above.")
    except Exception as e:
        print(f"\n❌ [RENDER FATAL ERROR]: An unknown system error occurred: {str(e)}")
        raise RuntimeError(f"Unknown render error: {str(e)}")
    finally:
        if os.path.exists(ass_path):
            os.remove(ass_path)
            
    render_time = time.time() - render_start_time
    print(f"[Renderer] Export Completed in: {render_time:.2f} seconds.")
    return output_video_path