# google_play_url_scraper.py

import time
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.chrome.options import Options
import random # 导入random模块

def setup_driver():
    """设置并返回一个配置好的Selenium WebDriver实例。"""
    chrome_options = Options()
    # chrome_options.add_argument('--headless')  # 无头模式，暂时禁用以进行调试
    chrome_options.add_argument('--disable-gpu') # 禁用GPU加速，有时可以避免一些奇怪的问题
    chrome_options.add_argument('--no-sandbox') # 禁用沙盒模式，在某些环境下需要
    chrome_options.add_argument('--disable-dev-shm-usage') # 禁用/dev/shm使用，在某些Linux环境下可以避免问题
    chrome_options.add_argument('window-size=1920,1080') # 设置窗口大小
    chrome_options.add_argument('--disable-blink-features=AutomationControlled') # 禁用Blink运行时功能，进一步反检测
    chrome_options.add_argument('user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/116.0.0.0 Safari/537.36') # 更新user-agent
    
    # 避免被检测出是自动化工具
    chrome_options.add_experimental_option("excludeSwitches", ["enable-automation"])
    chrome_options.add_experimental_option('useAutomationExtension', False)
    
    # 设置ChromeDriver路径，请根据你的实际路径进行修改
    # 假设用户已经在E:\chromedriver-win64\chromedriver-win64\chromedriver.exe安装了驱动
    driver_path = r'E:\chromedriver-win64\chromedriver-win64\chromedriver.exe'
    service = Service(driver_path)
    
    driver = webdriver.Chrome(service=service, options=chrome_options)
    # 再次尝试避免navigator.webdriver检测
    driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")
    return driver

def scrape_google_play_urls(category_url, num_urls_to_scrape=1000, output_file='google_play_urls.txt', all_scraped_urls=None):
    """抓取指定Google Play分类下的应用URL。"""
    if all_scraped_urls is None:
        all_scraped_urls = set() # 如果没有传入，则初始化一个空集合

    driver = setup_driver()
    # urls = set() # 不再需要在函数内部初始化，使用all_scraped_urls
    
    try:
        driver.get(category_url)
        time.sleep(random.uniform(5, 10)) # 增加初始加载等待时间，确保页面充分渲染，使用随机等待
        print(f"正在访问 {category_url}...")
        
        last_height = driver.execute_script("return document.body.scrollHeight")
        consecutive_no_change_count = 0 # 连续页面高度不变的次数
        max_consecutive_no_change = 5 # 最大连续无变化次数，超过则认为已到底部

        # while len(urls) < num_urls_to_scrape: # 修改循环条件，使用all_scraped_urls
        while len(all_scraped_urls) < num_urls_to_scrape:
            # 向下滚动页面
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            
            # 等待页面加载
            time.sleep(random.uniform(3, 7)) # 增加滚动后等待时间上限
            
            new_height = driver.execute_script("return document.body.scrollHeight")
            
            if new_height == last_height:
                consecutive_no_change_count += 1
                print(f"页面高度无变化，连续 {consecutive_no_change_count} 次。")
                if consecutive_no_change_count >= max_consecutive_no_change:
                    print(f"在 {category_url} 中多次滚动后页面高度仍无变化，可能已到底部或没有更多应用了。")
                    break # 如果多次滚动都无新内容，则退出循环
            else:
                consecutive_no_change_count = 0 # 页面有变化，重置计数器
            last_height = new_height
            
            # 提取应用URL
            # Google Play 应用链接通常是 /store/apps/details?id=...
            app_links = driver.find_elements(By.XPATH, "//a[contains(@href, '/store/apps/details?id=')]")
            for link in app_links:
                href = link.get_attribute('href')
                if href and 'details?id=' in href: # 确保链接有效且是应用详情页
                    all_scraped_urls.add(href.split('&')[0]) # 去掉URL参数，只保留基本ID，并添加到总集合
            
            print(f"已从 {category_url} 抓取到 {len(app_links)} 个当前页面链接，总共抓取到 {len(all_scraped_urls)} 个URL...")
            if len(all_scraped_urls) >= num_urls_to_scrape:
                break
                
    except Exception as e:
        print(f"在 {category_url} 抓取过程中发生错误: {e}")
    finally:
        driver.quit()
        
    # 不在每次函数调用中保存文件，而是在主程序中统一保存
    # with open(output_file, 'w', encoding='utf-8') as f:
    #     for url in sorted(list(urls)):
    #         f.write(url + '\n')
    # print(f"已将 {len(urls)} 个URL保存到 {output_file}")
    return all_scraped_urls # 返回累积的URL集合

def scrape_google_play_search_urls(search_query, num_urls_to_scrape=1000, output_file='google_play_urls.txt', all_scraped_urls=None):
    """抓取Google Play商店搜索结果页面的应用URL。"""
    if all_scraped_urls is None:
        all_scraped_urls = set()

    driver = setup_driver()
    # 构建搜索URL
    search_url = f"https://play.google.com/store/search?q={search_query}"
    
    try:
        driver.get(search_url)
        time.sleep(random.uniform(5, 10)) # 增加初始加载等待时间
        print(f"正在访问搜索结果页: {search_url}...")
        
        last_height = driver.execute_script("return document.body.scrollHeight")
        consecutive_no_change_count = 0
        max_consecutive_no_change = 7 # 增加最大连续无变化次数

        while len(all_scraped_urls) < num_urls_to_scrape:
            driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
            time.sleep(random.uniform(3, 7))
            
            new_height = driver.execute_script("return document.body.scrollHeight")
            
            if new_height == last_height:
                consecutive_no_change_count += 1
                print(f"页面高度无变化，连续 {consecutive_no_change_count} 次。")
                if consecutive_no_change_count >= max_consecutive_no_change:
                    print(f"在搜索结果页 ({search_query}) 中多次滚动后页面高度仍无变化，可能已到底部或没有更多应用了。")
                    break
            else:
                consecutive_no_change_count = 0
            last_height = new_height
            
            app_links = driver.find_elements(By.XPATH, "//a[contains(@href, '/store/apps/details?id=')]")
            for link in app_links:
                href = link.get_attribute('href')
                if href and 'details?id=' in href:
                    all_scraped_urls.add(href.split('&')[0])
            
            print(f"已从搜索结果页 ({search_query}) 抓取到 {len(app_links)} 个当前页面链接，总共抓取到 {len(all_scraped_urls)} 个URL...")
            if len(all_scraped_urls) >= num_urls_to_scrape:
                break
                
    except Exception as e:
        print(f"在搜索结果页 ({search_query}) 抓取过程中发生错误: {e}")
    finally:
        driver.quit()
        
    return all_scraped_urls

if __name__ == "__main__":
    # 示例：抓取多个分类的URL
    # 你可以根据需要更改此URL或添加更多分类URL
    # 这是一个示例分类URL，你可能需要根据实际情况找到更具体的分类URL以获取特定类型的应用
    # google_play_category_url = "https://play.google.com/store/apps/collection/editors_choice" # 尝试使用“编辑精选”列表
    
    # category_urls = [
    #     "https://play.google.com/store/apps/category/COMMUNICATION",
    #     "https://play.google.com/store/apps/category/TOOLS",
    #     "https://play.google.com/store/apps/category/SOCIAL",
    #     "https://play.google.com/store/apps/category/PRODUCTIVITY",
    #     "https://play.google.com/store/apps/category/FINANCE",
    #     "https://play.google.com/store/apps/category/GAME" # 也可以尝试基础的游戏分类
    # ]
    
    search_queries = [
        "AI",
        "人工智能",
        "Artificial Intelligence",
        "ChatGPT",
        "Bard",
        "智能助手",
        "AI工具",
        "AI Chatbot",
        "AI Assistant",
        "Image Generator AI",
        "文心一言",
        "讯飞星火"
    ]
    
    num_target_urls = 1000
    output_filename = 'google_play_ai_urls.txt' # 修改输出文件名为AI相关
    all_scraped_urls_across_searches = set() # 用于存储所有搜索抓取到的不重复URL

    print("开始抓取Google Play AI应用URL...")
    
    for query in search_queries:
        if len(all_scraped_urls_across_searches) >= num_target_urls:
            print(f"已达到目标 {num_target_urls} 个URL，停止抓取更多搜索关键词。")
            break
        
        print(f"正在处理搜索关键词: {query}")
        all_scraped_urls_across_searches = scrape_google_play_search_urls(
            query,
            num_urls_to_scrape=num_target_urls,
            all_scraped_urls=all_scraped_urls_across_searches
        )
        print(f"当前已抓取到 {len(all_scraped_urls_across_searches)} 个唯一URL。")
        time.sleep(random.uniform(5, 10)) # 在切换搜索关键词之间增加随机等待时间

    # 统一将所有抓取到的URL保存到文件
    with open(output_filename, 'w', encoding='utf-8') as f:
        for url in sorted(list(all_scraped_urls_across_searches)):
            f.write(url + '\n')
    print(f"已将 {len(all_scraped_urls_across_searches)} 个URL保存到 {output_filename}")
    
    print("抓取完成。")
    print(f"总共抓取到 {len(all_scraped_urls_across_searches)} 个URL。")
