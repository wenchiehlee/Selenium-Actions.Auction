#!/usr/bin/python
# -*- coding: UTF-8 -*-
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
import chromedriver_autoinstaller

import time
import os
import shutil
import tempfile

# The following 3 lines are for ubuntu only. If windows, please comments then to work well..
from pyvirtualdisplay import Display
display = Display(visible=0, size=(800, 800))  
display.start()

chromedriver_autoinstaller.install()

repoDir = os.path.abspath(".")
downloadDir = tempfile.mkdtemp(prefix="twse_auction_")

preferences = {
    "download.default_directory": downloadDir,
    "download.prompt_for_download": False,
    "directory_upgrade": True,
    "safebrowsing.enabled": True
}
chrome_options = webdriver.ChromeOptions()
chrome_options.add_experimental_option("prefs", preferences)
chrome_options.add_experimental_option('excludeSwitches', ['enable-logging'])
chrome_options.add_argument("--window-size=1200,1200")
chrome_options.add_argument("--disable-gpu")
chrome_options.add_argument("--ignore-certificate-errors")
chrome_options.add_argument("--no-sandbox")

driver = webdriver.Chrome(options=chrome_options)
try:
    try:
        driver.execute_cdp_cmd("Page.setDownloadBehavior", {
            "behavior": "allow",
            "downloadPath": downloadDir
        })
    except Exception as e:
        print(f"CDP setDownloadBehavior warning: {e}")

    def wait_for_download(target_dir, timeout=45):
        start = time.time()
        while time.time() - start < timeout:
            time.sleep(1)
            entries = os.listdir(target_dir)
            in_progress = [f for f in entries if f.endswith(('.crdownload', '.tmp', '.part'))]
            ready = [
                f for f in entries
                if f.lower().endswith('.csv')
                and not f.endswith(('.crdownload', '.tmp', '.part'))
                and os.path.getsize(os.path.join(target_dir, f)) > 0
            ]
            if ready and not in_progress:
                return ready[0]
        return None

    driver.get('https://www.twse.com.tw/zh/announcement/auction.html')
    element = WebDriverWait(driver, 20).until(
        EC.element_to_be_clickable((By.CLASS_NAME, "csv"))
    )
    time.sleep(2)

    DownloadedFilename = None
    for attempt in range(1, 3):
        driver.execute_script("arguments[0].scrollIntoView({block: 'center'});", element)
        time.sleep(1)
        driver.execute_script("arguments[0].click();", element)
        DownloadedFilename = wait_for_download(downloadDir, timeout=30)
        if DownloadedFilename:
            break
        print(f"Attempt {attempt}: CSV download timed out, retrying...")
        time.sleep(2)

    if not DownloadedFilename:
        raise RuntimeError(
            f"Failed to download TWSE auction CSV into isolated directory {downloadDir}"
        )

    downloaded_path = os.path.join(downloadDir, DownloadedFilename)
    dest_path = os.path.join(repoDir, "auction.csv")
    print(f"DownloadedFilename: {DownloadedFilename}")
    shutil.copy(downloaded_path, dest_path)
    print(f"File '{DownloadedFilename}' copied to 'auction.csv'.")
    print("Download completed...", dest_path)
finally:
    driver.quit()
    display.stop()
    shutil.rmtree(downloadDir, ignore_errors=True)
