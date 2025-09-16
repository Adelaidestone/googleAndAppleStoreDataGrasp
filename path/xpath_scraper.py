import requests
from lxml import html
import pandas as pd
import re
import json
import time
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service # 导入Service
import os # 导入os模块

def convert_to_numeric(text):
    text = text.replace(",", "").upper()
    text = text.replace("条评价", "").replace("条评论", "").strip() # 移除评价相关文本
    if "亿" in text:
        return float(text.replace("亿+", "").replace("亿", "")) * 100000000
    elif "万" in text:
        return float(text.replace("万+", "").replace("万", "")) * 10000
    elif "M" in text:
        return float(text.replace("M+", "").replace("M", "")) * 1000000
    elif "K" in text:
        return float(text.replace("K+", "").replace("K", "")) * 1000
    elif text.endswith("+"):
        return float(text.replace("+", ""))
    else:
        try:
            return float(text)
        except ValueError:
            return 0.0

# Configure Chrome options for headless browsing
chrome_options = Options()
chrome_options.add_argument("--headless")  # Run in headless mode
chrome_options.add_argument("--no-sandbox")
chrome_options.add_argument("--disable-dev-shm-usage")
chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")

def scrape_google_play_app(url):
    # 确保URL包含语言参数
    if "&hl=" not in url:
        url += "&hl=zh_CN"

    driver = None
    html_content = ""
    try:
        # 明确指定ChromeDriver的路径
        chromedriver_path = 'E:\\chromedriver-win64\\chromedriver-win64\\chromedriver.exe'  # 请根据你的实际路径修改
        service = Service(chromedriver_path) # 使用Service对象

        # Initialize the WebDriver
        driver = webdriver.Chrome(service=service, options=chrome_options)

        # Navigate to the URL
        driver.get(url)

        # Wait for a specific element to be present (e.g., a common element on the page)
        # This helps ensure the dynamic content is loaded
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '//c-wiz[@class="SSPGKf Czez9d"]'))
        )

        # Get the page source
        html_content = driver.page_source
        print(f"--- 原始HTML内容 ({url}) ---\n{html_content[:500]}...\n") # 打印前500个字符作为原始HTML预览

    except Exception as e:
        print(f"Selenium 请求失败: {e}")
        return {"URL": url, "Error": str(e)}
    finally:
        if driver:
            driver.quit()

    # 使用 lxml 解析 HTML
    if not html_content:
        print("HTML内容为空，无法解析。")
        return {"URL": url, "Error": "HTML content is empty"}
    tree = html.fromstring(html_content)

    # 优先定位主要容器 w7Iutd
    w7Iutd_xpath = '//c-wiz[@class="SSPGKf Czez9d"]/div[@class="T4LgNb "]/div[@class="kFwPee"]/div[@jsaction="rcuQ6b:eyofDf;sG2nqb:ffFfWd"]/div[@class="tU8Y5c"]//div[@class="dzkqwc"]/div[@class="wkMJlb YWi3ub"]'
    w7Iutd_elements = tree.xpath(w7Iutd_xpath)
    base_element = w7Iutd_elements[0] if w7Iutd_elements else None

    download_count = 0.0
    review_count = 0.0
    rating = 0.0  # 添加评分变量

    if base_element:
        # 尝试首先找到具有hnnXjf类的c-wiz元素
        target_cwiz_element_xpath = './/c-wiz[@jsrenderer="XMEW5d"]/div[@class="hnnXjf"]';
        target_cwiz_elements = base_element.xpath(target_cwiz_element_xpath)

        if not target_cwiz_elements: # 如果没有找到，则尝试hnnXjf的变体
            target_cwiz_element_xpath = './/c-wiz[@jsrenderer="XMEW5d"]/div[@class="hnnXjf XcNflb J1Igtd"]';
            target_cwiz_elements = base_element.xpath(target_cwiz_element_xpath)
        
        target_element_for_counts = target_cwiz_elements[0] if target_cwiz_elements else None
        
        if target_element_for_counts:
            # 提取评论分数 (Rating)
            rating_xpath = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][1]/div[@class="ClM7O"]/div[@itemprop="starRating"]/div[@class="TT9eCd"]/text()'
            rating_element = target_element_for_counts.xpath(rating_xpath)
            rating_text = rating_element[0].strip() if rating_element else "Not found"
            try:
                rating = float(rating_text) # 直接转换为浮点数
            except ValueError:
                rating = 0.0

            # 优先使用 XPath 查找评价总数，相对于target_element_for_counts
            review_count_xpath = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][1]/div[@class="g1rdde"]/text()[1]'
            review_count_element = target_element_for_counts.xpath(review_count_xpath)
            review_count_text = review_count_element[0] if review_count_element else "Not found"
            review_count = convert_to_numeric(review_count_text)

            # 根据评论量的值来查找下载量
            if review_count == 0.0: # 如果评论量为0
                # 尝试在第一个wVqUob中找下载量
                download_count_xpath_1 = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][1]/div[@class="ClM7O"]/text()'
                download_count_element_1 = target_element_for_counts.xpath(download_count_xpath_1)
                download_count_text_1 = download_count_element_1[0] if download_count_element_1 else "Not found"
                download_count_1 = convert_to_numeric(download_count_text_1)

                if download_count_1 == 0.0: # 如果第一个wVqUob中下载量也为0，则尝试在第二个wVqUob中找
                    download_count_xpath_2 = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][2]/div[@class="ClM7O"]/text()'
                    download_count_element_2 = target_element_for_counts.xpath(download_count_xpath_2)
                    download_count_text_2 = download_count_element_2[0] if download_count_element_2 else "Not found"
                    download_count = convert_to_numeric(download_count_text_2)
                else:
                    download_count = download_count_1
            else: # 如果评论量不为0，则下载量在第二个wVqUob中
                download_count_xpath = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][2]/div[@class="ClM7O"]/text()'
                download_count_element = target_element_for_counts.xpath(download_count_xpath)
                download_count_text = download_count_element[0] if download_count_element else "Not found"
                download_count = convert_to_numeric(download_count_text)

    # 使用 XPath 查找产品名称
    product_name_xpath = '//h1/span[@itemprop="name"]/text()'
    product_name_element = tree.xpath(product_name_xpath)
    product_name = product_name_element[0] if product_name_element else None

    # Create the dictionary for JSON output
    result_data = {
        "URL": url,
        "Product Name": product_name,
        "Download Count": download_count,
        "Total Reviews": review_count,
        "Rating": rating  # 添加评分到结果中
    }

    return result_data


if __name__ == "__main__":
    # Define paths
    URL_LIST_FILE = r"E:\logoAndDiscribe\google_play_ai_urls - 副本.txt"
    OUTPUT_JSON_FILE = "E:\\logoAndDiscribe\\path\\google_scraper_result_retry.txt"

    # Clear the output file before starting
    with open(OUTPUT_JSON_FILE, 'w', encoding='utf-8') as f:
        f.write("")

    urls = []
    try:
        with open(URL_LIST_FILE, 'r', encoding='utf-8') as f:
            urls = [line.strip() for line in f if line.strip()]
    except FileNotFoundError:
        print(f"错误: URL列表文件未找到在 {URL_LIST_FILE}")
        exit()

    total_urls = len(urls)
    if total_urls == 0:
        print("URL列表文件为空，没有要处理的URL。")
        exit()

    print(f"开始批量处理 {total_urls} 个URL...")
    start_time = time.time()

    for i, url in enumerate(urls):
        print(f"[{i + 1}/{total_urls}] 正在处理: {url}")
        result = scrape_google_play_app(url)
        
        with open(OUTPUT_JSON_FILE, 'a', encoding='utf-8') as f:
            f.write(json.dumps(result, ensure_ascii=False) + "\n")

    end_time = time.time()
    total_time = end_time - start_time
    print(f"批量处理完成。总耗时: {total_time:.2f} 秒")

