import os
import shutil
from fastapi import FastAPI, File, UploadFile, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware

from src.core_pipeline import execute_multi_agent_pipeline
from src.video_stamper import stamp_captions_on_video

app = FastAPI(title="Agentic Viral Caption Engine", version="3.0.0")

app.add_middleware(
    CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"]
)

TEMP_DIR = os.path.join(os.getcwd(), "temp_storage")
os.makedirs(TEMP_DIR, exist_ok=True)

@app.post("/api/v1/translate-and-caption/")
async def process_video(file: UploadFile = File(...), font_size: int = Query(default=65)):
    input_path = os.path.join(TEMP_DIR, f"input_{file.filename}")
    output_path = os.path.join(TEMP_DIR, f"captioned_{file.filename}")
    clean_name = os.path.splitext(file.filename)[0]

    try:
        with open(input_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)

        # Triggers the Agentic Assembly Line (Logs saved to /outputs)
        captions = execute_multi_agent_pipeline(input_path, base_filename=clean_name)

        # Triggers the Animation Engine
        stamp_captions_on_video(
            input_video_path=input_path, 
            output_video_path=output_path, 
            captions=captions, 
            font_size=font_size
        )

        return FileResponse(path=output_path, media_type="video/mp4", filename=f"captioned_{file.filename}")
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(input_path):
            try:
                os.remove(input_path)
            except Exception:
                pass