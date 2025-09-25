# 塔罗牌预测小游戏

本项目包含：

- 网页版塔罗抽卡小游戏（可视化展示图片与详细牌义）。
- 自动下载脚本：下载78张韦特塔罗（Rider–Waite）牌面图与牌义数据。

## 使用方法

1) 安装 Python 3（如果尚未安装）。

2) 在项目根目录运行以下脚本，先下载牌义数据，再下载图片：

```bash
python scripts/download_tarot_meanings.py
python scripts/download_tarot_images.py
```

脚本会在 `data/` 目录生成 `cards_en.json`，在 `images/` 目录下载图片并生成 `images/index.json`（英文牌名 -> 本地图片文件名 映射）。

3) 启动本地静态服务器（用于在浏览器中加载 JSON 与图片）：

```bash
python scripts/serve.py
```

然后在浏览器访问：`http://localhost:8000/web/`

## 说明

- 牌义数据来源于开源数据仓库（英文）。UI 为中文，牌义内容当前显示英文（需离线环境下可靠）。如需中文牌义，可后续替换 `data/cards_en.json` 为中文数据格式一致的文件，或在 `web/main.js` 中做本地化处理。
- 图片下载脚本默认尝试从 Wikimedia Commons 的 Rider–Waite 分类中抓取原图，并根据牌名进行匹配与重命名，保存为规范化文件名，便于前端引用。



