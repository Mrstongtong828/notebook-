import time
import os
import subprocess
import json
import threading
import shutil # 引入文件移动库，用于归档
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler


# ================= 动态配置区 =================
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
RPA_SCRIPT = os.path.join(CURRENT_DIR, "notebooklm_rpa.py")
CONFIG_FILE = os.path.join(CURRENT_DIR, "config.json")
# =============================================

pending_files = set() 
timer = None
WAIT_TIME = 10 

def load_or_create_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    else:
        print("\n" + "="*50)
        print("🌟 欢迎使用全自动文献监控系统 (首次运行初始化)")
        print("="*50)
        watch_dir = input("请粘贴您想要监控的文件夹路径: ").strip().strip('"').strip("'")
        config = {"WATCH_DIR": watch_dir}
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=4, ensure_ascii=False)
        return config

def process_batch():
    global pending_files
    if not pending_files:
        return
    
    files_to_upload = list(pending_files)
    pending_files.clear() 
    
    print(f"\n=========================================")
    print(f"📦 采样结束！本波共收集到 {len(files_to_upload)} 个文件。")
    print(f"🚀 正在呼叫 RPA 机器人执行【批量上传】...")
    print(f"=========================================\n")
    
    # 1. 执行上传脚本
    # subprocess.run 会等待脚本运行结束
    result = subprocess.run(["python", RPA_SCRIPT] + files_to_upload)

    # 2. 上传完成后执行归档 
    # 只有当 RPA 脚本正常退出（returncode 为 0）时才移动文件
    if result.returncode == 0:
        archive_files(files_to_upload)
    else:
        print("⚠️ RPA 脚本运行可能异常，本次文件将保留在原处，等待下次尝试。")

def archive_files(file_list):
    """将已处理的文件移动到 '已处理归档' 文件夹"""
    config = load_or_create_config()
    # 在监控目录下创建一个子文件夹
    processed_dir = os.path.join(config.get("WATCH_DIR"), "已处理归档")
    
    if not os.path.exists(processed_dir):
        os.makedirs(processed_dir)

    print(f"📂 正在进行归档整理...")
    for file_path in file_list:
        if os.path.exists(file_path):
            file_name = os.path.basename(file_path)
            target_path = os.path.join(processed_dir, file_name)
            
            # 如果归档文件夹里已经有同名文件了（处理重名冲突）
            if os.path.exists(target_path):
                timestamp = time.strftime("%H%M%S")
                target_path = os.path.join(processed_dir, f"副本_{timestamp}_{file_name}")
            
            try:
                shutil.move(file_path, target_path)
                print(f"✅ 已移至归档: {os.path.basename(target_path)}")
            except Exception as e:
                print(f"❌ 归档文件 {file_name} 时出错: {e}")
    print("✨ 监控文件夹已清空，准备接收下一波任务。")

class NewFileHandler(FileSystemEventHandler):
    def on_created(self, event):
        global timer
        # 排除掉归档文件夹自身，防止监控程序自己产生的移动操作再次触发自己
        if not event.is_directory and event.src_path.endswith(".pdf") and "已处理归档" not in event.src_path:
            print(f"✨ 发现新文献落地: {os.path.basename(event.src_path)}")
            pending_files.add(event.src_path)
            
            if timer is not None:
                timer.cancel()
            
            print(f"⏳ 正在等待后续文件同步... ({WAIT_TIME}秒后发车)")
            timer = threading.Timer(WAIT_TIME, process_batch)
            timer.start()

if __name__ == "__main__":
    config = load_or_create_config()
    watch_dir = config.get("WATCH_DIR")

    if not os.path.exists(watch_dir):
        os.makedirs(watch_dir)
        
    event_handler = NewFileHandler()
    observer = Observer()
    observer.schedule(event_handler, watch_dir, recursive=False)
    observer.start()
    
    print(f"🌟 自动归档版监控服务已启动！")
    print(f"📍 监控路径: {watch_dir}")
    print(f"📥 处理成功后的文件将自动移入子文件夹: 已处理归档")

    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        observer.stop()
    observer.join()