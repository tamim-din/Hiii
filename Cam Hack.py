import os
import requests
from flask import Flask, render_template_string
from concurrent.futures import ThreadPoolExecutor

app = Flask(__name__)

print("\n" + "="*55)
print("      TAMIM MONITOR - SMART FILTER MODE (V3)")
print("="*55)

input_file = input("[?] Enter your source IP file (e.g., ips.txt): ").strip()
output_file = "CAM2.txt"

COMMON_PATHS = ["/image", "/nphMotionJpeg?Resolution=640x480", "/snapshot.cgi", "/video.mjpg"]

def check_camera(ip):
    """ক্যামেরাটি অনলাইন এবং আনলকড কি না তা চেক করে"""
    if not ip.startswith('http'):
        ip = 'http://' + ip
    ip = ip.rstrip('/')
    
    print(f"[*] Checking: {ip}...", end="\r")
    
    for path in COMMON_PATHS:
        try:
            test_url = ip + path
            # অথেন্টিকেশন বা পাসওয়ার্ড চাইলে ৪০১ বা ৪MD৩ এরর দিবে, যা আমরা বাদ দিব
            r = requests.get(test_url, timeout=3, stream=True)
            if r.status_code == 200:
                # যদি কন্টেন্ট টাইপ ইমেজ বা ভিডিও হয়, তবেই এটি আসল ক্যামেরা
                if "image" in r.headers.get('Content-Type', '').lower() or "multipart" in r.headers.get('Content-Type', '').lower():
                    return test_url
        except:
            continue
    return None

def start_filtering():
    if not os.path.exists(input_file):
        print("[!] Source file not found!")
        return []

    with open(input_file, "r") as f:
        ips = [line.strip() for line in f if line.strip()]

    print(f"[*] Filtering {len(ips)} IPs. Please wait...")
    valid_urls = []
    
    # দ্রুত চেক করার জন্য মাল্টি-থ্রেডিং ব্যবহার করা হয়েছে
    with ThreadPoolExecutor(max_workers=10) as executor:
        results = list(executor.map(check_camera, ips))
        valid_urls = [r for r in results if r is not None]

    # নতুন CAM2.txt ফাইল তৈরি
    with open(output_file, "w") as f:
        for url in valid_urls:
            f.write(url + "\n")
    
    print(f"\n[+] Filtering Complete! {len(valid_urls)} working cameras saved to {output_file}")
    return valid_urls

# ফিল্টারিং শুরু
active_ips = start_filtering()

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <style>
        body { background: #000; color: #00ff41; font-family: monospace; text-align: center; margin: 0; }
        .grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 10px; padding: 20px; }
        .cam-box { border: 1px solid #1a1a1a; height: 220px; position: relative; overflow: hidden; background: #050505; }
        img { width: 140%; height: 140%; margin-left: -20%; margin-top: -10%; object-fit: cover; }
        .tag { position: absolute; top: 5px; left: 5px; background: red; color: white; padding: 2px 6px; font-size: 10px; z-index: 10; }
    </style>
</head>
<body>
    <h2 style="padding:15px; border-bottom:1px solid #111;">● DARKNET MONITOR - CLEAN FEED (CAM2)</h2>
    <div class="grid">
        {% for url in urls %}
        <div class="cam-box">
            <div class="tag">LIVE</div>
            <img src="{{ url }}" loading="lazy">
        </div>
        {% endfor %}
    </div>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE, urls=active_ips)

if __name__ == "__main__":
    if active_ips:
        print(f"[*] Dashboard Link: http://127.0.0.1:5000")
        app.run(host='0.0.0.0', port=5000)
    else:
        print("[!] No active/unlocked cameras found to display.")
