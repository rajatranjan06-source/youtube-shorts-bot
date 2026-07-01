import os
import asyncio
import edge_tts
import requests # <--- This fixes the Gemini error!
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips
from google_auth_oauthlib.flow import InstalledAppFlow
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

# ==========================================
# CONFIGURATION
# ==========================================
import os
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "PASTE_YOUR_GEMINI_API_KEY_HERE")

def authenticate_youtube():
    print("\n--- Starting YouTube Login ---")
    scopes = ["https://www.googleapis.com/auth/youtube.upload"]
    creds = None
    if os.path.exists('token.json'):
        creds = Credentials.from_authorized_user_file('token.json', scopes)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            creds.refresh(Request())
        else:
            flow = InstalledAppFlow.from_client_secrets_file('client_secrets.json', scopes)
            creds = flow.run_local_server(port=0)
        with open('token.json', 'w') as token:
            token.write(creds.to_json())
    return build('youtube', 'v3', credentials=creds)

def get_trending_script():
    print("\n--- Researching Trending Topics ---")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={GEMINI_API_KEY}"
    headers = {'Content-Type': 'application/json'}
    
    research_prompt = """You are a viral YouTube Shorts strategist. 
    Pick a currently trending topic in technology or AI. 
    Write a 40-50 second engaging script (max 120 words).
    Return ONLY the script text, nothing else. Do not include sound effects or visual cues in the text."""
    
    data = {"contents": [{"parts":[{"text": research_prompt}]}]}
    
    try:
        response = requests.post(url, headers=headers, json=data, timeout=20)
        if response.status_code == 200:
            return response.json()['candidates'][0]['content']['parts'][0]['text'].strip()
        else:
            print("API Error. Using backup script...")
    except Exception as e:
        print(f"Failed to reach Gemini: {e}. Using backup script...")
        
    return "Artificial intelligence is evolving faster than ever. From new smartphones to smart homes, technology is changing our daily lives in ways we never imagined. Subscribe to stay updated on the latest tech trends!"

def generate_audio(text, filename):
    print("\nGenerating AI Voiceover...")
    async def create_tts():
        communicate = edge_tts.Communicate(text, "en-US-AndrewMultilingualNeural", rate="-5%", pitch="+0Hz")
        await communicate.save(filename)
    asyncio.run(create_tts())

def assemble_final_video(scene_folder, audio_path, output_path):
    print("\n--- Phase 4: Memory-Optimized Video Assembly ---")
    
    audio_clip = AudioFileClip(audio_path)
    total_duration = audio_clip.duration
    
    scene_files = sorted([f for f in os.listdir(scene_folder) if f.lower().endswith((".jpg", ".png", ".jpeg"))])
    
    if not scene_files:
        print(f"\nERROR: No images found in '{scene_folder}'.")
        print("Please download 5-6 high quality images and put them in the 'scenes' folder!")
        return False
        
    time_per_scene = total_duration / len(scene_files)
    clips = []
    
    print(f"Found {len(scene_files)} images. Applying cinematic animations...")
    
    for f in scene_files:
        clip = ImageClip(os.path.join(scene_folder, f)).with_duration(time_per_scene)
        clip = clip.resized(height=720) 
        clip = clip.resized(lambda t: 1 + 0.02 * t)
        clips.append(clip)
        
    final_video = concatenate_videoclips(clips, method="compose").with_audio(audio_clip)
    
    final_video.write_videofile(
        output_path, 
        fps=24, 
        codec="libx264", 
        audio_codec="aac",
        preset="ultrafast",
        bitrate="2000k"
    )
    print(f"SUCCESS! {output_path} is ready.")
    return True

def main():
    youtube = authenticate_youtube()
    
    # 1. Fetch the Trend
    trending_script = get_trending_script()
    print(f"\nScript Generated:\n{trending_script}\n")
    
    # 2. Generate Audio
    generate_audio(trending_script, "voiceover.mp3")
    
    # 3. Assemble Video
    success = assemble_final_video("scenes", "voiceover.mp3", "final_output.mp4")
    
    # 4. Upload to YouTube
    if success:
        print("\nUploading to YouTube...")
        body = {
            'snippet': {
                'title': 'The Future of AI is Here',
                'description': '#shorts #tech #ai #innovation', 
                'categoryId': '24' 
            },
            'status': {'privacyStatus': 'private'}
        }
        try:
            media = MediaFileUpload("final_output.mp4")
            res = youtube.videos().insert(part="snippet,status", body=body, media_body=media).execute()
            print(f"DONE! Uploaded ID: {res['id']}")
        except Exception as e:
            print(f"\nUPLOAD FAILED: You likely hit the YouTube API daily upload limit (6 videos/day).")
            print("Your video is saved as 'final_output.mp4'. Please upload it manually today, and try the bot again tomorrow!")

if __name__ == "__main__":
    main()