import csv
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException, NoSuchElementException
import time

service = Service(r'C:\chromedriver-win64\chromedriver.exe')
driver = webdriver.Chrome(service=service)

result = []  # Use result as your list

i = 1
while i > 0:
    parent_link = f'https://www.mobygames.com/game/include_dlc:true/include_nsfw:false/released_only:true/sort:moby_score/page:{i}/'
    driver.get(parent_link)
    time.sleep(3)

    try:
        table = driver.find_element(By.CLASS_NAME, 'table-hover')
        rows = table.find_elements(By.TAG_NAME, 'tr')

        for row in rows:
            link = row.find_element(By.CLASS_NAME, 'me-1')
            if link:
                href = link.get_attribute('href')
                driver.get(href)
                time.sleep(3)

                try:
                    moby_score_elem = WebDriverWait(driver, 10).until(
                        EC.presence_of_element_located((By.CSS_SELECTOR, ".info-score .mobyscore"))
                    )
                    moby_score = moby_score_elem.text.strip()
                except TimeoutException:
                    moby_score = ''

                try:
                    critics_elem = driver.find_element(By.CSS_SELECTOR, ".info-score dl.metadata dd:nth-of-type(2)")
                    critics_rating = critics_elem.text.strip()
                except NoSuchElementException:
                    critics_rating = ''

                try:
                    players_elem = driver.find_element(By.CSS_SELECTOR, ".info-score dd span.stars")
                    players_rating = players_elem.get_attribute("data-tooltip") or ''
                except NoSuchElementException:
                    players_rating = ''

                try:
                    genres = driver.find_elements(By.CSS_SELECTOR, ".info-genres dl.metadata dd a")
                    genre_list = [g.text.strip() for g in genres]
                    genres_text = ", ".join(genre_list)
                except NoSuchElementException:
                    genres_text = ''

                try:
                    official_site = driver.find_element(By.CSS_SELECTOR, ".info-specs a.link-external[rel='nofollow']")
                    official_site_url = official_site.get_attribute("href") or ''
                except NoSuchElementException:
                    official_site_url = ''

                try:
                    store_offer = driver.find_element(By.ID, "store-offers-top")
                    store_offer_text = store_offer.text.strip()
                    store_offer_link = store_offer.get_attribute("href") or ''
                except NoSuchElementException:
                    store_offer_text = ''
                    store_offer_link = ''

                data = {
                    "Moby Score": moby_score,
                    "Critics Rating": critics_rating,
                    "Players Rating": players_rating,
                    "Genres": genres_text,
                    "Store Offer Text": store_offer_text,
                }
                result.append(data)

                driver.back()
                time.sleep(2)

    except Exception as e:
        print("Table or link not found or no more pages.", e)
        break

    i += 1

driver.quit()

# Write all collected data to CSV once at the end
csv_file = 'gamesdata.csv'
if result:
    with open(csv_file, mode='w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=result[0].keys())
        writer.writeheader()
        writer.writerows(result)
    print(f'Saved {len(result)} entries to {csv_file}')
else:
    print("No data collected to save.")
