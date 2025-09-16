import requests
from bs4 import BeautifulSoup
import time
import random
import os # 导入os模块
import re # 导入re模块

def get_best_src(img_tag):
    if not img_tag:
        return None

    srcset = img_tag.get('srcset')
    if srcset:
        # srcset通常是 "url1 1x, url2 2x" 这样的格式
        # 我们取最后一个（通常是最高分辨率的）
        src_list = [s.strip().split(' ')[0] for s in srcset.split(',') if s.strip()]
        if src_list:
            return src_list[-1]
    
    # 如果没有srcset，或者srcset解析失败，则尝试src或data-src
    return img_tag.get('src') or img_tag.get('data-src')


def scrape_google_play_app(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
    }
    
    try:
        # 添加随机延时
        time.sleep(random.uniform(1, 3))
        response = requests.get(url, headers=headers, timeout=30) # 增加超时时间到30秒
        response.raise_for_status()

        # 新增：将响应内容保存到本地文件，便于调试
        with open("debug_output.html", "w", encoding="utf-8") as f:
            f.write(response.text)
        print("已将HTML响应保存到 debug_output.html 文件中，请查看并提供其内容以帮助调试。 ")

    except requests.exceptions.RequestException as e:
        print(f"请求失败: {e}")
        return "", "", [] # 返回空字符串和空列表

    soup = BeautifulSoup(response.text, 'html.parser')

    product_name = "未找到产品名"
    logo_url = "" # 初始化为""而不是"未找到Logo图片"，方便后续判断
    description_images = []

    # 尝试查找产品名
    name_tag = soup.find('span', class_='AfwdI', itemprop='name')
    if name_tag:
        product_name = name_tag.text.strip()
    else:
        name_tag_alt = soup.find('div', class_='Fd93Fb')
        if name_tag_alt:
            product_name = name_tag_alt.text.strip()

    # logo图片
    logo_img = None
    logo_div = soup.find('div', class_='RhBWnf')
    if logo_div:
        img_tag = logo_div.find('img')
        if img_tag:
            logo_img = get_best_src(img_tag)

    if logo_img:
        logo_url = logo_img

    # 描述图片
    description_images = []
    screenshot_containers = soup.find_all('div', role="listitem", class_='ULeU3b')
    for container in screenshot_containers:
        # 在每个ULeU3b容器内查找class为Atcj9b且jscontroller为RQJprf的div
        inner_div = container.find('div', class_='Atcj9b', jscontroller='RQJprf')
        if inner_div:
            img_tags = inner_div.find_all('img')
            for img in img_tags:
                img_url = get_best_src(img)
                if img_url:
                    description_images.append(img_url)
    description_images = list(dict.fromkeys(description_images))

    return product_name, logo_url, description_images # 返回正确的变量名

def scrape_apple_app_store(url):
    # 从URL中提取应用ID
    match = re.search(r'/id(\d+)', url)
    if not match:
        print("无法从Apple App Store URL中找到应用ID")
        return "", "", [], 0.0, 0
    app_id = match.group(1)
    print(f"提取到的Apple应用ID: {app_id}")

    # 尝试从URL中提取国家/地区代码
    country_match = re.search(r'apps.apple.com/([a-z]{2})/app', url)
    country_code = country_match.group(1) if country_match else "us" # 默认为美国
    print(f"提取到的国家/地区代码: {country_code}")

    # 调用iTunes Search API获取产品名和Logo
    api_url = f"https://itunes.apple.com/lookup?id={app_id}&entity=software&country={country_code}"
    print(f"iTunes Search API URL: {api_url}") # 打印API URL以进行调试
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'application/json',
    }

    product_name = "未找到产品名"
    logo_url = ""
    average_rating = 0.0 # 初始化平均评分
    review_count = 0     # 初始化评论数
    app_info = {} # 在try块前初始化app_info
    
    try:
        time.sleep(random.uniform(1, 3))
        response = requests.get(api_url, headers=headers, timeout=30)
        response.raise_for_status()
        data = response.json()
        print(f"iTunes Search API 响应: {data}") # 打印API响应以进行调试
        if data and data['results']:
            app_info = data['results'][0]
            product_name = app_info.get('trackName', "未找到产品名")
            logo_url = app_info.get('artworkUrl512', "") # 或 artworkUrl100, artworkUrl60
            average_rating = app_info.get('averageUserRating', 0.0)
            review_count = app_info.get('userRatingCount', 0)
    except requests.exceptions.RequestException as e:
        print(f"请求iTunes Search API失败: {e}")

    all_screenshots = []
    # 尝试从API响应中获取iPhone截图URL
    if 'screenshotUrls' in app_info and app_info['screenshotUrls']:
        all_screenshots.extend(app_info['screenshotUrls'])
    else:
        # 如果API没有提供iPhone截图，则尝试从网页抓取
        print("API未提供iPhone截图，尝试从网页抓取。")
        all_screenshots.extend(scrape_iphone_screenshots_from_webpage(url))

    # 尝试从API响应中获取iPad截图URL
    # if 'ipadScreenshotUrls' in app_info:
    #     all_screenshots.extend(app_info['ipadScreenshotUrls'])

    # 去重并返回
    unique_screenshots = list(dict.fromkeys(all_screenshots))
    
    return product_name, logo_url, unique_screenshots, average_rating, review_count

def scrape_iphone_screenshots_from_webpage(url):
    headers = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Connection': 'keep-alive',
    }
    iphone_screenshots = []

    # 添加或修改platform=iphone参数
    if '?' in url:
        if 'platform=' in url:
            # 如果已有platform参数，则更新它
            url_to_fetch = re.sub(r'platform=[^&]*', 'platform=iphone', url)
        else:
            # 如果没有platform参数，则添加
            url_to_fetch = f"{url}&platform=iphone"
    else:
        # 如果没有查询参数，则添加
        url_to_fetch = f"{url}?platform=iphone"

    try:
        time.sleep(random.uniform(1, 3))
        response = requests.get(url_to_fetch, headers=headers, timeout=30)
        response.raise_for_status()
        
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # 查找所有class包含we-artwork--screenshot-platform-iphone的picture标签
        iphone_screenshot_picture_tags = soup.find_all('picture', class_=re.compile(r'we-artwork--screenshot-platform-iphone'))
        
        for picture_tag in iphone_screenshot_picture_tags:
            source_tag = picture_tag.find('source')
            if source_tag and source_tag.get('srcset'):
                srcset = source_tag['srcset']
                # srcset通常是 "url1 1x, url2 2x" 这样的格式
                # 我们取最后一个（通常是最高分辨率的）
                src_list = [s.strip().split(' ')[0] for s in srcset.split(',') if s.strip()]
                if src_list:
                    iphone_screenshots.append(src_list[-1])
        
    except requests.exceptions.RequestException as e:
        print(f"请求Apple App Store网页失败: {e}")
    return iphone_screenshots

def clean_product_name(name):
    if not name or name == "未找到产品名":
        return "null"
    # 清理产品名，使其适合作为文件夹名
    cleaned_name = "".join([c for c in name if c.isalnum() or c in (' ', '.', '_')]).strip()
    cleaned_name = cleaned_name.replace(' ', '_')
    return cleaned_name

def identify_app_store(url):
    if "play.google.com" in url:
        return "google_play"
    elif "apps.apple.com" in url:
        return "apple_app_store"
    else:
        return "unknown"

def log_scrape_results(product_name, logo_url, description_images, average_rating=0.0, review_count=0):
    with open("scrape_results.log", "a", encoding="utf-8") as f:
        f.write(f"产品名: {product_name}\n")
        f.write(f"Logo URL: {logo_url}\n")
        f.write(f"描述图片数量: {len(description_images)}\n")
        if description_images:
            for img_url in description_images:
                f.write(f"- {img_url}\n")
        else:
            f.write("  未找到描述图片。\n")
        if average_rating > 0:
            f.write(f"平均评分: {average_rating:.1f}\n")
            f.write(f"评论数: {review_count}\n")
        f.write("\n" + "="*50 + "\n\n")

def download_app_images(folder_path, logo_url, description_images, store_type):
    # 根据store_type创建子文件夹
    platform_folder_path = os.path.join(folder_path, store_type)
    os.makedirs(platform_folder_path, exist_ok=True)
    print(f"创建平台文件夹: {platform_folder_path}")

    # 下载logo
    if logo_url and logo_url.strip():
        logo_filename = "logo.webp" # 固定logo文件名为logo.webp
        # if not logo_filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
        #     logo_filename = "logo.webp" # 默认一个扩展名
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

    # 下载描述图片
    if description_images:
        for i, img_url in enumerate(description_images):
            if not img_url or not img_url.strip():
                continue
            
            # 根据store_type决定是否修改图片URL
            img_url_to_download = img_url
            if store_type == "apple_app_store":
                # 根据用户要求，将所有Apple App Store描述图片的尺寸改为1068x0w.webp
                img_url_to_download = re.sub(r'/\d+x\d+(bb|w)?\.(jpg|png|webp)$', '/1068x0w.webp', img_url)

            img_filename = f"desc_{i}.webp" # 固定描述图片文件名为desc_{i}.webp
            # if not img_filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
            #     img_filename = f"desc_{i}.webp"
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

def save_app_info_to_text_file(platform_folder_path, product_name, logo_url, description_images, average_rating, review_count):
    info_file_path = os.path.join(platform_folder_path, "info.txt")
    with open(info_file_path, "w", encoding="utf-8") as f:
        f.write(f"rating: {average_rating:.1f}\n")
        f.write(f"userRatingCount: {review_count}\n")
        f.write("下载量: 无法从公开渠道获取。\n")
    print(f"应用信息已保存到: {info_file_path}")

if __name__ == "__main__":
    # 从apple_ai_app_urls.txt读取URL并遍历
    urls_file_path = "apple_ai_app_urls.txt"
    base_output_dir = "E:\\logoAndDiscribe\\AppInApple"

    if not os.path.exists(urls_file_path):
        print(f"错误: URL文件 '{urls_file_path}' 不存在。")
    else:
        os.makedirs(base_output_dir, exist_ok=True) # 确保主输出目录存在
        with open(urls_file_path, "r", encoding="utf-8") as f:
            for line_num, app_url in enumerate(f, 1):
                app_url = app_url.strip()
                if not app_url:
                    print(f"跳过文件 '{urls_file_path}' 第 {line_num} 行的空URL。")
                    continue

                print(f"\n{'='*50}\n正在处理URL ({line_num}): {app_url}\n{'='*50}")

                # Identify app store and scrape
                store_type = identify_app_store(app_url)
                product_name = ""
                logo = ""
                images = []
                average_rating = 0.0  # 初始化评分
                review_count = 0      # 初始化评论数

                # 这里只处理apple_app_store的URL
                if store_type == "apple_app_store":
                    product_name, logo, images, average_rating, review_count = scrape_apple_app_store(app_url)
                else:
                    print(f"跳过不支持的URL类型或非Apple App Store URL ({store_type}): {app_url}")
                    continue # 跳过不支持的URL
                
                print(f"产品名: {product_name}")
                print(f"Logo URL: {logo}")
                print(f"描述图片数量: {len(images)}")
                print(f"平均评分: {average_rating:.1f}")
                print(f"评论数: {review_count}")
                if images:
                    for img_url in images:
                        print(f"- {img_url}")
                else:
                    print("  未找到描述图片。")

                # 使用清理后的产品名作为文件夹名
                folder_name = clean_product_name(product_name)
                # 如果产品名清理后为空，则使用一个默认名称或跳过
                if not folder_name or folder_name == "null":
                    print(f"警告: 无法为URL {app_url} 获取有效的产品名，跳过下载和信息保存。")
                    continue

                # 产品文件夹路径在E:\logoAndDiscribe\AppInApple下
                product_folder_path = os.path.join(base_output_dir, folder_name)
                
                # 检查产品文件夹是否已存在
                if os.path.exists(product_folder_path):
                    print(f"产品文件夹已存在: {product_folder_path}，跳过此URL: {app_url}")
                    continue

                os.makedirs(product_folder_path, exist_ok=True)
                print(f"创建产品文件夹: {product_folder_path}")

                # 平台子文件夹路径
                platform_folder_path = os.path.join(product_folder_path, store_type)
                os.makedirs(platform_folder_path, exist_ok=True)
                print(f"创建平台文件夹: {platform_folder_path}")

                # 下载图片
                download_app_images(product_folder_path, logo, images, store_type) # 传递product_folder_path和store_type
                log_scrape_results(product_name, logo, images, average_rating, review_count)

                # 保存应用信息到文本文件
                save_app_info_to_text_file(platform_folder_path, product_name, logo, images, average_rating, review_count)