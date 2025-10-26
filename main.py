import openai
import base64
import os
import ffmpeg  # The ffmpeg-python wrapper
import wave    # To save the final PCM audio

# ==============================================================================
# --- 1. USER CONFIGURATION ---
#
# Change these variables to customize your video!
#
# ==============================================================================

# 1. The video file you want to use
INPUT_VIDEO_PATH = "input.mkv"

# 2. The style for the LLM to rewrite the text in
# (e.g., "a magical girl", "a pirate", "a robot", "an ancient philosopher")
LLM_STYLE_PROMPT = "sound like an awesome giga chad"

# 3. The base voice you want to use for cloning
#
# (Available: 'belinda', 'broom_salesman', 'chadwick', 'en_man', 'en_woman', 'mabel', 'vex', 'zh_man_sichuan')
VOICE_TO_CLONE = "chadwick"

# 4. A list of emotions or tones to apply to that voice
EMOTIONS_TO_TRY = {
    # "happy": "sounds very happy and cheerful",
    # "angry": "sounds angry and forceful",
    # "whispering": "is whispering the entire time",
    # "sad": "sounds very sad and somber",
}

# ==============================================================================
# --- 2. SCRIPT INITIALIZATION ---
# (You don't need to change anything below this line)
# ==============================================================================

print("Initializing configuration...")

# API Client Setup
BOSON_API_KEY = os.getenv("BOSON_API_KEY")
if not BOSON_API_KEY:
    print("Error: BOSON_API_KEY environment variable not set.")
    exit()

client = openai.Client(
    api_key=BOSON_API_KEY,
    base_url="https://hackathon.boson.ai/v1"  #
)

# File paths
EXTRACTED_AUDIO_PATH = "extracted_audio.wav"

# Model Names
MODEL_TRANSCRIBE = "higgs-audio-understanding-Hackathon" #
MODEL_LLM = "Qwen3-32B-non-thinking-Hackathon" #
MODEL_TTS = "higgs-audio-generation-Hackathon" #

# Helper function
def encode_audio_to_base64(file_path: str) -> str: #
    """Encode audio file to base64 format."""
    with open(file_path, "rb") as audio_file:
        return base64.b64encode(audio_file.read()).decode("utf-8")

# --- 3. STEP 1: EXTRACT AUDIO FROM VIDEO ---
print(f"\n[Step 1/5] Extracting audio from {INPUT_VIDEO_PATH}...")
try:
    (
        ffmpeg
        .input(INPUT_VIDEO_PATH)
        .output(EXTRACTED_AUDIO_PATH, acodec='pcm_s16le', ar=24000, ac=1) # 24kHz for API
        .run(overwrite_output=True, quiet=True)
    )
    print(f"-> Audio extracted to {EXTRACTED_AUDIO_PATH}")
except ffmpeg.Error as e:
    print("Error extracting audio:", e.stderr.decode())
    exit()

# --- 4. STEP 2: TRANSCRIBE AUDIO TO TEXT ---
print(f"\n[Step 2/5] Transcribing audio with {MODEL_TRANSCRIBE}...")
try:
    audio_base64 = encode_audio_to_base64(EXTRACTED_AUDIO_PATH)
    file_format = EXTRACTED_AUDIO_PATH.split(".")[-1]

    response = client.chat.completions.create(
        model=MODEL_TRANSCRIBE,
        messages=[
            {"role": "system", "content": "Transcribe this audio for me. Just provide the text."},
            {"role": "user", "content": [{"type": "input_audio", "input_audio": {"data": audio_base64, "format": file_format}}]},
        ],
        temperature=0.0,
    ) #
    original_text = response.choices[0].message.content
    original_word_count = len(original_text.split())
    print(f"-> Original Text: '{original_text}' (Word Count: {original_word_count})")

except Exception as e:
    print("Error during transcription:", e)
    exit()

# --- 5. STEP 3: TRANSFORM TEXT WITH LLM ---
print(f"\n[Step 3/5] Transforming text with {MODEL_LLM}...")
try:
    # Use the new user-defined style prompt
    system_prompt = (
        "You are a creative rewrite assistant. "
        f"Rewrite the user's text to {LLM_STYLE_PROMPT}. "
        f"CRITICAL RULES: "
        f"1. BE EXTREMELY CONCISE. Your response must be exactly {original_word_count} words long. "
        "2. Your response must contain ONLY the rewritten text. Do not add any explanation or other words."
    )
    
    response = client.chat.completions.create(
        model=MODEL_LLM,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": original_text}
        ],
        max_tokens=1024,
        temperature=0.8
    ) #
    
    new_text = response.choices[0].message.content.strip() 
    print(f"-> Transformed Text: '{new_text}' (Word Count: {len(new_text.split())})")

except Exception as e:
    print("Error during text transformation:", e)
    exit()

# --- 6. STEP 4 & 5: GENERATE, SCALE, & MUX AUDIO (IN A LOOP) ---

# Auto-generate the list of styles based on user config
styles_to_generate = []
base_voice_name = f"base_{VOICE_TO_CLONE}"

# 1. Add the base voice
styles_to_generate.append({
    "name": base_voice_name, 
    "method": "simple", 
    "voice": VOICE_TO_CLONE
})

# 2. Add all the emotional variations
for emotion_name, emotion_prompt in EMOTIONS_TO_TRY.items():
    styles_to_generate.append({
        "name": f"{VOICE_TO_CLONE}_{emotion_name}",
        "method": "clone",
        "ref_audio_name": f"new_audio_{base_voice_name}.wav", # Clones the base voice
        "system_prompt": (
            "You are an AI assistant. Convert the text to speech. "
            "<|scene_desc_start|> "
            f"The speaker {emotion_prompt}. "
            "<|scene_desc_end|>"
        ) #
    })

# Get the video duration ONCE before the loop
print(f"\nProbing video duration for syncing...")
video_info = ffmpeg.probe(INPUT_VIDEO_PATH)
video_duration = float(video_info['format']['duration'])
print(f"-> Video duration set to {video_duration:.2f}s")

print(f"\n[Step 4/5] Generating {len(styles_to_generate)} audio variations...")

for style in styles_to_generate:
    style_name = style["name"]
    print(f"\n--- Generating style: {style_name} ---")
    
    current_audio_path = f"new_audio_{style_name}.wav"
    current_video_path = f"final_video_{style_name}.mp4"

    try:
        # --- 4a. GENERATE AUDIO ---
        if style["method"] == "simple":
            response = client.audio.speech.create(
                model=MODEL_TTS,
                voice=style["voice"],
                input=new_text,
                response_format="pcm"
            ) #
            pcm_data = response.content
        
        elif style["method"] == "clone":
            ref_audio_file = style["ref_audio_name"]
            if not os.path.exists(ref_audio_file):
                print(f"Error: Reference audio '{ref_audio_file}' not found. Skipping {style_name}.")
                continue
                
            resp = client.chat.completions.create(
                model=MODEL_TTS,
                messages=[
                    {"role": "system", "content": style["system_prompt"]},
                    {"role": "user", "content": new_text}, 
                    {
                        "role": "assistant",
                        "content": [{
                            "type": "input_audio",
                            "input_audio": {"data": encode_audio_to_base64(ref_audio_file), "format": "wav"}
                        }],
                    },
                    {"role": "user", "content": new_text},
                ],
                modalities=["text", "audio"],
                max_completion_tokens=4096,
                stream=False,
            ) #
            audio_b64 = resp.choices[0].message.audio.data
            pcm_data = base64.b64decode(audio_b64) #

        # Save the audio file
        num_channels = 1        
        sample_width = 2        
        sample_rate = 24000   
        with wave.open(current_audio_path, 'wb') as wav:
            wav.setnchannels(num_channels)
            wav.setsampwidth(sample_width)
            wav.setframerate(sample_rate)
            wav.writeframes(pcm_data)
        print(f"-> New audio file saved to {current_audio_path}")

        # --- 4b. SCALE AUDIO & MUX VIDEO ---
        print(f"-> Scaling and Muxing video for {style_name}...")
        
        audio_info = ffmpeg.probe(current_audio_path)
        audio_duration = float(audio_info['format']['duration'])
        
        speed_factor = audio_duration / video_duration
        print(f"-> Audio: {audio_duration:.2f}s. Scaling audio by {speed_factor:.2f}x to match video.")

        input_video = ffmpeg.input(INPUT_VIDEO_PATH)
        input_audio = ffmpeg.input(current_audio_path)

        # Apply the 'atempo' filter
        filtered_audio = input_audio.filter('atempo', speed_factor)
        if speed_factor > 2.0: # Chain filter for high speed-up
            filtered_audio = input_audio.filter('atempo', 2.0).filter('atempo', speed_factor / 2.0)
        elif speed_factor < 0.5: # Chain filter for high slow-down
             filtered_audio = input_audio.filter('atempo', 0.5).filter('atempo', speed_factor / 0.5)
        
        (
            ffmpeg
            .output(
                input_video['v'],
                filtered_audio,
                current_video_path, 
                vcodec='copy',
                acodec='aac'
            )
            .global_args('-shortest')
            .run(overwrite_output=True, quiet=True)
        )
        print(f"-> Successfully created {current_video_path}")

    except Exception as e:
        print(f"Error processing style {style_name}: {e}")
        continue 

print(f"\n🎉 SUCCESS! All videos have been generated.")