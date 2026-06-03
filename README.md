# 🔌 智能 Python 依赖安装器

自动分析 Python 代码中的 import 语句，检测缺失的第三方库并一键安装。

## ✨ 功能

- **AST 解析** — 静态分析 `.py` 文件，提取所有 `import` 依赖
- **智能过滤** — 自动跳过 Python 标准库和项目本地模块
- **名实映射** — 内置 150+ 常见包名对照表（如 `PIL` → `pillow`、`cv2` → `opencv-python`）
- **批量安装** — 一键安装所有缺失依赖
- **支持拖拽** — 将 `.py` 文件/文件夹拖到脚本图标上即可

## 🚀 使用

```bash
# 分析并安装单个文件的依赖
python install_for.py my_script.py

# 分析并安装整个项目的依赖
python install_for.py ./my_project/

# 也可以直接把 .py 文件拖拽到 install_for.py 上
```

## 🔧 原理

```
.py 文件 → AST 解析 import 语句 → 过滤标准库 → 查表映射 pip 名 → 检测安装状态 → pip install
```

## 📄 许可证

MIT License
