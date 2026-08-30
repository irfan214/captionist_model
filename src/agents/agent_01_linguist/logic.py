import json
from pydantic import BaseModel, Field
from google import genai
from google.genai import types
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from src.config import GEMINI_MODEL_NAME

class DualTranslationReport(BaseModel):
    tamil_transcription: str = Field(description="The exact spoken Tamil/Tanglish transcription in its native language.")
    english_translation: str = Field(description="CRITICAL: MUST BE 100% ENGLISH. Punchy, conversational spoken-English translation. NEVER include Tamil words here.")

@retry(
    stop=stop_after_attempt(5), 
    wait=wait_exponential(multiplier=2, min=4, max=30),
    retry=retry_if_exception_type(Exception)
)
def run_linguist_agent(uploaded_file, client: genai.Client) -> dict:
    print("\n[Agent 1: Linguist] Transcribing Tamil and executing hyper-strict English translation...")
    
    master_prompt = """
SYSTEM OVERVIEW
================
You are an Elite Linguistic Analyst and Social Media Copywriter specializing in viral Short-form Video (Reels/TikTok). 
You process audio streams directly and output a highly accurate JSON translation report.

GOAL
----
1. Transcribe the exact audio spoken in Tamil/Tanglish.
2. Translate it into NATURAL, SPOKEN CONVERSATIONAL ENGLISH.

INSTRUCTIONS
------------
• Listen to the attached video/audio file carefully.
• Capture the exact essence, slang, and emotion of the Tanglish source.
• The English translation MUST sound like a high-energy creator speaking natively (e.g., use contractions like "isn't", "you're", "let's").
• Do NOT use formal, bookish, or robotic grammar.

CRITICAL LANGUAGE ISOLATION RULES
---------------------------------
• The `tamil_transcription` field is EXCLUSIVELY for the original Tamil/Tanglish words.
• The `english_translation` field is EXCLUSIVELY for the English translation.
• YOU ARE STRICTLY FORBIDDEN FROM PLACING TAMIL OR TANGLISH WORDS IN THE `english_translation` FIELD. 
• If the `english_translation` field contains anything other than 100% pure English, the downstream renderer will crash.

CONSTRAINTS
-----------
• Strictly avoid brackets [ ], parentheses ( ), markdown quotes, speaker tags, or timestamps in the text.
• Truncation: Never truncate the transcription. You must process the entire file.
• Schema Compliance: The output must strictly follow the defined JSON schema.

EDGE CASE HANDLING
------------------
1. Audio & Sync-Related Edge Cases:
• If the video contains NO AUDIO TRACK or is entirely mute:
  - tamil_transcription: "NO_AUDIO_DETECTED"
  - english_translation: "NO_AUDIO_DETECTED"
• If the video contains ONLY music or ambient noise with NO speech:
  - tamil_transcription: "MUSIC_OR_AMBIENCE_ONLY"
  - english_translation: "MUSIC_OR_AMBIENCE_ONLY"
• If the language cannot be identified or is completely unintelligible:
  - tamil_transcription: "UNINTELLIGIBLE_AUDIO"
  - english_translation: "UNINTELLIGIBLE_AUDIO"

CONTRACT-LEVEL SAFETY RULE
--------------------------
• If you do not hear speech clearly, you must state it.
• Empty output with explanation is always correct. Fabricated hallucinated speech is always incorrect.
    """
    
    try:
        response = client.models.generate_content(
            model=GEMINI_MODEL_NAME,
            contents=[uploaded_file, master_prompt],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=DualTranslationReport,
                temperature=0.1 # Lowered temperature to heavily enforce strict language rules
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
                
        report = DualTranslationReport.model_validate(json_data)
        return report.model_dump()
        
    except Exception as e:
        print(f"\n[AGENT 1 WARNING]: API or JSON failure. Retrying... | Error: {str(e)}")
        raise e