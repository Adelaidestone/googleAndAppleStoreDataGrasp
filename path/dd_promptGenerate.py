import os
import base64
import time
from pathlib import Path
from dashscope import MultiModalConversation
import dashscope
from datetime import datetime
from tenacity import retry, stop_after_attempt, wait_exponential

# 新增：速率限制配置
RATE_LIMIT_DELAY = 3 # 每次API调用后等待2秒（可根据API限制调整）
MAX_RETRIES = 3       # 最大重试次数
RETRY_DELAY = 2       # 初始重试等待时间（秒）

# 原有配置参数
PROMPT_TEMPLATE_FILE = "prompt_we_need/notEquel.txt"
INPUT_IMAGE_DIR = "input_images"
OUTPUT_PROMPT_DIR = "generated_prompts"
SUPPORTED_EXTS = {"jpg", "jpeg", "png", "bmp"}
dashscope.api_key = "sk-151c702255f844e0a1b17d2efc03fe64"

def read_prompt_template():
    template_path = Path(PROMPT_TEMPLATE_FILE)
    if not template_path.exists():
        raise FileNotFoundError(f"提示词模板文件 {template_path} 不存在")
    with open(template_path, "r", encoding="utf-8") as f:
        return f.read().strip()

def image_to_base64(image_path):
    with open(image_path, "rb") as f:
        base64_data = base64.b64encode(f.read()).decode("utf-8")
    return f"data:image/{image_path.suffix[1:]};base64,{base64_data}"

@retry(stop=stop_after_attempt(MAX_RETRIES), wait=wait_exponential(multiplier=1, min=RETRY_DELAY, max=10))
def generate_prompt_for_image(image_path):
    prompt_template = read_prompt_template()
    messages = [
        {
            "role": "user",
            "content": [
                {"image": image_to_base64(image_path)},
                {"text": prompt_template}
            ]
        }
    ]
    response = MultiModalConversation.call(
        model='llama-4-scout-17b-16e-instruct',  ##llama-4-maverick-17b-128e-instruct
        messages=messages,
        api_key=dashscope.api_key
    )
    if response.status_code == 200 and response.output:
        return response.output.choices[0].message.content[0].get("text", "").strip()
    raise Exception(f"API调用失败：{response.message}")  # 触发重试

def batch_generate_prompts():
    input_dir = Path(INPUT_IMAGE_DIR)
    output_dir = Path(OUTPUT_PROMPT_DIR)
    input_dir.mkdir(exist_ok=True)
    output_dir.mkdir(exist_ok=True)

    image_files = [f for f in input_dir.iterdir() if f.suffix.lower().strip(".") in SUPPORTED_EXTS]
    if not image_files:
        print(f"错误：输入目录 {input_dir} 中无支持的图片文件（支持格式：{SUPPORTED_EXTS}）")
        return

    success_count = 0
    for idx, img_file in enumerate(image_files, 1):
        print(f"[{idx}/{len(image_files)}] 正在处理图片：{img_file.name}")
        try:
            prompt = generate_prompt_for_image(img_file)
            if prompt:
                prompt_filename = f"{img_file.stem}.txt"
                prompt_path = output_dir / prompt_filename
                with open(prompt_path, "w", encoding="utf-8") as f:
                    f.write(prompt)
                success_count += 1
                print(f"成功保存prompt至：{prompt_path}")
            time.sleep(RATE_LIMIT_DELAY)  # 添加速率限制延迟
        except Exception as e:
            print(f"警告：图片 {img_file.name} 处理失败（已重试{MAX_RETRIES}次）：{str(e)}")

    print(f"处理完成！总图片数：{len(image_files)}，成功生成提示词数：{success_count}")

if __name__ == '__main__':
    batch_generate_prompts()