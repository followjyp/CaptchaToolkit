# 验证码采集与简易识别工具

这是一个针对 Melon Ticket - Global 网站的验证码自动采集和简易识别工具集。本工具包含两个主要功能模块：验证码采集和识别。  
本项目适用于快速构建验证码数据集，如需相应验证码的深度学习解决方案，请参考 [CapthcaDL](https://github.com/lstrhsu/CaptchaDL)。

![验证码预览](https://github.com/lstrhsu/MyHost/blob/main/pics/captcha_130.png)

## 目录结构
```
├── collect_captcha.py  # 验证码采集脚本
├── quick_ocr.py        # 验证码识别脚本
├── requirements.txt    # 项目依赖文件
├── tests/              # pytest 测试（不需要访问网站）
├── saved_captcha/      # 验证码图片保存目录
└── processed_captcha/  # 识别后的验证码保存目录
```

## 安装步骤

#### 1. 安装 Python 依赖
```bash
pip install -r requirements.txt
```

#### 2. 安装 Tesseract-OCR

`quick_ocr.py` 会自动查找 Tesseract（环境变量 `TESSERACT_CMD` → `PATH` → 常见安装路径）。如果装在其他位置，可用 `--tesseract /路径/tesseract` 指定。

Windows:
- 下载并安装 [Tesseract-OCR](https://github.com/UB-Mannheim/tesseract/wiki)
- 默认安装路径为：`C:\Program Files\Tesseract-OCR\`


macOS:
- 使用 Homebrew 安装：
  ```bash
  brew install tesseract
  ```
- 安装路径为 `/opt/homebrew/bin/tesseract`（Apple Silicon）或 `/usr/local/bin/tesseract`（Intel）

## 使用说明

#### 1. 启动 Chrome 浏览器
在终端中运行以下命令：

Windows:
```bash
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222 --user-data-dir="C:\chrome-captcha-profile"
```

macOS:
```bash
"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --remote-debugging-port=9222 --user-data-dir="$HOME/chrome-captcha-profile"
```
请注意：
- **从 Chrome 136 起，`--user-data-dir` 指向 Chrome 默认资料目录时 `--remote-debugging-port` 会被忽略。** 请使用单独的目录（如 `~/chrome-captcha-profile` / `C:\chrome-captcha-profile`），并在该资料中重新登录一次。
- 运行命令前先关闭正在使用该资料目录的 Chrome
- 如果 Chrome 安装在其他位置，请相应修改路径

进入Chrome浏览器，打开Melon Ticket - Global 网站，登陆并进入到购票弹窗页面，确保验证码图片可以正常显示。如下所示：

![购票弹窗](https://github.com/lstrhsu/MyHost/blob/main/pics/melon_popup.png)

#### 2. 采集验证码（collect_captcha.py）
运行采集脚本：
```bash
python collect_captcha.py
```
脚本会自动：
- 连接到已打开的 Chrome 浏览器
- 创建 saved_captcha 文件夹（如果不存在）
- 等待用户按回车键开始采集
- 找到显示验证码的窗口
- 自动采集 200 张验证码图片（每 10 张暂停 30 秒，因为网站连续刷新约 12 次会弹窗警告）
- 图片将保存在 saved_captcha 文件夹中，编号接着已有文件往下排，不会覆盖之前的图片

可选参数：`--count`、`--batch`、`--pause`、`--delay`、`--port`、`--out`、`--yes`（见 `python collect_captcha.py -h`）。

#### 3. 识别验证码（quick_ocr.py）
运行识别脚本：
```bash
python quick_ocr.py
```
脚本会自动：
   - 检查必要的目录和 Tesseract 安装
   - 读取 saved_captcha 中的图片
   - 对每张图片进行预处理和 OCR 识别
   - 将识别结果作为文件名，保存原图到 processed_captcha 文件夹

可选参数：`--input`、`--output`、`--tesseract`（见 `python quick_ocr.py -h`）。

## 文件说明

#### collect_captcha.py
- 功能：自动采集验证码图片
- 工作流程：
  1. 连接到已打开的 Chrome 浏览器
  2. 等待用户确认开始采集
  3. 循环采集验证码图片
  4. 自动点击刷新按钮获取新的验证码
  5. 将图片保存到 saved_captcha 文件夹

#### quick_ocr.py
- 功能：识别验证码图片并重命名
- 工作流程：
  1. 读取 saved_captcha 中的图片
  2. 对图片进行预处理（添加白色背景、反色、去除 2 像素干扰线）
  3. 使用 Tesseract-OCR 识别文字
  4. 将原图以识别结果命名保存到 processed_captcha 文件夹

## 注意事项

#### 运行环境要求：
- Python 3.10 或更高版本（Selenium 4.54 的要求）
- Chrome 浏览器（已用 Chrome 158 测试；Selenium Manager 会自动下载匹配的 ChromeDriver）
- Windows、macOS 或 Linux

#### 常见问题：
- 如果提示 "未找到 Tesseract-OCR"，请检查安装路径
- 如果无法连接 Chrome，请确认浏览器已正确启动
- 受限于OCR识别准确率，部分图片需要人工核查

#### 文件夹说明：
- saved_captcha：存放原始验证码图片
- processed_captcha：存放识别后的图片（使用识别文本命名）


## 运行测试
```bash
pip install -r requirements-dev.txt
python -m pytest tests
```
测试只使用合成图片；未安装 Tesseract 时会跳过端到端 OCR 测试。

## 免责声明
本工具仅供教育和研究目的使用。用户应遵守网站的服务条款以及相关法律法规。作者不对工具的滥用或使用后可能产生的任何后果负责。

如有问题或建议，请提交 Issue。
