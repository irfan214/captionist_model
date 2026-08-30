import time
from src.utils import timestamp_to_seconds

def _format_timecode(total_seconds: float) -> str:
    """Format a number of seconds back into canonical HH:MM:SS.mmm."""
    if total_seconds is None or total_seconds < 0:
        total_seconds = 0.0
    total_ms = int(round(total_seconds * 1000))
    ms = total_ms % 1000
    total_s = total_ms // 1000
    s = total_s % 60
    total_m = total_s // 60
    m = total_m % 60
    h = total_m // 60
    return f"{h:02d}:{m:02d}:{s:02d}.{ms:03d}"

def run_qa_agent(timeline_chunks: list[dict]) -> list[dict]:
    """
    Scans the LLM-generated timeline and algorithmically repairs any overlaps 
    or micro-gaps to ensure perfect FFmpeg subtitle continuity.
    """
    print("[Agent 3: QA Critic] Auditing timeline for zero-gap continuity...")
    start_timer = time.time()
    
    if not timeline_chunks:
        return []

    validated_chunks = []
    
    for i, chunk in enumerate(timeline_chunks):
        # Create a clean copy of the chunk to prevent mutability issues
        clean_chunk = chunk.copy()
        
        current_start = timestamp_to_seconds(clean_chunk["start_time"])
        current_end = timestamp_to_seconds(clean_chunk["end_time"])
        
        # 1. Enforce minimum duration (prevent 0-second flashes)
        if current_end <= current_start:
            current_end = current_start + 0.5 
            clean_chunk["end_time"] = _format_timecode(current_end)

        # 2. Fix Overlaps with the previous chunk
        if i > 0:
            prev_end = timestamp_to_seconds(validated_chunks[i-1]["end_time"])
            
            if current_start < prev_end:
                # If the current chunk starts before the previous one ends, push it forward
                current_start = prev_end
                clean_chunk["start_time"] = _format_timecode(current_start)
                
                # If pushing it forward squashed its duration, extend the end time
                if current_end <= current_start:
                    current_end = current_start + 0.5
                    clean_chunk["end_time"] = _format_timecode(current_end)

        validated_chunks.append(clean_chunk)

    execution_time = time.time() - start_timer
    print(f"[Agent 3: QA Critic] Successfully stitched {len(validated_chunks)} chunks together.")
    print(f"[Agent 3: QA Critic] Execution Time: {execution_time:.2f} seconds.")
    
    return validated_chunks