import argparse
import os
import shutil
import sys

from PIL import Image, ImageOps
import pytesseract

IMAGE_EXTS = ('.png', '.jpg', '.jpeg')
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# 常见的 Tesseract 安装位置（按顺序查找）
TESSERACT_CANDIDATES = [
    '/opt/homebrew/bin/tesseract',   # macOS Apple Silicon (Homebrew)
    '/usr/local/bin/tesseract',      # macOS Intel (Homebrew) / 手动安装
    '/usr/bin/tesseract',            # Linux 发行版软件包
    r'C:\Program Files\Tesseract-OCR\tesseract.exe',        # Windows 默认
    r'C:\Program Files (x86)\Tesseract-OCR\tesseract.exe',
]


def find_tesseract():
    """依次检查环境变量 TESSERACT_CMD、PATH、常见安装路径，返回可执行文件路径或 None。"""
    env_cmd = os.environ.get('TESSERACT_CMD')
    if env_cmd:
        return env_cmd if os.path.isfile(env_cmd) else None
    on_path = shutil.which('tesseract')
    if on_path:
        return on_path
    for candidate in TESSERACT_CANDIDATES:
        if os.path.isfile(candidate):
            return candidate
    return None


def preprocess_image(png_path):
    img = Image.open(png_path).convert("RGBA")
    white_bg = Image.new("RGBA", img.size, "WHITE")
    white_bg.paste(img, (0, 0), img)
    white_bg = white_bg.convert("RGB")

    # 反色处理
    white_bg = ImageOps.invert(white_bg)

    return white_bg


def _erase_two_pixel_runs(img, vertical):
    """把长度恰好为 2 的白色像素段（干扰线）连同两侧各 2 个像素涂黑。

    长度 >= 3 的白色段视为文字笔画，保持不变。
    所有写入都限制在图像范围内（旧版在边缘处会越界或因负索引回绕到对侧）。
    """
    pixels = img.load()
    width, height = img.size
    outer, length = (width, height) if vertical else (height, width)

    def get(o, k):
        return pixels[o, k] if vertical else pixels[k, o]

    def put(o, k):
        if vertical:
            pixels[o, k] = BLACK
        else:
            pixels[k, o] = BLACK

    for o in range(outer - 1, -1, -1):
        k = 0
        while k < length:
            if get(o, k) != WHITE:
                k += 1
                continue
            start = k
            while k < length and get(o, k) == WHITE:
                k += 1
            if k - start == 2:
                for j in range(max(start - 2, 0), min(start + 3, length)):
                    put(o, j)

    return img


def remove_vertical_white_pixels(img):
    """逐列扫描，去除竖直方向上恰好 2 像素宽的白色段。"""
    return _erase_two_pixel_runs(img, vertical=True)


def remove_horizontal_white_pixels(img):
    """逐行扫描，去除水平方向上恰好 2 像素宽的白色段。"""
    return _erase_two_pixel_runs(img, vertical=False)


def process_image(input_path, output_path=None):
    # 图像预处理：添加白色背景并反色
    img = preprocess_image(input_path)

    # 去除垂直方向的连续白色像素点
    img = remove_vertical_white_pixels(img)

    # 去除水平方向的连续白色像素点
    img = remove_horizontal_white_pixels(img)

    if output_path:
        img.save(output_path)
    return img


def read_image(img):
    """对 PIL 图像（或图片路径）做 OCR，只识别大写字母。"""
    if isinstance(img, (str, os.PathLike)):
        img = Image.open(img)
    custom_config = r'--oem 3 --psm 8 -c tessedit_char_whitelist=ABCDEFGHIJKLMNOPQRSTUVWXYZ'
    captcha_text = pytesseract.image_to_string(img, config=custom_config)
    return captcha_text.strip()


def unique_path(output_dir, stem, ext='.png'):
    path = os.path.join(output_dir, f"{stem}{ext}")
    counter = 1
    while os.path.exists(path):
        path = os.path.join(output_dir, f"{stem}_{counter}{ext}")
        counter += 1
    return path


def process_and_read_captcha(input_image_path, output_dir):
    """识别一张验证码；识别成功则把原图以识别结果命名复制到 output_dir。"""
    try:
        cleaned_img = process_image(input_image_path)
        captcha_text = read_image(cleaned_img)
    except Exception as e:
        print(f"处理图片 {input_image_path} 时出错: {e}")
        return None

    if captcha_text:
        ext = os.path.splitext(input_image_path)[1].lower() or '.png'
        shutil.copyfile(input_image_path, unique_path(output_dir, captcha_text, ext))
    return captcha_text


def process_all_captchas(input_dir, output_dir):
    os.makedirs(output_dir, exist_ok=True)

    results = {}
    for filename in sorted(os.listdir(input_dir)):
        if not filename.lower().endswith(IMAGE_EXTS):
            continue
        captcha_text = process_and_read_captcha(os.path.join(input_dir, filename), output_dir)
        if captcha_text:
            results[filename] = captcha_text
        else:
            print(f"文件 {filename} 识别结果为空")

    return results


def parse_args(argv=None):
    parser = argparse.ArgumentParser(description="用 Tesseract 批量识别验证码，并以识别结果重命名")
    parser.add_argument('--input', default=os.path.join(os.getcwd(), 'saved_captcha'),
                        help="原始验证码目录（默认 ./saved_captcha）")
    parser.add_argument('--output', default=os.path.join(os.getcwd(), 'processed_captcha'),
                        help="输出目录（默认 ./processed_captcha）")
    parser.add_argument('--tesseract', default=None,
                        help="tesseract 可执行文件路径（默认自动查找，也可用环境变量 TESSERACT_CMD）")
    return parser.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    input_dir, output_dir = args.input, args.output

    # 检查输入目录是否存在
    if not os.path.exists(input_dir):
        os.makedirs(input_dir)
        print(f"已创建输入目录: {input_dir}")
        print("请将验证码图片放入 saved_captcha 文件夹中后再运行程序")
        return 1

    # 检查输入目录是否为空
    if not any(f.lower().endswith(IMAGE_EXTS) for f in os.listdir(input_dir)):
        print("saved_captcha 文件夹中没有图片文件！")
        print("请添加图片后再运行程序")
        return 1

    # 检查 Tesseract 是否已安装
    tesseract_path = args.tesseract or find_tesseract()
    if not tesseract_path or not os.path.isfile(tesseract_path):
        print("错误：未找到 Tesseract-OCR！")
        print("macOS: brew install tesseract；Linux: apt install tesseract-ocr；")
        print("Windows: https://github.com/UB-Mannheim/tesseract/wiki")
        print("也可以用 --tesseract 或环境变量 TESSERACT_CMD 指定路径")
        return 1
    pytesseract.pytesseract.tesseract_cmd = tesseract_path

    print(f"使用 Tesseract: {tesseract_path}")
    print("开始处理验证码...")
    results = process_all_captchas(input_dir, output_dir)

    print("\n处理完成！结果如下：")
    for original_name, recognized_text in results.items():
        print(f"原文件: {original_name} -> 识别结果: {recognized_text}")

    print(f"\n处理后的文件已保存到: {output_dir}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
