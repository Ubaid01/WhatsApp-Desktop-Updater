import os
import time
import msvcrt
import subprocess
import requests
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from datetime import datetime

# --- CONFIGURATION ---
# DOWNLOAD_DIR = os.path.join(os.environ['USERPROFILE'], "Downloads") # os.getcwd()
DOWNLOAD_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Downloads")
MS_STORE_LINK = "https://apps.microsoft.com/store/detail/whatsapp/9NKSQGP7F2NH" # Can provide any other link to MICROSOFT STORE also.

def version_tuple(v):
    return tuple(map(int, v.split("."))) if v else (0,)


def get_installed_version():
    try:
        cmd = 'Get-AppxPackage *WhatsApp* | Select-Object -ExpandProperty Version'
        output = subprocess.check_output(
            ["powershell", "-NoProfile", "-Command", cmd],
            stderr=subprocess.DEVNULL
        )
        v = output.decode().strip()
        return v if v else None
    except:
        return None


def is_new_version( latest ):
    v1 = version_tuple( get_installed_version() )
    v2 = version_tuple( latest )
    return v1 < v2 


def fetch_latest_bundle(retries=5):

    def parse_date(date_str):
        clean_date = date_str.split(' GMT')[0].strip()
        return datetime.strptime(clean_date, "%Y-%m-%d %H:%M:%S")

    chrome_options = Options()
    # Optional: Run without opening a window 
    chrome_options.add_argument("--headless=new")
    chrome_options.add_argument("--disable-gpu")
    chrome_options.add_argument("--no-sandbox")

    driver = webdriver.Chrome(options=chrome_options)

    try:
        for i in range(1, retries + 1):
            print(f"Attempt {i}/{retries}")

            try:
                driver.set_page_load_timeout(20)
                driver.get("https://store.rg-adguard.net/")
                print("[INFO] Waiting for resource to load properly...")

                url_box = driver.find_element(By.ID, "url")  # Ensure "URL (link)" is selected. HTML shows it's selected by default, but safe to keep.
                url_box.clear()
                url_box.send_keys(MS_STORE_LINK)

                driver.find_element(By.XPATH, "//input[@type='button']").click()
                # Wait for the table to generate (AJAX)
                time.sleep(20) 

                rows = driver.find_elements(By.XPATH, "//table//tr")

                candidates = []

                for row in rows:
                    cols = row.find_elements(By.TAG_NAME, "td")
                    if len(cols) < 2:
                        continue

                    link = cols[0].find_element(By.TAG_NAME, "a")
                    filename = link.text.strip()

                    if filename.endswith(".msixbundle"):
                        candidates.append({
                            "name": filename,
                            "url": link.get_attribute("href"),
                            "date": parse_date(cols[1].text.strip())
                        })

                if candidates:
                    return sorted(candidates, key=lambda x: x["date"], reverse=True)

            except Exception as e:
                print("[ERROR]", e)

            # reset state before retry
            driver.delete_all_cookies()
        return []

    finally:
        driver.quit()


def install_dependencies():
    def check_winget():
        try:
            subprocess.run(["winget", "--version"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except:
            return False
    
    if not check_winget():
        print("[ERROR] winget is not installed or not working.")
        print("Please install from here:")
        print("https://github.com/microsoft/winget-cli/releases/download/v1.28.240/Microsoft.DesktopAppInstaller_8wekyb3d8bbwe.msixbundle")
        exit(1)
    
    print("[INFO] Checking WindowsAppRuntime...")

    try:
        result = subprocess.run(
            ['powershell', '-Command', 'Get-AppxPackage *WindowsAppRuntime.1.6*'],
            capture_output=True,
            text=True,
            check=False
        )

        if result.stdout.strip():
            print("[INFO] WindowsAppRuntime.1.6 already installed.")
            return True

        print("[INFO] Installing WindowsAppRuntime (this may take a few minutes)...")

        install_result = subprocess.run(
            ['winget', 'install', '--id', 'Microsoft.WindowsAppRuntime.1.6', '--accept-package-agreements', '--accept-source-agreements']
        )

        if install_result.returncode == 0:
            print("[SUCCESS] Installation successful.")
            return True
        else:
            print("[ERROR] Installation failed.", install_result.stderr)
            return False

    except Exception as e:
        print(f"Error occurred: {e}")
        return False
    
def install_package(file_path):
    if not install_dependencies():
        return

    print(f"[INFO] Installing: {file_path}")
    ps_command = (
        "Get-Process *WhatsApp* -ErrorAction SilentlyContinue | Stop-Process -Force; "
        f"Add-AppxPackage -Path '{file_path}'"
    )

    result = subprocess.run(
        ["powershell", "-ExecutionPolicy", "Bypass", "-Command", ps_command],
        capture_output=True,
        text=True
    )

    if result.returncode == 0:
        print("[SUCCESS] Installation successful.")
    else:
        print("[ERROR] Installation failed:", result.stderr)


def download_file(url, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)

    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/120.0.0.0'}
    r = requests.get(url, stream=True,headers=headers)
    if r.status_code != 200:
        print(f"[ERROR] Download link expired or invalid. Status: {r.status_code}")
        return

    total = int(r.headers.get("content-length", 0))
    start_time = time.time() 
    last_report_time = start_time
    downloaded = 0

    with open(path, "wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)
            downloaded += len(chunk)
            current_time = time.time()
            if current_time - last_report_time >= 15:
                percent = (downloaded / total) * 100 if total else 0
                print(f"Downloaded {percent:.2f}%", end="\r")
                last_report_time = current_time

    print("\n[SUCCESS] Download complete.")


def main():
    bundles = fetch_latest_bundle(3)
    if not bundles:
        print("[ERROR] No MSIX bundle found.")
        return

    latest = bundles[0]
    print(f"Latest version found: {latest['name'].rsplit('.', 1)[0]}")
    try:
        latest_version = latest["name"].split("_")[1]
    except:
        latest_version = None

    if not is_new_version(latest_version):
        print("[INFO] WhatsApp already up to date.")
        return

    file_path = os.path.join(DOWNLOAD_DIR, latest["name"])
    if os.path.exists(file_path):
        print(f"[INFO] File already exists in {file_path}. Installing...")
        install_package(file_path)
        return

    print("[INFO] Downloading latest version...")
    download_file(latest["url"], file_path)
    install_package(file_path)

if __name__ == "__main__":
    main()
    print("\nPress any key to exit...")
    msvcrt.getch()