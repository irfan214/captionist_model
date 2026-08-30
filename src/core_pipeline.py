import os
import time
import json
import subprocess
from google import genai

from src.config import GEMINI_API_KEY
from src.agents.agent_01_linguist.logic import run_linguist_agent
from src.agents.agent_02_structuring.logic import run_structuring_agent
from src.agents.agent_03_qa_critic.logic import run_qa_agent
from src.agents.agent_04_visual_director.logic import run_visual_agent

# Initialize the Gemini Client once for the entire pipeline
client = genai.Client(api_key=GEMINI_API_KEY)

def extract_audio_proxy(video_path: str, base_filename: str) -> str:
    """
    Rips a lightweight audio proxy from the heavy video file using FFmpeg.
    This shrinks a 200MB upload down to ~2MB, drastically speeding up the AI upload step.
    """
    proxy_path = os.path.join(os.path.dirname(video_path), f"proxy_audio_{base_filename}.mp3")
    print(f"[System Manager] Ripping lightweight audio proxy from video...")
    
    # FFmpeg command to extract audio incredibly fast (no re-encoding, just extracting or fast MP3)
    # Using 64k bitrate because the AI only needs to hear speech, not cinematic audio quality.
    ffmpeg_cmd = [
        "ffmpeg", "-y", 
        "-i", video_path, 
        "-vn", # Disable video processing entirely
        "-acodec", "libmp3lame", 
        "-b:a", "64k", 
        proxy_path
    ]
    
    try:
        subprocess.run(ffmpeg_cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        return proxy_path
    except subprocess.CalledProcessError:
        print("[System Manager] WARNING: Audio extraction failed. Falling back to heavy video upload.")
        return video_path

def execute_multi_agent_pipeline(video_path: str, base_filename: str) -> list[dict]:
    """
    Executes the 4-stage Agentic Assembly Line using the Audio Proxy pattern.
    Ensures rigorous data validation and strict language isolation between agents.
    """
    overall_start_time = time.time()
    print(f"\n[System Manager] Initiating Pipeline for: {base_filename}")
    
    # 1. Local Pre-Processing: Extract the lightweight audio
    audio_proxy_path = extract_audio_proxy(video_path, base_filename)
    
    # 2. Upload ONLY the tiny audio proxy to Google's generative storage
    print(f"[System Manager] Uploading optimized media to Google Gemini Cloud...")
    upload_start = time.time()
    uploaded_file = client.files.upload(file=audio_proxy_path)
    print(f"[System Manager] Upload complete in {time.time() - upload_start:.2f} seconds.")
    
    try:
        # ==========================================
        # AGENT 1: LINGUIST (Dual Translation)
        # ==========================================
        a1_start = time.time()
        agent_1_report = run_linguist_agent(uploaded_file, client)
        
        _save_debug_log(base_filename, "01_linguist", agent_1_report)
        print(f"[Agent 1: Linguist] Execution Time: {time.time() - a1_start:.2f} seconds.")
        
        # ==========================================
        # THE CRITICAL DATA HANDOFF (Language Isolation)
        # ==========================================
        pure_english_text = agent_1_report.get("english_translation", "")
        
        if pure_english_text in ["NO_AUDIO_DETECTED", "MUSIC_OR_AMBIENCE_ONLY", "UNINTELLIGIBLE_AUDIO"]:
            print(f"[System Manager] Pipeline halted natively: {pure_english_text}")
            return [] 
            
        if not pure_english_text:
            raise ValueError("Agent 1 failed to return valid English text.")

        # ==========================================
        # AGENT 2: STRUCTURER (Micro-Chunking)
        # ==========================================
        a2_start = time.time()
        timeline_chunks = run_structuring_agent(uploaded_file, pure_english_text, client)
        
        _save_debug_log(base_filename, "02_structuring", timeline_chunks)
        print(f"[Agent 2: Structurer] Execution Time: {time.time() - a2_start:.2f} seconds.")
        
        if not timeline_chunks:
            raise ValueError("Agent 2 returned an empty timeline.")

        # ==========================================
        # AGENT 3: QA CRITIC (Timeline Validation)
        # ==========================================
        a3_start = time.time()
        validated_chunks = run_qa_agent(timeline_chunks)
        
        _save_debug_log(base_filename, "03_qa_critic", validated_chunks)
        print(f"[Agent 3: QA Critic] Execution Time: {time.time() - a3_start:.2f} seconds.")

        # ==========================================
        # AGENT 4: VISUAL DIRECTOR (Keyword Highlighting)
        # ==========================================
        a4_start = time.time()
        final_captions = run_visual_agent(validated_chunks)
        
        _save_debug_log(base_filename, "04_visual_director", final_captions)
        print(f"[Agent 4: Visual Director] Execution Time: {time.time() - a4_start:.2f} seconds.")
        
        total_time = time.time() - overall_start_time
        print(f"\n[System Manager] Total AI Pipeline Execution Time: {total_time:.2f} seconds.")
        
        return final_captions
        
    finally:
        # Cleanup Google Cloud Storage
        try:
            client.files.delete(name=uploaded_file.name)
            print("[System Manager] Cleared media from Google Cloud.")
        except Exception as e:
            print(f"[System Manager] Warning: Failed to delete cloud file: {e}")
            
        # Cleanup local audio proxy file
        if audio_proxy_path != video_path and os.path.exists(audio_proxy_path):
            try:
                os.remove(audio_proxy_path)
            except Exception:
                pass

def _save_debug_log(base_filename: str, agent_name: str, data: any):
    """Saves the output of each agent to the /outputs folder for visual debugging."""
    outputs_dir = os.path.join(os.getcwd(), "outputs")
    os.makedirs(outputs_dir, exist_ok=True)
    
    log_path = os.path.join(outputs_dir, f"{base_filename}_{agent_name}.json")
    with open(log_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)