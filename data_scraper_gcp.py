import csv
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
from webdriver_manager.chrome import ChromeDriverManager
from google.cloud import storage

# --- Google Cloud Storage Configuration ---
# IMPORTANT: Replace 'YOUR_BUCKET_NAME' with the name of your GCS bucket.
GCS_BUCKET_NAME = 'python_data_scraping'
GCS_DESTINATION_FILE = 'gamesdata.csv'

# --- Selenium Setup for a Headless Cloud Environment ---
chrome_options = Options()
chrome_options.add_argument("--headless")
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
# Add a custom User-Agent to make the script look more like a regular browser
chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/100.0.4896.127 Safari/537.36")

service = Service(ChromeDriverManager().install())
driver = webdriver.Chrome(service=service, options=chrome_options)

# --- Web Scraping Logic (WITH EXPLICIT WAITS) ---
result = []

i = 1
# Set a limit for testing, e.g., i <= 5, to avoid scraping thousands of pages
while i <= 5: 
    parent_link = f'https://www.mobygames.com/game/include_dlc:true/include_nsfw:false/released_only:true/sort:moby_score/page:{i}/'
    print(f"--- Attempting to scrape page {i}: {parent_link} ---")
    driver.get(parent_link)

    try:
        # **CRITICAL FIX: Use Explicit Wait for the table to load**
        wait = WebDriverWait(driver, 20) # Wait up to 20 seconds
        table = wait.until(
            EC.presence_of_element_located((By.CLASS_NAME, 'table-hover'))
        )
        
        # Get rows from the now-loaded table
        rows = table.find_elements(By.TAG_NAME, 'tr')

        # Check for rows (excluding the header)
        if len(rows) <= 1:
            print("Reached last page or table is empty.")
            break

        for row in rows:
            try:
                link = row.find_element(By.CLASS_NAME, 'me-1')
                if link:
                    href = link.get_attribute('href')
                    print(f"Navigating to game URL: {href}")
                    driver.get(href)
                    
                    # **CRITICAL FIX: Wait for a reliable element on the inner game page**
                    # The Moby Score element is a good anchor to wait for.
                    game_wait = WebDriverWait(driver, 15)
                    moby_score_elem = game_wait.until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".info-score .mobyscore"))
                    )
                    moby_score = moby_score_elem.text.strip()
                    
                    # All subsequent searches will now likely succeed because the page is loaded.
                    
                    try:
                        critics_elem = driver.find_element(By.CSS_SELECTOR, ".info-score dl.metadata dd:nth-of-type(2)")
                        critics_rating = critics_elem.text.strip()
                    except NoSuchElementException:
                        critics_rating = 'N/A'

                    try:
                        players_elem = driver.find_element(By.CSS_SELECTOR, ".info-score dd span.stars")
                        players_rating = players_elem.get_attribute("data-tooltip") or 'N/A'
                    except NoSuchElementException:
                        players_rating = 'N/A'

                    try:
                        genres = driver.find_elements(By.CSS_SELECTOR, ".info-genres dl.metadata dd a")
                        genre_list = [g.text.strip() for g in genres]
                        genres_text = ", ".join(genre_list)
                    except NoSuchElementException:
                        genres_text = 'N/A'

                    try:
                        links = driver.find_elements(By.CSS_SELECTOR, ".info-specs a.link-external")
                        official_site_url = 'N/A'
                        for l in links:
                            if "official site" in l.get_attribute("title").lower():
                                official_site_url = l.get_attribute("href")
                                break
                    except NoSuchElementException:
                        official_site_url = 'N/A'
                    
                    try:
                        store_offer = driver.find_element(By.ID, "store-offers-top")
                        store_offer_text = store_offer.text.strip()
                    except NoSuchElementException:
                        store_offer_text = 'N/A'

                    data = {
                        "Moby Score": moby_score,
                        "Critics Rating": critics_rating,
                        "Players Rating": players_rating,
                        "Genres": genres_text,
                        "Official Site": official_site_url,
                        "Store Offer Text": store_offer_text
                    }
                    result.append(data)

                    print(f"Scraped data for game: {data['Moby Score']}, {data['Critics Rating']}")
                    driver.back()
                    # A small pause for navigation stability, now that we use waits for loading
                    time.sleep(1) 
            
            except TimeoutException:
                 print(f"Error: Timed out waiting for element on URL: {href}")
                 driver.back() # Go back to the list page
                 time.sleep(1)

            except NoSuchElementException:
                # This handles the empty header row in the table
                continue

    except Exception as e:
        print("An error occurred or the main page table was not found (possible anti-bot block or page change). Stopping.")
        print(f"Error details: {e}")
        break

    i += 1

driver.quit()

# --- Saving data locally and uploading to Google Cloud Storage ---
csv_file_path = 'gamesdata.csv'

if result:
    print(f"Scraping complete. Collected {len(result)} entries.")
    
    # 1. Write the scraped data to a local CSV file
    with open(csv_file_path, mode='w', newline='', encoding='utf-8') as f:
        fieldnames = result[0].keys()
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(result)
    print(f'Saved {len(result)} entries to local file: {csv_file_path}')

    # 2. Upload the local CSV file to Google Cloud Storage
    try:
        print(f"Attempting to upload {csv_file_path} to GCS bucket '{GCS_BUCKET_NAME}'...")
        client = storage.Client()
        bucket = client.bucket(GCS_BUCKET_NAME)
        blob = bucket.blob(GCS_DESTINATION_FILE)

        blob.upload_from_filename(csv_file_path)
        print(f"Successfully uploaded file to GCS: gs://{GCS_BUCKET_NAME}/{GCS_DESTINATION_FILE}")

    except Exception as e:
        print(f"Failed to upload file to GCS. Please check your bucket name and authentication.")
        print(f"Error details: {e}")

else:
    print("No data collected to save.")
