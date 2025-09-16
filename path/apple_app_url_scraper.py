import requests
import json
import os

def scrape_apple_app_urls(search_term='AI', country_code='cn', limit=100, file_name="apple_ai_app_urls.txt"):
    base_url = "https://itunes.apple.com/search"
    params = {
        'term': search_term,
        'country': country_code,
        'media': 'software',
        'limit': limit
    }
    print(f"正在从iTunes Search API抓取Apple App Store应用URL，搜索关键词: '{search_term}'，国家代码: '{country_code}'，数量: {limit}")

    try:
        response = requests.get(base_url, params=params, timeout=30)
        response.raise_for_status() # Raises HTTPError for bad responses (4xx or 5xx)
        
        # 调试输出
        print(f"API 响应状态码: {response.status_code}")
        print(f"API 响应文本 (前500字符): {response.text[:500]}...")

        data = response.json()

        app_urls = []
        if 'results' in data:
            for result in data['results']:
                try:
                    link = result['trackViewUrl']
                    app_urls.append(link)
                except KeyError as ke:
                    print(f"警告: 无法从应用条目中提取链接。缺少键: {ke}。应用条目示例: {result.keys()}")
                    continue
        
        if app_urls:
            with open(file_name, 'w', encoding='utf-8') as file:
                for url in app_urls:
                    file.write(url + '\n')
            print(f"成功获取 {len(app_urls)} 个Apple App Store应用URL并保存到 '{file_name}' 文件中。")
        else:
            print("未找到任何Apple App Store应用URL。")

    except requests.exceptions.RequestException as e:
        print(f"请求iTunes Search API失败: {e}")
    except json.JSONDecodeError:
        print("无法解析API响应为JSON。")
    except Exception as e:
        print(f"发生未知错误: {e}")

if __name__ == "__main__":
    # 您可以根据需要修改搜索关键词、国家代码和数量
    scrape_apple_app_urls(search_term='AI', country_code='cn', limit=100, file_name="apple_ai_app_urls.txt")
