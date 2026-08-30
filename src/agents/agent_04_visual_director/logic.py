import time

def run_visual_agent(validated_chunks: list[dict]) -> list[dict]:
    """
    Analyzes the validated timeline chunks and applies keyword targeting logic.
    This primes the data payload for the hardware FFmpeg renderer.
    """
    print("[Agent 4: Visual Director] Tagging keywords for animation highlights...")
    start_timer = time.time()
    
    if not validated_chunks:
        return []

    final_captions = []
    
    for chunk in validated_chunks:
        final_chunk = chunk.copy()
        
        # Default algorithmic keyword logic: 
        # If Line 2 (PunchLine) has text, we treat it as the primary visual keyword focus.
        line_2 = final_chunk.get("line_2_text", "").strip()
        
        if len(line_2) > 0:
            final_chunk["is_keyword"] = True
        else:
            final_chunk["is_keyword"] = False
            
        final_captions.append(final_chunk)

    execution_time = time.time() - start_timer
    print(f"[Agent 4: Visual Director] Execution Time: {execution_time:.2f} seconds.")
    
    return final_captions