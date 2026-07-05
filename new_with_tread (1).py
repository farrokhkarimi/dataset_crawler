import os
import time
import requests
import threading
from PIL import Image
from io import BytesIO
from selenium import webdriver
from selenium.webdriver.chrome.service import Service ##hand bt py & ch
from webdriver_manager.chrome import ChromeDriverManager ##updating the chromedriver (chrom controler)
from selenium.webdriver.common.by import By ## to find the things needed in site. like load botton.

# Thread-safe print lock
# printing could be in a same time. so first thread to reach at 
# any moment will lock and the othear thread cannot use it till the first one is over.
print_lock = threading.Lock()

def log(message):
    #lock order
    with print_lock:
        print(message)

# Center crop to 1:1 Square
def make_square_and_save(img_bytes, output_path):
    #img_bytes is stream. by saves the pic on ram and then Image.open reads it and
    #makes it an obj
    image = Image.open(BytesIO(img_bytes))
    #if pic is Grayscale makes it the same like others.
    if image.mode != 'RGB':
        image = image.convert('RGB')
    width, height = image.size
    min_dimension = min(width, height)
    left = (width - min_dimension) / 2
    top = (height - min_dimension) / 2
    right = (width + min_dimension) / 2
    bottom = (height + min_dimension) / 2
    cropped_image = image.crop((left, top, right, bottom))
    #quality=95 wants to make sure pic is still ba kayfiat=)
    cropped_image.save(output_path, "JPEG", quality=95)

# Setup Folders
main_folder = "Dataset"
fire_folder = os.path.join(main_folder, "Fire")
smoke_folder = os.path.join(main_folder, "Smoke")
for folder in [fire_folder, smoke_folder]:
    if not os.path.exists(folder):
        os.makedirs(folder)

# Shared URL deduplication tracking
#set is a list that dose not let tekrari in it
downloaded_urls = set()
url_lock = threading.Lock()

# --- THREAD 1: FIRE SCRAPER FUNCTION ---
def scrape_fire_worker(target_count, keywords, driver_path):
    log(">>> Thread 1: Fire Scraper started.")
    #برای اینکه یه محیط جدا واسه این رباته بسازیم که با مروگر خودم قاتی نشه
    options = webdriver.ChromeOptions()
    fire_saved_count = 0
    
    for keyword in keywords:
        if fire_saved_count >= target_count:
            break
            
        search_url = f"https://unsplash.com/s/photos/{keyword.replace(' ', '-')}"
        log(f"[Fire Thread] Opening keyword: '{keyword}'")
        
        # استفاده از مسیر آماده شده به جای دانلود مجدد
        driver = webdriver.Chrome(service=Service(driver_path), options=options)
        
        try:
            #opens chrome
            driver.get(search_url)
            time.sleep(5)
            
            while fire_saved_count < target_count:
                images = driver.find_elements(By.TAG_NAME, "img")
                # initial_count = fire_saved_count
                
                for img in images:
                    if fire_saved_count >= target_count:
                        break
                    try:
                        image_url = img.get_attribute("src")
                        if not image_url or "images.unsplash.com" not in image_url or "profile-" in image_url:
                            continue
                        
                        base_url = image_url.split("?")[0]
                        with url_lock:
                            if base_url in downloaded_urls:
                                continue
                            downloaded_urls.add(base_url)
                        
                        fire_saved_count += 1
                        file_path = os.path.join(fire_folder, f"fire_{fire_saved_count}.jpg")
                        
                        img_data = requests.get(image_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10).content
                        make_square_and_save(img_data, file_path)
                        log(f"[Fire Thread: {fire_saved_count}/{target_count}] Processed -> fire_{fire_saved_count}.jpg")
                    except Exception:
                        continue
                
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(4)
                try:
                    load_more_button = driver.find_element(By.XPATH, "//button[contains(text(), 'Load more')]")
                    if load_more_button.is_displayed():
                        driver.execute_script("arguments[0].click();", load_more_button)
                        time.sleep(3)
                except Exception:
                    pass
                    
                # if fire_saved_count == initial_count:
                #     # If no new images were found after scrolling, move to the next keyword
                #     break
        finally:
            driver.quit()
            
    log("<<< Thread 1: Fire Scraper finished.")

# --- THREAD 2: SMOKE SCRAPER FUNCTION ---
def scrape_smoke_worker(target_count, keywords, driver_path):
    log(">>> Thread 2: Smoke Scraper started.")
    options = webdriver.ChromeOptions()
    smoke_saved_count = 0
    
    for keyword in keywords:
        if smoke_saved_count >= target_count:
            break
            
        search_url = f"https://unsplash.com/s/photos/{keyword.replace(' ', '-')}"
        log(f"[Smoke Thread] Opening keyword: '{keyword}'")
        
        # استفاده از مسیر آماده شده به جای دانلود مجدد
        driver = webdriver.Chrome(service=Service(driver_path), options=options)
        
        try:
            driver.get(search_url)
            time.sleep(5)
            
            while smoke_saved_count < target_count:
                images = driver.find_elements(By.TAG_NAME, "img")
                initial_count = smoke_saved_count
                
                for img in images:
                    if smoke_saved_count >= target_count:
                        break
                    try:
                        image_url = img.get_attribute("src")
                        if not image_url or "images.unsplash.com" not in image_url or "profile-" in image_url:
                            continue
                        
                        base_url = image_url.split("?")[0]
                        with url_lock:
                            if base_url in downloaded_urls:
                                continue
                            downloaded_urls.add(base_url)
                        
                        smoke_saved_count += 1
                        file_path = os.path.join(smoke_folder, f"smoke_{smoke_saved_count}.jpg")
                        
                        img_data = requests.get(image_url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10).content
                        make_square_and_save(img_data, file_path)
                        log(f"[Smoke Thread: {smoke_saved_count}/{target_count}] Processed -> smoke_{smoke_saved_count}.jpg")
                    except Exception:
                        continue
                
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                time.sleep(4)
                try:
                    load_more_button = driver.find_element(By.XPATH, "//button[contains(text(), 'Load more')]")
                    if load_more_button.is_displayed():
                        driver.execute_script("arguments[0].click();", load_more_button)
                        time.sleep(3)
                except Exception:
                    pass
                    
                if smoke_saved_count == initial_count:
                    break
        finally:
            driver.quit()
            
    log("<<< Thread 2: Smoke Scraper finished.")

# --- MAIN EXECUTION BLOCK ---
if __name__ == "__main__":
    FIRE_TARGET = 100
    SMOKE_TARGET = 1
    
    # 10 Targeted keywords for FIRE (gives much better dataset variety for Computer Vision)
    fire_keywords_list = [
        "fire", 
        "fireworks", 
        "house fire", 
        "forest fire", 
        "campfire",
        "bonfire", 
        "flame", 
        "wildfire", 
        "burning"
    ]
    
    # 10 Targeted keywords for SMOKE
    smoke_keywords_list = [
        "smoke", 
        "fire smoke", 
        "industrial smoke", 
        "smoke texture", 
        "volcano smoke", 
        "chimney smoke", 
        "foggy smoke"
    ]
    
    # ۱. مدیریت و دانلود درایور یک‌بار پیش از اجرای تردها برای جلوگیری از تداخل قفل فایل
    log("Checking and updating ChromeDriver...")
    shared_driver_path = ChromeDriverManager().install()
    
    # ۲. پاس دادن مسیر درایور (shared_driver_path) به عنوان آرگومان سوم به تردها
    t1 = threading.Thread(target=scrape_fire_worker, args=(FIRE_TARGET, fire_keywords_list, shared_driver_path))
    t2 = threading.Thread(target=scrape_smoke_worker, args=(SMOKE_TARGET, smoke_keywords_list, shared_driver_path))
    
    log("Launching 2 Concurrent Threads...")
    t1.start()
    t2.start()
    
    t1.join()
    t2.join()
    print("\n[SUCCESS] 2-Thread pipeline complete!")