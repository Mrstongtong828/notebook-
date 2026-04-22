import sys
import time
import os
import json
from playwright.sync_api import sync_playwright

# ================= 动态配置区 =================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(CURRENT_DIR, "config.json")

# 绝妙优化 1：自动在当前脚本目录下生成浏览器缓存，告别 E 盘硬编码！
CHROME_USER_DATA = os.path.join(CURRENT_DIR, "chrome_bot_profile")

def get_notebook_url():
    """读取或引导用户输入 NotebookLM 网址（终极严谨防呆版）"""
    config = {}
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            config = json.load(f)
            
    # 严格检查：必须是以 https:// 开头的有效网址
    if "NOTEBOOK_URL" in config and str(config["NOTEBOOK_URL"]).startswith("https://"):
        return config["NOTEBOOK_URL"]
    else:
        print("\n" + "="*50)
        print("🤖 机器人向导：首次配置 NotebookLM")
        print("="*50)
        url = ""
        # 死循环校验：只要不以 https:// 开头，就一直让他重新输入
        while not url.startswith("https://"):
            url = input("请粘贴您专属的 NotebookLM 知识库网址 (必须以 https:// 开头):\n").strip()
            # 去掉用户可能不小心复制带上的引号
            url = url.strip('"').strip("'")
            if not url.startswith("https://"):
                print("❌ 网址格式不对或为空，请确保网址以 https:// 开头！")
                
        config["NOTEBOOK_URL"] = url
        # 保存到共用的 config.json 中
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        return url
# ==============================================

def run(playwright, file_paths):
    # 绝妙优化 2：提前判断是否是第一次在当前电脑运行（看有没有缓存文件夹）
    is_first_run = not os.path.exists(CHROME_USER_DATA)
    
    # 获取目标网址
    NOTEBOOK_URL = get_notebook_url()
    
    print(f"🤖 浏览器机器人已上线！本次任务携带了 {len(file_paths)} 份机密文件。")
    
    browser = playwright.chromium.launch_persistent_context(
        user_data_dir=CHROME_USER_DATA,
        headless=False, 
        channel="chrome", 
        ignore_default_args=['--enable-automation'], 
        args=['--disable-blink-features=AutomationControlled'] 
    )
    
    page = browser.new_page()
    
    print(f"🌐 正在前往专属知识库...")
    page.goto(NOTEBOOK_URL)
    
    # =========================================================
    # 绝妙优化 3：【极其智能的首次登录检测】
    # =========================================================
    if is_first_run:
        print("\n" + "!"*55)
        print("🚨 首次运行检测：机器人需要获取您的 Google 身份！")
        print("🚨 请在弹出的浏览器中，尽快手动登录您的 Google 账号。")
        print("🚨 登录完成后无需任何操作，静静等待倒计时结束即可...")
        print("!"*55 + "\n")
        
        # 给同事 2 分钟的时间登录，并打印倒计时
        for i in range(120, 0, -1):
            sys.stdout.write(f"\r⏳ 登录倒计时: {i} 秒...")
            sys.stdout.flush()
            time.sleep(1)
        print("\n✅ 倒计时结束，身份已记录，以后将全自动运行！")
    else:
        # 如果不是第一次运行，就按老规矩只等 5 秒
        time.sleep(5) 
    # =========================================================
    
    try:
        print("🖱️ 第一步：检查是否需要唤醒菜单...")
        try:
            page.get_by_text("Add sources").click(timeout=3000)
            time.sleep(1.5)
        except:
            print("💡 菜单已就绪。")
        
        print(f"📂 第二步：拦截窗口，实施批量注入...")
        with page.expect_file_chooser() as fc_info:
            page.get_by_text("Upload files").click()
            
        file_chooser = fc_info.value
        file_chooser.set_files(file_paths)
        
        wait_time = 15 + (len(file_paths) * 4)
        print(f"✅ 文件已全部塞入通道！系统进入挂机等待状态，预计 {wait_time} 秒后撤退...")
        time.sleep(wait_time) 
        
    except Exception as e:
        print(f"❌ 上传过程出错啦: {e}")
        
    finally:
        print("🚪 任务完成，关闭浏览器。")
        browser.close()

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("⚠️ 警告：没有接收到要上传的文件路径！")
        sys.exit(1)
        
    upload_file_paths = sys.argv[1:] 
    
    with sync_playwright() as playwright:
        run(playwright, upload_file_paths)