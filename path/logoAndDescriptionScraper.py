import requests
from bs4 import BeautifulSoup
import time
import random
import os
import re
import json
from lxml import html
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.service import Service # 导入Service

# --- 工具函数 ---
def get_best_src(img_tag):
    # ... existing code from logoAndDescribePhotoDownloadByApple.py ...
    if not img_tag:
        return None

    srcset = img_tag.get('srcset')
    if srcset:
        src_list = [s.strip().split(' ')[0] for s in srcset.split(',') if s.strip()]
        if src_list:
            return src_list[-1]
    
    return img_tag.get('src') or img_tag.get('data-src')

def clean_product_name(name):
    # ... existing code from logoAndDescribePhotoDownloadByApple.py ...
    if not name or name == "未找到产品名":
        return "null"
    cleaned_name = "".join([c for c in name if c.isalnum() or c in (' ', '.', '_')]).strip()
    cleaned_name = cleaned_name.replace(' ', '_')
    return cleaned_name

def identify_app_store(url):
    # ... existing code from logoAndDescribePhotoDownloadByApple.py ...
    if "play.google.com" in url:
        return "google_play"
    elif "apps.apple.com" in url:
        return "apple_app_store"
    else:
        return "unknown"

def convert_to_numeric(text):
    # ... existing code from xpath_scraper.py ...
    text = text.replace(",", "").upper()
    text = text.replace("条评价", "").replace("条评论", "").strip()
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

# --- Google Play 抓取函数 ---
def scrape_google_play_app(url):
    # 初始化所有可能返回的值
    product_name = "未找到产品名"
    logo_url = ""
    description_images = []
    average_rating = 0.0
    review_count = 0
    download_count = 0.0
    
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
    }
    
    # 尝试使用 requests + BeautifulSoup 获取静态内容
    try:
        time.sleep(random.uniform(1, 3))
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, 'html.parser')

        # 产品名
        name_tag = soup.find('span', class_='AfwdI', itemprop='name')
        if name_tag:
            product_name = name_tag.text.strip()
        else:
            name_tag_alt = soup.find('div', class_='Fd93Fb')
            if name_tag_alt:
                product_name = name_tag_alt.text.strip()

        # logo图片
        logo_div = soup.find('div', class_='RhBWnf')
        if logo_div:
            img_tag = logo_div.find('img')
            if img_tag:
                logo_url = get_best_src(img_tag)

        # 描述图片
        screenshot_containers = soup.find_all('div', role="listitem", class_='ULeU3b')
        for container in screenshot_containers:
            inner_div = container.find('div', class_='Atcj9b', jscontroller='RQJprf')
            if inner_div:
                img_tags = inner_div.find_all('img')
                for img in img_tags:
                    img_url = get_best_src(img)
                    if img_url:
                        description_images.append(img_url)
        description_images = list(dict.fromkeys(description_images))

    except requests.exceptions.RequestException as e:
        print(f"请求Google Play Store失败 (BeautifulSoup): {e}")

    # 尝试使用 Selenium 获取动态加载的数据（下载量、评论数、评分）
    # 确保URL包含语言参数
    if "&hl=" not in url:
        url_with_lang = url + "&hl=zh_CN"
    else:
        url_with_lang = url

    driver = None
    try:
        chromedriver_path = 'E:\\\\chromedriver-win64\\\\chromedriver-win64\\\\chromedriver.exe'  # 请根据你的实际路径修改
        service = Service(chromedriver_path)
        chrome_options = Options()
        chrome_options.add_argument("--headless")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        chrome_options.add_argument("user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36")
        
        driver = webdriver.Chrome(service=service, options=chrome_options)
        driver.get(url_with_lang)
        WebDriverWait(driver, 30).until(
            EC.presence_of_element_located((By.XPATH, '//c-wiz[@class="SSPGKf Czez9d"]'))
        )
        html_content_selenium = driver.page_source
        tree = html.fromstring(html_content_selenium)

        w7Iutd_xpath = '//c-wiz[@class="SSPGKf Czez9d"]/div[@class="T4LgNb "]/div[@class="kFwPee"]/div[@jsaction="rcuQ6b:eyofDf;sG2nqb:ffFfWd"]/div[@class="tU8Y5c"]//div[@class="dzkqwc"]/div[@class="wkMJlb YWi3ub"]'
        w7Iutd_elements = tree.xpath(w7Iutd_xpath)
        base_element = w7Iutd_elements[0] if w7Iutd_elements else None

        if base_element:
            target_cwiz_element_xpath = './/c-wiz[@jsrenderer="XMEW5d"]/div[@class="hnnXjf"]'
            target_cwiz_elements = base_element.xpath(target_cwiz_element_xpath)
            if not target_cwiz_elements:
                target_cwiz_element_xpath = './/c-wiz[@jsrenderer="XMEW5d"]/div[@class="hnnXjf XcNflb J1Igtd"]'
                target_cwiz_elements = base_element.xpath(target_cwiz_element_xpath)
            
            target_element_for_counts = target_cwiz_elements[0] if target_cwiz_elements else None
            
            if target_element_for_counts:
                # 提取评论分数 (Rating)
                rating_xpath = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][1]/div[@class="ClM7O"]/div[@itemprop="starRating"]/div[@class="TT9eCd"]/text()'
                rating_element = target_element_for_counts.xpath(rating_xpath)
                rating_text = rating_element[0].strip() if rating_element else "Not found"
                try:
                    average_rating = float(rating_text)
                except ValueError:
                    average_rating = 0.0

                # 提取评论总数 (Review Count)
                review_count_xpath = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][1]/div[@class="g1rdde"]/text()[1]'
                review_count_element = target_element_for_counts.xpath(review_count_xpath)
                review_count_text = review_count_element[0] if review_count_element else "Not found"
                review_count = convert_to_numeric(review_count_text)

                # 根据评论量的值来查找下载量
                if review_count == 0.0:
                    download_count_xpath_1 = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][1]/div[@class="ClM7O"]/text()'
                    download_count_element_1 = target_element_for_counts.xpath(download_count_xpath_1)
                    download_count_text_1 = download_count_element_1[0] if download_count_element_1 else "Not found"
                    download_count_1 = convert_to_numeric(download_count_text_1)

                    if download_count_1 == 0.0:
                        download_count_xpath_2 = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][2]/div[@class="ClM7O"]/text()'
                        download_count_element_2 = target_element_for_counts.xpath(download_count_xpath_2)
                        download_count_text_2 = download_count_element_2[0] if download_count_element_2 else "Not found"
                        download_count = convert_to_numeric(download_count_text_2)
                    else:
                        download_count = download_count_1
                else:
                    download_count_xpath = './div[@class="JU1wdd"]/div[@class="l8YSdd"]/div[@class="w7Iutd"]/div[@class="wVqUob"][2]/div[@class="ClM7O"]/text()'
                    download_count_element = target_element_for_counts.xpath(download_count_xpath)
                    download_count_text = download_count_element[0] if download_count_element else "Not found"
                    download_count = convert_to_numeric(download_count_text)

    except Exception as e:
        print(f"Selenium 请求Google Play Store失败: {e}")
    finally:
        if driver:
            driver.quit()

    return product_name, logo_url, description_images, average_rating, review_count, download_count

# --- Apple App Store 抓取函数 ---
def scrape_apple_app_store(url):
    # ... existing code from logoAndDescribePhotoDownloadByApple.py ...
    match = re.search(r'/id(\d+)', url)
    if not match:
        print("无法从Apple App Store URL中找到应用ID")
        return "", "", [], 0.0, 0, 0 # 添加download_count

    app_id = match.group(1)
    country_match = re.search(r'apps.apple.com/([a-z]{2})/app', url)
    country_code = country_match.group(1) if country_match else "us"

    api_url = f"https://itunes.apple.com/lookup?id={app_id}&entity=software&country={country_code}"
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json',
    }

    product_name = "未找到产品名"
    logo_url = ""
    average_rating = 0.0
    review_count = 0
    download_count = 0 # Apple App Store通常无法获取下载量
    app_info = {}
    
    try:
        time.sleep(random.uniform(1, 3))
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        if data and data['results']:
            app_info = data['results'][0]
            product_name = app_info.get('trackName', "未找到产品名")
            logo_url = app_info.get('artworkUrl512', "")
            average_rating = app_info.get('averageUserRating', 0.0)
            review_count = app_info.get('userRatingCount', 0)
    except requests.exceptions.RequestException as e:
        print(f"请求iTunes Search API失败: {e}")

    all_screenshots = []
    if 'screenshotUrls' in app_info and app_info['screenshotUrls']:
        all_screenshots.extend(app_info['screenshotUrls'])
    else:
        print("API未提供iPhone截图，尝试从网页抓取。")
        all_screenshots.extend(scrape_iphone_screenshots_from_webpage(url))

    unique_screenshots = list(dict.fromkeys(all_screenshots))
    
    return product_name, logo_url, unique_screenshots, average_rating, review_count, download_count

def scrape_iphone_screenshots_from_webpage(url):
    # ... existing code from logoAndDescribePhotoDownloadByApple.py ...
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
    }
    iphone_screenshots = []

    if '?' in url:
        if 'platform=' in url:
            url_to_fetch = re.sub(r'platform=[^&]*', 'platform=iphone', url)
        else:
            url_to_fetch = f"{url}&platform=iphone"
    else:
        url_to_fetch = f"{url}?platform=iphone"

    try:
        time.sleep(random.uniform(1, 3))
        response = requests.get(url_to_fetch, headers=headers, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        iphone_screenshot_picture_tags = soup.find_all('picture', class_=re.compile(r'we-artwork--screenshot-platform-iphone'))
        
        for picture_tag in iphone_screenshot_picture_tags:
            source_tag = picture_tag.find('source')
            if source_tag and source_tag.get('srcset'):
                srcset = source_tag['srcset']
                src_list = [s.strip().split(' ')[0] for s in srcset.split(',') if s.strip()]
                if src_list:
                    iphone_screenshots.append(src_list[-1])
        
    except requests.exceptions.RequestException as e:
        print(f"请求Apple App Store网页失败: {e}")
    return iphone_screenshots

# --- 下载和保存函数 ---
def download_app_images(folder_path, logo_url, description_images, store_type):
    # ... existing code from logoAndDescribePhotoDownloadByApple.py ...
    platform_folder_path = os.path.join(folder_path, store_type)
    os.makedirs(platform_folder_path, exist_ok=True)
    print(f"创建平台文件夹: {platform_folder_path}")

    if logo_url and logo_url.strip():
        logo_filename = "logo.webp"
        logo_path = os.path.join(platform_folder_path, logo_filename)
        try:
            print(f"正在下载Logo: {logo_url}")
            response = requests.get(logo_url, timeout=10)
            response.raise_for_status()
            with open(logo_path, 'wb') as f:
                f.write(response.content)
            print(f"Logo下载成功: {logo_path}")
        except requests.exceptions.RequestException as e:
            print(f"下载logo失败: {e}")

    if description_images:
        for i, img_url in enumerate(description_images):
            if not img_url or not img_url.strip():
                continue
            
            img_url_to_download = img_url
            if store_type == "apple_app_store":
                img_url_to_download = re.sub(r'/\d+x\d+(bb|w)?\.(jpg|png|webp)$', '/1068x0w.webp', img_url)

            img_filename = f"desc_{i}.webp"
            img_path = os.path.join(platform_folder_path, img_filename)
            try:
                print(f"正在下载描述图片 {i}: {img_url_to_download}")
                response = requests.get(img_url_to_download, timeout=10)
                response.raise_for_status()
                with open(img_path, 'wb') as f:
                    f.write(response.content)
                print(f"描述图片 {i} 下载成功: {img_path}")
            except requests.exceptions.RequestException as e:
                print(f"下载描述图片{i}失败: {e}")
    else:
        print("未获取到有效的产品名或描述图片，跳过图片下载。")

def save_app_info_to_text_file(platform_folder_path, product_name, logo_url, description_images, average_rating, review_count, download_count, store_type, original_url):
    info_file_path = os.path.join(platform_folder_path, "info.txt")
    with open(info_file_path, "w", encoding="utf-8") as f:
        f.write(f"originalUrl: {original_url}\n") # 添加原产品URL作为首个元素
        f.write(f"productName: {product_name}\n")
        f.write(f"averageRating: {average_rating:.1f}\n")
        f.write(f"userRatingCount: {review_count}\n")
        if store_type == "google_play" and download_count > 0: # 只有Google Play有下载量
            f.write(f"downloadCounts: {download_count}\n")
    print(f"应用信息已保存到: {info_file_path}")

def log_scrape_results(product_name, logo_url, description_images, average_rating=0.0, review_count=0, download_count=0):
    with open("scrape_results.log", "a", encoding="utf-8") as f:
        f.write(f"产品名: {product_name}\n")
        f.write(f"Logo URL: {logo_url}\n")
        f.write(f"描述图片数量: {len(description_images)}\n")
        if description_images:
            for img_url in description_images:
                f.write(f"- {img_url}\n")
        else:
            f.write("  未找到描述图片。\n")
        f.write(f"平均评分: {average_rating:.1f}\n")
        f.write(f"评论数: {review_count}\n")
        # 只有Google Play的产品才打印下载量
        # download_count参数在scrape_apple_app_store中被初始化为0，因此这里无需额外判断store_type
        if download_count > 0:
            f.write(f"下载量: {download_count}\n")
        f.write("\n" + "="*50 + "\n\n")

if __name__ == "__main__":
    unified_urls_file_path = "E:\\logoAndDiscribe\\apple_ai_app_urls.txt" # 统一的URL文件路径
    base_output_dir = "E:\\logoAndDiscribe\\AppInfo" # 统一输出目录

    os.makedirs(base_output_dir, exist_ok=True) # 确保主输出目录存在

    all_urls = []
    # 从统一的URL文件中读取所有URL
    if os.path.exists(unified_urls_file_path):
        with open(unified_urls_file_path, "r", encoding="utf-8") as f:
            all_urls.extend([line.strip() for line in f if line.strip()])
    else:
        print(f"错误: 统一URL文件 \'{unified_urls_file_path}\' 不存在。")
        exit() # 文件不存在则退出脚本

    if not all_urls:
        print("统一URL文件为空，没有可供处理的URL。")
        exit()

    total_urls = len(all_urls)
    print(f"开始批量处理 {total_urls} 个URL...")
    
    for line_num, app_url in enumerate(all_urls, 1):
        print(f"\n{'='*50}\n正在处理URL ({line_num}/{total_urls}): {app_url}\n{'='*50}")

        store_type = identify_app_store(app_url)
        product_name = ""
        logo = ""
        images = []
        average_rating = 0.0
        review_count = 0
        download_count = 0.0

        if store_type == "google_play":
            product_name, logo, images, average_rating, review_count, download_count = scrape_google_play_app(app_url)
        elif store_type == "apple_app_store":
            product_name, logo, images, average_rating, review_count, download_count = scrape_apple_app_store(app_url)
        else:
            print(f"跳过不支持的URL类型: {app_url}")
            continue

        print(f"产品名: {product_name}")
        print(f"Logo URL: {logo}")
        print(f"描述图片数量: {len(images)}")
        print(f"平均评分: {average_rating:.1f}")
        print(f"评论数: {review_count}")
        if store_type == "google_play": # 只有Google Play才打印下载量
            print(f"下载量: {download_count}")
        if images:
            for img_url in images:
                print(f"- {img_url}")
        else:
            print("  未找到描述图片。")

        folder_name = clean_product_name(product_name)
        if not folder_name or folder_name == "null":
            print(f"警告: 无法为URL {app_url} 获取有效的产品名，跳过下载和信息保存。")
            continue

        product_folder_path = os.path.join(base_output_dir, folder_name)
        os.makedirs(product_folder_path, exist_ok=True)
        print(f"创建产品文件夹: {product_folder_path}")

        download_app_images(product_folder_path, logo, images, store_type)
        log_scrape_results(product_name, logo, images, average_rating, review_count, download_count)
        save_app_info_to_text_file(os.path.join(product_folder_path, store_type), product_name, logo, images, average_rating, review_count, download_count, store_type, app_url)
