import json
import re
from pydantic import BaseModel, Field
from typing import List
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from src.config import GEMINI_MODEL_NAME

class RawChunk(BaseModel):
    start_time: str = Field(description="Strict HH:MM:SS.mmm format")
    end_time: str = Field(description="Strict HH:MM:SS.mmm format")
    line_1_text: str = Field(description="Setup line: 1 to 2 words ONLY.")
    line_2_text: str = Field(description="Punchline/Keyword: 1 to 2 words ONLY.")

class StructuredTimeline(BaseModel):
    captions: List[RawChunk]

@retry(
    stop=stop_after_attempt(5), 
    wait=wait_exponential(multiplier=2, min=4, max=30),
    retry=retry_if_exception_type(Exception)
)
def run_structuring_agent(uploaded_file, master_translation: str, client: genai.Client) -> list[dict]:
    print("[Agent 2: Structurer] Slicing into viral micro-chunks with precise timecodes...")
    
    # Fast-fail for non-speech edge cases caught by Agent 1
    if master_translation in ["NO_AUDIO_DETECTED", "MUSIC_OR_AMBIENCE_ONLY", "UNINTELLIGIBLE_AUDIO"]:
        return []
    
    master_prompt = f"""
SYSTEM OVERVIEW
================
You are a Master Short-Form Video Editor and Timeline Structurer. 
You sync translated conversational text directly to the exact audio cadence of the provided video file.

MASTER SPOKEN TEXT: 
"{master_translation}"

GOAL
----
Slice the master text into rapid micro-chunks and map them to accurate start and end timestamps.

INSTRUCTIONS & CONSTRAINTS
--------------------------
1. Micro-Chunking Limits (STRICT):
   - 'line_1_text' MUST be 1 or 2 words maximum.
   - 'line_2_text' MUST be 1 or 2 words maximum.
   - The total words on screen at any given timestamp must NEVER exceed 4 words.
2. Clean Text: Absolutely no brackets [ ], emojis, quotes, or markdown.
3. TIMESTAMP FORMAT (STRICT): 
   - Every media timecode MUST be the fixed-width string HH:MM:SS.mmm
   - HH = zero-padded hours, MM = zero-padded minutes, SS = zero-padded seconds, .mmm = exactly 3 digits for milliseconds.
4. TIMELINE PACING (CRITICAL):
   - Do NOT force artificial, repetitive timestamp grids (e.g., jamming every chunk into exactly 0.9-second or 1.0-second intervals).
   - Listen to the EXACT pacing, pauses, and breaths of the speaker in the audio.
   - Let the captions breathe! If the speaker talks slowly and takes 2.5 seconds to say a 4-word phrase, the timestamp chunk MUST span that full 2.5 seconds. 
   - Never rush the on-screen text faster than the human voice.

EDGE CASE HANDLING
------------------
• If the speaker talks extremely fast, you must still adhere to the 1-2 words per line rule, utilizing faster timestamp intervals ONLY when the audio demands it.
• If there is a long pause in speech, leave a gap in the timestamps (do not stretch the previous caption across silence).

OUTPUT REQUIREMENTS
-------------------
• Return ONLY a valid JSON object matching the requested schema.
    """
    
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL_NAME,
            contents=[uploaded_file, master_prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=StructuredTimeline,
                temperature=0.0 # Deterministic output required for timecodes
            )
        )
        
        raw_text = response.text.strip()
        
        # Robust JSON Extraction
        try:
            json_data = json.loads(raw_text)
        except json.JSONDecodeError:
            start_idx = raw_text.find('{')
            end_idx = raw_text.rfind('}') + 1
            if start_idx != -1 and end_idx > start_idx:
                json_data = json.loads(raw_text[start_idx:end_idx])
            else:
                raise ValueError("No JSON object found in response")
        
        data = StructuredTimeline.model_validate(json_data)
        
        clean_chunks = []
        for chunk in data.captions:
            c = chunk.model_dump()
            c["line_1_text"] = re.sub(r"[\[\]\(\)\"\']", "", c["line_1_text"]).strip()
            c["line_2_text"] = re.sub(r"[\[\]\(\)\"\']", "", c["line_2_text"]).strip()
            clean_chunks.append(c)
            
        return clean_chunks
        
    except Exception as e:
        print(f"\n[AGENT 2 WARNING]: API or JSON failure. Retrying... | Error: {str(e)}")
        raise e