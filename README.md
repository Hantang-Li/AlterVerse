# AlterVerse 🗣️🎬

**AlterVerse** is a hackathon project built to test the creative limits of integrating the Qwen LLM with Boson's `higgs-audio` API. It's a Python script that lets you automatically transform any video into a funny, shareable meme clip with a new, perfectly-synced voice and style.

You can find the test input video (input.mkv) and some output videos under the 'out' folder.

## What It Does

This app provides a fun pipeline for creating shareable memes:
1.  **Transcribes** a video's dialogue using `higgs-audio-understanding-Hackathon`.
2.  **Transforms** the dialogue into a new style (like a "magical girl" or "philosopher") using the `Qwen3-32B-non-thinking-Hackathon` LLM.
3.  **Generates** a base audio clip in a chosen voice (e.g., 'belinda') using `higgs-audio-generation-Hackathon`'s simple API.
4.  **Clones** that base voice with various emotions (e.g., "happy," "angry") using the advanced `higgs-audio-generation-Hackathon` API.
5.  **Syncs** all generated audio clips by automatically timestretching them with FFmpeg to perfectly match the original video's length.

## Tech Stack
* **Python 3.10+**
* **Boson AI API**
    * `higgs-audio-understanding-Hackathon` (for Transcription)
    * `higgs-audio-generation-Hackathon` (for TTS & Voice Cloning)
* **Qwen LLM**
    * `Qwen3-32B-non-thinking-Hackathon` (for Text Transformation)
* **FFmpeg** (for all audio/video processing)
* **Python Libraries:** `openai`, `ffmpeg-python`, `wave`

## Setup and Installation

This script is designed to run in a Linux environment (like WSL Ubuntu) with Anaconda.

1.  **Install FFmpeg:**
    * **IMPORTANT:** Do not use the `snap` version. Install the standard version from `apt`:
    ```bash
    sudo apt-get update
    sudo apt-get install ffmpeg -y
    ```

2.  **Create Conda Environment:**
    ```bash
    conda create -n boson_hack python=3.10
    conda activate boson_hack
    ```

3.  **Install Python Libraries:**
    ```bash
    conda install pip
    pip install openai ffmpeg-python
    ```

4.  **Set API Key:**
    You must export your Boson AI API key as an environment variable.
    ```bash
    export BOSON_API_KEY="YOUR_API_KEY_HERE"
    ```

## How to Use

1.  **Place Your Video:** Add your video file (e.g., `input.mkv`) to the same directory as the script.

2.  **Configure `main.py`:**
    Open `main.py` and edit the `USER CONFIGURATION` section at the top:
    ```python
    # 1. The video file you want to use
    INPUT_VIDEO_PATH = "input.mkv"

    # 2. The style for the LLM to rewrite the text in
    LLM_STYLE_PROMPT = "sound like a magical girl"

    # 3. The base voice you want to use for cloning
    VOICE_TO_CLONE = "belinda"

    # 4. A list of emotions or tones to apply to that voice
    EMOTIONS_TO_TRY = {
        "happy": "sounds very happy and cheerful",
        "angry": "sounds angry and forceful",
        "whispering": "is whispering the entire time",
    }
    ```

3.  **Run the Script:**
    ```bash
    python main.py
    ```

4.  **Check Your Files:**
    The script will run through all the steps and generate a new audio file and a new video file for each style you defined (e.g., `final_video_belinda_happy.mp4`).
