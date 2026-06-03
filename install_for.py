"""
智能依赖安装器 — 分析 Python 文件，自动检测并安装缺失的第三方库。

用法:
  python install_for.py <目标文件或目录>
  python install_for.py ../focus_timer.py
  python install_for.py C:/project/

  也支持直接拖拽 .py 文件到本脚本上。

原理:
  1. AST 解析 -> 提取所有 import 语句
  2. 过滤标准库 -> 只保留第三方模块
  3. 映射 pip 名称 -> 处理名实不符的包（如 PIL->pillow）
  4. 检测安装状态 -> importlib.util.find_spec
  5. 一键安装缺失的 -> pip install
"""

import ast
import sys
import os
import subprocess
import importlib.util
from pathlib import Path

# ============================================================
# 导入名 -> pip 安装名 映射
# 很多包 import 的名字和 pip install 的名字不一样
# ============================================================
IMPORT_TO_PIP = {
    # 科学计算 / 数据处理
    "PIL":           "pillow",
    "cv2":           "opencv-python",
    "sklearn":       "scikit-learn",
    "skimage":       "scikit-image",
    "scipy":         "scipy",
    "numpy":         "numpy",
    "pandas":        "pandas",
    "matplotlib":    "matplotlib",
    "seaborn":       "seaborn",
    "plotly":        "plotly",
    "h5py":          "h5py",
    "tables":        "tables",
    "numba":         "numba",
    "sympy":         "sympy",
    "statsmodels":   "statsmodels",

    # Windows API
    "win32gui":      "pywin32",
    "win32api":      "pywin32",
    "win32com":      "pywin32",
    "win32process":  "pywin32",
    "win32clipboard":"pywin32",
    "win32event":    "pywin32",
    "win32file":     "pywin32",
    "win32pipe":     "pywin32",
    "win32security": "pywin32",
    "win32service":  "pywin32",
    "win32net":      "pywin32",
    "pythoncom":     "pywin32",
    "pywintypes":    "pywin32",

    # 网络 / 爬虫
    "requests":      "requests",
    "urllib3":       "urllib3",
    "bs4":           "beautifulsoup4",
    "BeautifulSoup": "beautifulsoup4",
    "lxml":          "lxml",
    "scrapy":        "scrapy",
    "selenium":      "selenium",
    "aiohttp":       "aiohttp",
    "httpx":         "httpx",
    "websocket":     "websocket-client",

    # Web 框架
    "flask":         "flask",
    "django":        "django",
    "fastapi":       "fastapi",
    "uvicorn":       "uvicorn",
    "tornado":       "tornado",
    "sanic":         "sanic",

    # 数据库
    "pymysql":       "pymysql",
    "mysql":         "mysql-connector-python",
    "psycopg2":      "psycopg2-binary",
    "sqlalchemy":    "sqlalchemy",
    "redis":         "redis",
    "pymongo":       "pymongo",
    "sqlite3":       None,  # 标准库
    "sqlite":        None,

    # GUI
    "tkinter":       None,
    "tk":            None,
    "PyQt5":         "pyqt5",
    "PyQt6":         "pyqt6",
    "PySide6":       "pyside6",
    "wx":            "wxpython",
    "kivy":          "kivy",

    # 工具 / 系统
    "psutil":        "psutil",
    "yaml":          "pyyaml",
    "toml":          "toml",
    "dotenv":        "python-dotenv",
    "click":         "click",
    "rich":          "rich",
    "tqdm":          "tqdm",
    "loguru":        "loguru",
    "pydantic":      "pydantic",
    "dateutil":      "python-dateutil",
    "tzdata":        "tzdata",
    "croniter":      "croniter",

    # 加密 / 安全
    "cryptography":  "cryptography",
    "jwt":           "pyjwt",
    "bcrypt":        "bcrypt",
    "paramiko":      "paramiko",
    "hashlib":       None,
    "ssl":           None,

    # 办公
    "openpyxl":      "openpyxl",
    "xlsxwriter":    "xlsxwriter",
    "docx":          "python-docx",
    "pptx":          "python-pptx",
    "pypdf":         "pypdf",
    "pdfplumber":    "pdfplumber",
    "reportlab":     "reportlab",

    # 测试
    "pytest":        "pytest",
    "unittest":      None,
    "mock":          None,

    # 异步
    "asyncio":       None,
    "anyio":         "anyio",

    # 其他常见
    "keyboard":      "keyboard",
    "mouse":         "mouse",
    "pynput":        "pynput",
    "pystray":       "pystray",
    "pillow":        "pillow",
    "pydub":         "pydub",
    "pygame":        "pygame",
    "playsound":     "playsound",
    "pythoncom":     "pywin32",
}


def get_stdlib_names() -> set:
    """获取当前 Python 版本的标准库模块名集合。"""
    if hasattr(sys, "stdlib_module_names"):
        return set(sys.stdlib_module_names)
    # Python 3.9 及以下：手动列举最常见的
    return {
        "abc", "aifc", "argparse", "array", "ast", "asynchat", "asyncio",
        "asyncore", "atexit", "audioop", "base64", "bdb", "binascii", "binhex",
        "bisect", "builtins", "bz2", "calendar", "cgi", "cgitb", "chunk",
        "cmath", "cmd", "code", "codecs", "codeop", "collections", "colorsys",
        "compileall", "concurrent", "configparser", "contextlib", "contextvars",
        "copy", "copyreg", "cProfile", "crypt", "csv", "ctypes", "curses",
        "dataclasses", "datetime", "dbm", "decimal", "difflib", "dis",
        "distutils", "doctest", "email", "encodings", "enum", "errno",
        "faulthandler", "fcntl", "filecmp", "fileinput", "fnmatch", "fractions",
        "ftplib", "functools", "gc", "getopt", "getpass", "gettext", "glob",
        "graphlib", "grp", "gzip", "hashlib", "heapq", "hmac", "html", "http",
        "idlelib", "imaplib", "imghdr", "imp", "importlib", "inspect", "io",
        "ipaddress", "itertools", "json", "keyword", "lib2to3", "linecache",
        "locale", "logging", "lzma", "mailbox", "mailcap", "marshal", "math",
        "mimetypes", "mmap", "modulefinder", "multiprocessing", "netrc", "nis",
        "nntplib", "numbers", "operator", "optparse", "os", "ossaudiodev",
        "pathlib", "pdb", "pickle", "pickletools", "pipes", "pkgutil",
        "platform", "plistlib", "poplib", "posix", "posixpath", "pprint",
        "profile", "pstats", "pty", "pwd", "py_compile", "pyclbr",
        "pydoc", "queue", "quopri", "random", "re", "readline", "reprlib",
        "resource", "rlcompleter", "runpy", "sched", "secrets", "select",
        "selectors", "shelve", "shlex", "shutil", "signal", "site", "smtpd",
        "smtplib", "sndhdr", "socket", "socketserver", "spwd", "sqlite3",
        "ssl", "stat", "statistics", "string", "stringprep", "struct",
        "subprocess", "sunau", "symtable", "sys", "sysconfig", "syslog",
        "tabnanny", "tarfile", "telnetlib", "tempfile", "termios", "test",
        "textwrap", "threading", "time", "timeit", "tkinter", "token",
        "tokenize", "trace", "traceback", "tracemalloc", "tty", "turtle",
        "turtledemo", "types", "typing", "unicodedata", "unittest", "urllib",
        "uu", "uuid", "venv", "warnings", "wave", "weakref", "webbrowser",
        "winreg", "winsound", "wsgiref", "xdrlib", "xml", "xmlrpc",
        "zipapp", "zipfile", "zipimport", "zlib", "_thread",
    }


# ============================================================
# AST 分析
# ============================================================

def extract_imports(file_path: str) -> list[str]:
    """解析 Python 文件，提取所有顶层 import 的模块名。"""
    try:
        source = Path(file_path).read_text(encoding="utf-8")
        tree = ast.parse(source)
    except SyntaxError as e:
        print(f"  [!] 语法错误，跳过: {file_path} ({e})")
        return []
    except Exception as e:
        print(f"  [!] 无法读取: {file_path} ({e})")
        return []

    modules = set()
    for node in ast.walk(tree):
        # import foo, bar.baz
        if isinstance(node, ast.Import):
            for alias in node.names:
                top = alias.name.split(".")[0]
                modules.add(top)

        # from foo.bar import baz
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                top = node.module.split(".")[0]
                modules.add(top)

    return sorted(modules)


def find_py_files(path: str) -> list[str]:
    """递归查找指定路径下的所有 .py 文件。"""
    p = Path(path)
    if p.is_file():
        return [str(p)] if p.suffix == ".py" else []
    if p.is_dir():
        return sorted(str(f) for f in p.rglob("*.py"))
    return []


# ============================================================
# 依赖分析
# ============================================================

def get_local_modules(py_files: list[str]) -> set:
    """从 .py 文件名中提取本地模块名集合。"""
    local = set()
    for f in py_files:
        stem = Path(f).stem  # 去掉 .py 后缀
        local.add(stem)
    return local


def analyze_deps(py_files: list[str]) -> dict:
    """
    分析所有 .py 文件的依赖。
    返回 {pip_name: {"imports": [...], "files": [...], "installed": bool}}
    """
    stdlib = get_stdlib_names()
    local_mods = get_local_modules(py_files)
    dep_map = {}  # pip_name -> info

    for f in py_files:
        imports = extract_imports(f)
        for mod in imports:
            # 跳过标准库
            if mod in stdlib:
                continue

            # 跳过本地模块（同名 .py 文件已存在于项目中）
            if mod in local_mods:
                continue

            # 获取 pip 名称
            pip_name = IMPORT_TO_PIP.get(mod, mod)

            # None 表示明确的标准库，跳过
            if pip_name is None:
                continue

            if pip_name not in dep_map:
                dep_map[pip_name] = {
                    "imports": set(),
                    "files": set(),
                    "installed": _check_installed(mod),
                }
            dep_map[pip_name]["imports"].add(mod)
            dep_map[pip_name]["files"].add(Path(f).name)

    # 将 set 转 list
    for info in dep_map.values():
        info["imports"] = sorted(info["imports"])
        info["files"] = sorted(info["files"])

    return dep_map


def _check_installed(import_name: str) -> bool:
    """检查模块是否可导入。"""
    return importlib.util.find_spec(import_name) is not None


# ============================================================
# 安装
# ============================================================

def install_packages(pip_names: list[str]) -> tuple[int, list[str]]:
    """批量安装 pip 包。返回 (成功数, 失败列表)。"""
    if not pip_names:
        return 0, []

    print(f"\n  正在安装 {len(pip_names)} 个包...\n")
    success = 0
    failed = []

    for i, name in enumerate(pip_names, 1):
        print(f"  [{i}/{len(pip_names)}] pip install {name} ...", end=" ", flush=True)
        try:
            subprocess.check_call(
                [sys.executable, "-m", "pip", "install", name, "--quiet"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            print("[v]")
            success += 1
        except subprocess.CalledProcessError:
            print("[X]")
            failed.append(name)

    return success, failed


# ============================================================
# UI
# ============================================================

def banner():
    print("""
+====================================================+
|       Smart Dependency Installer                   |
|       Analyze Python code -> detect -> install     |
+====================================================+
""")


def print_report(dep_map: dict):
    """打印依赖分析报告。"""
    if not dep_map:
        print("  [OK] 未检测到任何第三方依赖（仅使用 Python 标准库）\n")
        return

    installed = {k: v for k, v in dep_map.items() if v["installed"]}
    missing   = {k: v for k, v in dep_map.items() if not v["installed"]}

    print(f"  检测到 {len(dep_map)} 个第三方依赖")
    print(f"  +-- 已安装: {len(installed)} 个")
    print(f"  +-- 需安装: {len(missing)} 个\n")

    if installed:
        print("  【已安装】")
        for pip_name, info in installed.items():
            imports = ", ".join(info["imports"])
            srcs = ", ".join(info["files"][:3])
            if len(info["files"]) > 3:
                srcs += f" ... 等{len(info['files'])}个文件"
            print(f"    [v] {pip_name:<25}  (import {imports})")
            print(f"      {' ' * 25}  来源: {srcs}")
        print()

    if missing:
        print("  【需要安装】")
        for pip_name, info in missing.items():
            imports = ", ".join(info["imports"])
            srcs = ", ".join(info["files"][:3])
            print(f"    [X] {pip_name:<25}  (import {imports})")
            print(f"      {' ' * 25}  来源: {srcs}")
        print()


def main():
    banner()

    # 解析参数
    if len(sys.argv) < 2:
        print("用法:")
        print("  python install_for.py <目标文件或目录>")
        print("  python install_for.py my_script.py")
        print("  python install_for.py C:\\project\\\n")
        print("也支持将 .py 文件直接拖拽到本脚本图标上。\n")
        input("按回车键退出...")
        return

    target = sys.argv[1]
    target_path = Path(target)

    if not target_path.exists():
        print(f"  [X] 路径不存在: {target}\n")
        input("按回车键退出...")
        return

    # 查找 .py 文件
    py_files = find_py_files(str(target_path))
    if not py_files:
        print(f"  [X] 未找到 .py 文件: {target}\n")
        input("按回车键退出...")
        return

    print(f"  目标: {target}")
    print(f"  找到 {len(py_files)} 个 Python 文件\n")
    for f in py_files[:10]:
        print(f"    [*] {Path(f).name}")
    if len(py_files) > 10:
        print(f"    ... 还有 {len(py_files) - 10} 个文件")

    # 分析依赖
    print("\n" + "-" * 52)
    print("  正在分析 import 语句...\n")
    dep_map = analyze_deps(py_files)
    print_report(dep_map)

    # 安装缺失的
    missing = [k for k, v in dep_map.items() if not v["installed"]]
    if not missing:
        print("  [OK] 所有依赖已就绪，无需安装！\n")
        input("按回车键退出...")
        return

    print("-" * 52)
    answer = input(f"\n  确认安装以上 {len(missing)} 个包？[Y/n] ").strip().lower()
    if answer and answer != "y" and answer != "yes":
        print("  已取消。\n")
        input("按回车键退出...")
        return

    success, failed = install_packages(missing)

    # 再次验证
    print("\n-" * 52)
    print("  验证安装结果...\n")
    still_missing = []
    for pip_name in missing:
        # 找到对应的 import 名
        import_name = dep_map[pip_name]["imports"][0]
        if _check_installed(import_name):
            print(f"    [v] {pip_name}  — 安装成功")
        else:
            print(f"    [X] {pip_name}  — 安装失败")
            still_missing.append(pip_name)

    print("\n" + "=" * 52)
    if not still_missing:
        print("  [OK] 全部依赖安装完成！现在可以运行目标代码了。")
    else:
        print(f"  [!] {len(still_missing)} 个包安装失败，请手动尝试:")
        for p in still_missing:
            print(f"    pip install {p}")
    print("=" * 52 + "\n")

    input("按回车键退出...")


if __name__ == "__main__":
    main()
