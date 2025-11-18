import time
import os
import csv
import glob
from tqdm import tqdm
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from bs4 import BeautifulSoup
from selenium.common.exceptions import TimeoutException

DOWNLOAD_DIR = r"C:\rsl_downloads"
METADATA_CSV_FILE = "rsl_posters_metadata_full.csv"

#кол-во страниц на каждом фильтре
#у рсл макс 100 страниц отображается, потому можно разбить на несколько урлов с фильтрами
PAGE_COUNTS = [100, 59, 100, 45]
BASE_URLS = [
    "https://search.rsl.ru/ru/search#yf=1900&yt=1911&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.64&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.65&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.68&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.68%7C%D0%A9156.683&digitalAvail=digitized&digitalAvail=accessFree&col=izo",
    "https://search.rsl.ru/ru/search#yf=1912&yt=1919&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.64&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.65&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.68&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.68%7C%D0%A9156.683&digitalAvail=digitized&digitalAvail=accessFree&col=izo",
    "https://search.rsl.ru/ru/search#yf=1920&yt=1929&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.64&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.65&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.68&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.68%7C%D0%A9156.683&digitalAvail=digitized&digitalAvail=accessFree&col=izo",
    "https://search.rsl.ru/ru/search#yf=1930&yt=1950&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.64&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.65&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.68&t=%D0%A9%7C%D0%A915%7C%D0%A9154%2F159%7C%D0%A9156%7C%D0%A9156.6%7C%D0%A9156.68%7C%D0%A9156.683&digitalAvail=digitized&digitalAvail=accessFree&col=izo"
]
VIEWER_URL_TEMPLATE = "https://viewer.rsl.ru/ru/{api_doc_id}"


def main():
    if not os.path.exists(DOWNLOAD_DIR):
        print(f"создайте папку '{DOWNLOAD_DIR}'.")
        return

    options = webdriver.ChromeOptions()
    prefs = {"download.default_directory": DOWNLOAD_DIR, "plugins.always_open_pdf_externally": True,
             "profile.default_content_setting_values.automatic_downloads": 1}
    options.add_experimental_option("prefs", prefs)
    driver = webdriver.Chrome(options=options)

    driver.get("https://www.rsl.ru/")
    print(
        "=" * 60 + "авторизуйтесь в rsl (ЛК)" + "=" * 60)
    time.sleep(45)
    driver.get("https://www.rsl.ru/")

    all_docs_data = {}
    if os.path.exists(METADATA_CSV_FILE):
        with open(METADATA_CSV_FILE, 'r', newline='', encoding='utf-8') as f:
            reader = csv.DictReader(f)
            for row in reader:
                if 'doc_id' in row and row['doc_id']:
                    all_docs_data[row['doc_id']] = row
        print(f"найдено {len(all_docs_data)} уже собранных записей.")

    main_window = driver.current_window_handle
    for i, base_url in enumerate(BASE_URLS):
        max_pages = PAGE_COUNTS[i]
        print(f"\nобработка запроса {i + 1}/{len(BASE_URLS)} ({max_pages} страниц)")

        for page_num in tqdm(range(1, max_pages + 1), desc=f"сбор данных (Запрос {i + 1})"):
            try:
                current_url = f"{base_url}&p={page_num}"
                driver.get(current_url)
                WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.CLASS_NAME, "search-item")))
                soup = BeautifulSoup(driver.page_source, 'html.parser')

                for item in soup.find_all('div', class_='search-item'):
                    doc_div = item.find('div', class_='js-cover-container')
                    if not (doc_id := doc_div and doc_div.get('data-id')) or doc_id in all_docs_data:
                        continue

                    if not (record_link_tag := item.find('a', {'href': lambda href: href and '/ru/record/' in href})):
                        continue
                    record_link = "https://search.rsl.ru" + record_link_tag['href']

                    driver.execute_script(f"window.open('{record_link}', '_blank');")
                    driver.switch_to.window(driver.window_handles[-1])

                    try:
                        WebDriverWait(driver, 30).until(EC.presence_of_element_located((By.XPATH, "//table/tbody")))
                        detail_soup = BeautifulSoup(driver.page_source, 'html.parser')
                        doc_data = {'doc_id': doc_id}
                        for row in detail_soup.find_all('tr'):
                            if (header := row.find('th')) and (value := row.find('td')):
                                doc_data[header.text.strip()] = " ".join(value.text.split())
                        all_docs_data[doc_id] = doc_data
                    finally:
                        driver.close()
                        driver.switch_to.window(main_window)
            except Exception as e:
                print(f"\nошибка при сборе данных со страницы {page_num}: {e}")

    if all_docs_data:
        all_headers = set()
        for data in all_docs_data.values(): all_headers.update(data.keys())

        with open(METADATA_CSV_FILE, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=sorted(list(all_headers)))
            writer.writeheader()
            writer.writerows(all_docs_data.values())
        print(f"\nвсего записей: {len(all_docs_data)}. сохранено в {METADATA_CSV_FILE}")

    processed_files = {os.path.basename(f).replace('.pdf', '') for f in glob.glob(os.path.join(DOWNLOAD_DIR, "*.pdf"))}
    driver.quit()


if __name__ == '__main__':
    main()