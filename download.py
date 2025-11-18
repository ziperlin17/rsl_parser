import time
import os
import glob
import pandas as pd
from tqdm import tqdm
from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.common.exceptions import TimeoutException

#укажите дерикторию
DOWNLOAD_DIR = r"C:\Users\danil\PycharmProjects\pythonProject5\posters_pdf"
METADATA_CSV_FILE = "cleaned_data_half.csv"
VIEWER_URL_TEMPLATE = "https://dlib.rsl.ru/0{api_doc_id}"


def main():
    os.makedirs(DOWNLOAD_DIR, exist_ok=True)

    if not os.path.exists(METADATA_CSV_FILE):
        print(f"файл с метаданными '{METADATA_CSV_FILE}' не найден.")
        return

    options = webdriver.ChromeOptions()
    prefs = {
        "download.default_directory": DOWNLOAD_DIR,
        "plugins.always_open_pdf_externally": True,
        "profile.default_content_setting_values.automatic_downloads": 1
    }
    options.add_experimental_option("prefs", prefs)
    driver = webdriver.Chrome(options=options)

    driver.get("https://www.rsl.ru/")
    print(
        "=" * 60 + "авторизуйтесь в rsl (ЛК)" + "=" * 60)
    time.sleep(45)
    print(
        "=" * 60 + "нажмите на Вход в систему" + "=" * 60)
    driver.get("https://dlib.rsl.ru/01005427089")
    time.sleep(15)

    try:
        df = pd.read_csv(METADATA_CSV_FILE)
        all_doc_ids = df['doc_id'].dropna().astype(str).apply(lambda x: x.split('.')[0]).tolist()
        print(f"найдено {len(all_doc_ids)} ID документов в файле {METADATA_CSV_FILE}.")
    except Exception as e:
        print(f"не удалось прочитать CSV файл: {e}")
        driver.quit()
        return

    main_window = driver.current_window_handle
    for doc_id in tqdm(all_doc_ids, desc="инициация загрузок"):
        try:
            api_doc_id = 'rsl' + doc_id if doc_id.startswith('0') else doc_id
            viewer_url = VIEWER_URL_TEMPLATE.format(api_doc_id=api_doc_id)

            driver.switch_to.new_window('tab')
            driver.get(viewer_url)

            time.sleep(4)

            download_button_locator = (By.CSS_SELECTOR, "button.menu-buttons__btn svg.icon_download")
            download_button = WebDriverWait(driver, 30).until(
                EC.element_to_be_clickable(download_button_locator)
            )
            download_button.click()
            time.sleep(2)

        except TimeoutException:
            print(f"\nне удалось найти/нажать кнопку 'Скачать' для doc_id {doc_id}.")
            time.sleep(30)
        except Exception as e:
            print(f"\nне удалось инициировать скачивание для doc_id {doc_id}. Ошибка: {e}")
            time.sleep(30)
        finally:
            if len(driver.window_handles) > 1:
                driver.close()
                driver.switch_to.window(main_window)

    time.sleep(30)
    driver.quit()


if __name__ == '__main__':
    main()
