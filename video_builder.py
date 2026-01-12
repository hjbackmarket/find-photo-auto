import tkinter as tk
from tkinter import scrolledtext
import subprocess
import glob
import os
import threading
import urllib.request
import re
import time
import random
from concurrent.futures import ThreadPoolExecutor

# --- CONFIGURATION ---
FIXED_PROJECT_PATH = r"C:\Users\ASUS\Desktop\folder-example"
DEFAULT_STYLE = "FontName=Arial,FontSize=20,PrimaryColour=&H00FFFF,OutlineColour=&H000000,BorderStyle=3,Outline=2,Shadow=0,MarginV=30,Alignment=2"

# --- SMART SEARCH (MATCHES FORMAT) ---
def run_bing_search_smart(base_query, format_type, limit, output_dir, log_func):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
    }
    
    # 1. ADJUST QUERY BASED ON FORMAT
    if format_type == "youtube":
        # Force Wide/Landscape images
        final_query = f"{base_query} desktop wallpaper 4k landscape"
    else:
        # Force Tall/Vertical images for TikTok
        final_query = f"{base_query} iphone wallpaper aesthetic portrait vertical"

    query_encoded = urllib.parse.quote(final_query)
    # Request more images than needed (limit + 15) to ensure we get enough
    url = f"https://www.bing.com/images/async?q={query_encoded}&first=0&count={limit+15}&adlt=off"
    
    try:
        # Get HTML
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=10) as response:
            html = response.read().decode('utf-8')
            
        # Regex to find images
        pattern = r'murl&quot;:&quot;(.*?)&quot;'
        links = re.findall(pattern, html)
        
        if not links:
            log_func(f"   ⚠ No images found for: {final_query}")
            return

        # Download Loop
        count = 0
        for link in links:
            if count >= limit: break
            
            try:
                img_url = link
                ext = 'jpg'
                if ".png" in img_url: ext = 'png'
                filename = f"bing_{format_type}_{int(time.time())}_{random.randint(1000,9999)}.{ext}"
                filepath = os.path.join(output_dir, filename)
                
                # Download
                req_img = urllib.request.Request(img_url, headers=headers)
                with urllib.request.urlopen(req_img, timeout=4) as r, open(filepath, 'wb') as f:
                    f.write(r.read())
                
                count += 1
                
            except Exception:
                continue 

        log_func(f"     ✔ Downloaded {count} {format_type.upper()} images.")

    except Exception as e:
        log_func(f"   ❌ Network Error: {e}")

# --- APP UI ---
class VideoBuilderApp:
    def __init__(self, root):
        self.root = root
        self.root.title("AI Video Builder (Pro Format 30x)")
        self.root.geometry("750x650")

        tk.Label(root, text="AI Video Automation (Pro 30x)", font=("Segoe UI", 16, "bold"), fg="#6c5ce7").pack(pady=(20, 5))
        tk.Label(root, text=f"Target: {FIXED_PROJECT_PATH}", font=("Consolas", 10), fg="blue").pack(pady=5)

        self.btn_download = tk.Button(root, text="1. DOWNLOAD 30 IMAGES (SMART FORMAT)", bg="#0984e3", fg="white", font=("Segoe UI", 11, "bold"), command=self.start_download)
        self.btn_download.pack(fill="x", padx=40, pady=(20, 5))

        self.btn_run = tk.Button(root, text="2. START VIDEO PROCESSING", bg="#00b894", fg="white", font=("Segoe UI", 11, "bold"), command=self.start_build)
        self.btn_run.pack(fill="x", padx=40, pady=(5, 20))

        tk.Label(root, text="System Log:", font=("Segoe UI", 10)).pack(anchor="w", padx=20)
        self.log_area = scrolledtext.ScrolledText(root, height=18, state='disabled', font=("Consolas", 9), bg="#1e1e1e", fg="#d4d4d4")
        self.log_area.pack(fill="both", expand=True, padx=20, pady=(0, 20))

    def log(self, msg):
        self.log_area.config(state='normal')
        self.log_area.insert(tk.END, f"{msg}\n")
        self.log_area.see(tk.END)
        self.log_area.config(state='disabled')

    # --- THREAD MANAGEMENT ---
    def start_download(self):
        self.btn_download.config(state="disabled", text="Downloading 30 Images per folder...")
        threading.Thread(target=self.run_download_fast, daemon=True).start()

    def start_build(self):
        self.btn_run.config(state="disabled", text="Rendering Videos...")
        threading.Thread(target=self.run_build, daemon=True).start()

    # --- FAST DOWNLOAD LOGIC ---
    def run_download_fast(self):
        root_path = FIXED_PROJECT_PATH
        if not os.path.exists(root_path):
             self.log("❌ Target folder not found.")
             self.reset_ui()
             return

        topics = [f for f in os.listdir(root_path) if os.path.isdir(os.path.join(root_path, f))]
        self.log(f"--- Processing {len(topics)} Topics (Target: 30 Images) ---")

        # THREAD POOL: Downloads multiple folders at once
        with ThreadPoolExecutor(max_workers=4) as executor:
            for topic in topics:
                topic_path = os.path.join(root_path, topic)
                
                # TARGET: 30 IMAGES
                executor.submit(self.process_folder_task, topic, topic_path, "image youtube", 30)
                executor.submit(self.process_folder_task, topic, topic_path, "image tiktok", 30)

        self.log("--- ALL DOWNLOADS FINISHED ---")
        self.reset_ui()

    def process_folder_task(self, topic, path, sub, needed):
        target = os.path.join(path, sub)
        os.makedirs(target, exist_ok=True)
        
        # Check existing
        existing = glob.glob(os.path.join(target, "*.*"))
        count_exist = len([f for f in existing if f.endswith(('.jpg', '.png', '.jpeg'))])
        
        if count_exist >= needed: 
            self.log(f"   ✔ {topic}/{sub}: Full ({count_exist})")
            return

        missing = needed - count_exist
        self.log(f"   ⬇ {topic}: Getting {missing} images for {sub}...")
        
        # Determine format type
        format_type = "youtube" if "youtube" in sub else "tiktok"
        
        # Run Smart Search
        run_bing_search_smart(topic, format_type, missing + 5, target, self.log)

    def reset_ui(self):
        self.root.after(0, lambda: self.btn_download.config(state="normal", text="1. DOWNLOAD 30 IMAGES (SMART FORMAT)"))
        self.root.after(0, lambda: self.btn_run.config(state="normal", text="2. START VIDEO PROCESSING"))

    # --- BUILD LOGIC ---
    def run_build(self):
        root_path = FIXED_PROJECT_PATH
        topics = [f for f in os.listdir(root_path) if os.path.isdir(os.path.join(root_path, f))]
        
        for topic in topics:
            path = os.path.join(root_path, topic)
            voice = os.path.join(path, "output", "voice final", "voice.wav")
            
            if not os.path.exists(voice):
                self.log(f"⚠ Skipping {topic}: No voice.wav found")
                continue

            out_dir = os.path.join(path, "output", "video final")
            os.makedirs(out_dir, exist_ok=True)

            self.build(path, "youtube", 1920, 1080, voice, out_dir)
            self.build(path, "tiktok", 1080, 1920, voice, out_dir)

        self.log("--- VIDEOS DONE ---")
        self.reset_ui()

    def build(self, path, platform, w, h, voice, out_dir):
        img_dir = os.path.join(path, "image youtube" if platform == "youtube" else "image tiktok")
        images = sorted(glob.glob(os.path.join(img_dir, "*.jpg")) + glob.glob(os.path.join(img_dir, "*.png")))
        
        if len(images) < 5: return

        self.log(f"▶ Building {platform}: {os.path.basename(path)}")
        
        inputs = []
        for img in images: inputs.extend(["-loop", "1", "-t", "3", "-i", img])
        inputs.extend(["-i", voice])
        
        fc = ""
        for i in range(len(images)):
            fc += f"[{i}:v]scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},setsar=1[v{i}];"
        
        curr = "[v0]"
        for i in range(1, len(images)):
            fc += f"{curr}[v{i}]xfade=transition=circleopen:duration=0.5:offset={(3-0.5)*i}[v0{i}];"
            curr = f"[v0{i}]"

        sub = os.path.join(path, "output", "voice final", "subs.vtt").replace("\\", "/").replace(":", "\\:")
        sub_filter = f"subtitles='{sub}':force_style='{DEFAULT_STYLE}'" if os.path.exists(sub.replace("\\:",":")) else "null"
        
        # Ultrafast rendering
        cmd = ["ffmpeg", "-y", *inputs, "-filter_complex", f"{fc}{curr}{sub_filter}[vfinal]", 
               "-map", "[vfinal]", "-map", f"{len(images)}:a", 
               "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-shortest", 
               os.path.join(out_dir, f"{platform}_{os.path.basename(path)}.mp4")]
        
        try:
            si = subprocess.STARTUPINFO()
            si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
            subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, startupinfo=si)
            self.log(f"  ✔ Success: {platform}")
        except: self.log(f"  ❌ Failed: {platform}")

if __name__ == "__main__":
    root = tk.Tk()
    app = VideoBuilderApp(root)
    root.mainloop()