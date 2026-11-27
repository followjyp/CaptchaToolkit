import argparse
import base64
import os
import re
import sys
import time

from selenium import webdriver
from selenium.common.exceptions import WebDriverException
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.wait import WebDriverWait

CAPTCHA_SELECTOR = ".box_certification .captcha .api #captchaImg"
RELOAD_ID = "btnReload"


def next_index(save_dir):
    """返回下一个可用的文件编号，避免覆盖上一次采集的图片。"""
    nums = [int(m.group(1)) for f in os.listdir(save_dir)
            if (m := re.fullmatch(r"(\d+)\.png", f))]
    return max(nums, default=0) + 1


def connect(port):
    chrome_options = Options()
    # 连接到手动启动的 Chrome 实例（需带 --remote-debugging-port 启动）
    chrome_options.add_experimental_option("debuggerAddress", f"127.0.0.1:{port}")
    driver = webdriver.Chrome(options=chrome_options)
    driver.implicitly_wait(0)  # 统一使用显式等待
    return driver


def switch_to_captcha_window(driver):
    """在所有窗口中找到显示验证码的那个（购票弹窗通常是单独窗口）。"""
    for handle in driver.window_handles:
        driver.switch_to.window(handle)
        if driver.find_elements(By.CSS_SELECTOR, CAPTCHA_SELECTOR):
            return handle
    return None


def save_captcha(driver, save_dir, index, timeout=10):
    img = WebDriverWait(driver, timeout).until(
        EC.presence_of_element_located((By.CSS_SELECTOR, CAPTCHA_SELECTOR))
    )
    src = img.get_attribute("src") or ""
    if not src.startswith("data:image"):
        print(f"验证码图片源格式不正确: {src[:60]}")
        return None

    path = os.path.join(save_dir, f"{index}.png")
    with open(path, "wb") as f:
        f.write(base64.b64decode(src.split(",", 1)[1]))
    print(f"验证码图片已保存: {path}")
    return src


def reload_captcha(driver, old_src, timeout=10):
    WebDriverWait(driver, timeout).until(EC.element_to_be_clickable((By.ID, RELOAD_ID))).click()
    # 等待图片真的换了，避免保存到重复图片
    try:
        WebDriverWait(driver, timeout).until(
            lambda d: d.find_element(By.CSS_SELECTOR, CAPTCHA_SELECTOR).get_attribute("src") != old_src
        )
    except WebDriverException:
        print("刷新后验证码图片未变化")


def parse_args(argv=None):
    p = argparse.ArgumentParser(description="从已打开的 Chrome 购票弹窗中采集验证码图片")
    p.add_argument("--count", type=int, default=200, help="采集张数（默认 200）")
    p.add_argument("--batch", type=int, default=10,
                   help="每批刷新次数，之后暂停（网站连续刷新约 12 次会弹窗警告，默认 10）")
    p.add_argument("--pause", type=float, default=30, help="每批之间暂停秒数（默认 30）")
    p.add_argument("--delay", type=float, default=0.5, help="每次刷新之间的间隔秒数（默认 0.5）")
    p.add_argument("--port", type=int, default=9222, help="Chrome 远程调试端口（默认 9222）")
    p.add_argument("--out", default=os.path.join(os.getcwd(), "saved_captcha"),
                   help="保存目录（默认 ./saved_captcha）")
    p.add_argument("--yes", action="store_true", help="不等待回车，直接开始")
    return p.parse_args(argv)


def main(argv=None):
    args = parse_args(argv)
    os.makedirs(args.out, exist_ok=True)

    try:
        driver = connect(args.port)
    except WebDriverException as e:
        print(f"无法连接到 Chrome（端口 {args.port}）。请确认 Chrome 已用 "
              f"--remote-debugging-port={args.port} 和独立的 --user-data-dir 启动。\n{e.msg}")
        return 1
    print("已连接 Chrome，窗口句柄：", driver.window_handles)

    if not args.yes:
        input("请在浏览器中打开购票弹窗并确认验证码已显示，然后按回车开始采集")

    if not switch_to_captcha_window(driver):
        print("没有找到包含验证码的窗口，请确认购票弹窗已打开")
        return 1
    print("切换到的窗口句柄：", driver.current_window_handle)

    index = next_index(args.out)
    saved = failures = 0
    try:
        while saved < args.count:
            src = save_captcha(driver, args.out, index)
            if src:
                index += 1
                saved += 1
                failures = 0
            else:
                failures += 1
                if failures >= 5:
                    print("连续 5 次未取到有效验证码，停止采集")
                    return 1
            if saved >= args.count:
                break
            time.sleep(args.delay)
            reload_captcha(driver, src)
            # 由于连续刷新约 12 次会弹窗警告，每批之后暂停
            if src and args.batch and saved % args.batch == 0:
                print(f"已采集 {saved} 张，暂停 {args.pause:g} 秒…")
                time.sleep(args.pause)
    except KeyboardInterrupt:
        print("\n用户中断")
    except WebDriverException as e:
        print(f"发生错误: {e.msg}")
        return 1
    finally:
        print(f"本次共采集 {saved} 张，保存在 {args.out}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
