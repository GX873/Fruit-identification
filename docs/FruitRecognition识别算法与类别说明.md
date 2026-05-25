# FruitRecognition 识别算法与可识别类别说明

## 一、算法概述

FruitRecognition 目录采用 **YOLO 目标检测** 进行水果/蔬菜识别（非分类网络），支持单图、批量、视频与摄像头。

- **模型结构**：YOLO（见 `FruitRecognition/models/`，如 `yolo.py`、`experimental.py`、`common.py`）。
- **权重文件**：`FruitRecognition/weights/fruit-best.pt`（PyTorch 格式）。
- **输入**：图像经 `letterbox` 缩放到 480×480（保持比例并 padding），BGR→RGB，归一化到 [0,1]，可选半精度。
- **推理**：前向得到预测框 → **NMS**（conf_thres=0.25, iou_thres=0.45）→ 得到每帧的检测框 (x1,y1,x2,y2, conf, cls)。
- **输出**：每个框对应一个类别索引 `cls`，通过 `model.names[cls]` 得到英文名，再经 `label_name.Chinese_name` 转为中文名。

## 二、可识别类别数量与名称

类别由 **权重文件** 和 **label_name** 共同决定。

### 1. 根目录 `label_name.py`（23 类，含蔬菜+水果）

当前 `FruitRecognition/label_name.py` 中 `Chinese_name` 共 **23 类**：

| 英文名 | 中文名 |
|--------|--------|
| Bitter melon | 苦瓜 |
| Brinjal | 茄子 |
| Cabbage | 卷心菜 |
| Calabash | 葫芦 |
| Capsicum | 辣椒 |
| Cauliflower | 花椰菜 |
| Garlic | 大蒜 |
| Ginger | 姜 |
| Green Chili | 青辣椒 |
| Lady finger | 秋葵 |
| Onion | 洋葱 |
| Potato | 土豆 |
| Sponge Gourd | 丝瓜 |
| Tomato | 番茄 |
| apple | 苹果 |
| banana | 香蕉 |
| cucumber | 黄瓜 |
| dragon fruit | 火龙果 |
| guava | 番石榴 |
| orange | 橙子 |
| oren | 柑橙 |
| pear | 梨 |
| pineapple | 菠萝 |
| sugar apple | 释迦果 |

即：**14 种蔬菜 + 9 种水果，共 23 类**。  
实际能识别多少类以 **`fruit-best.pt` 内 `model.names`** 为准；若权重为 8 类版本，则只识别 8 种。

### 2. FruitData 配置（8 类）

`FruitRecognition/FruitData/fruit.yaml` 中：

- **nc: 8**
- **names**: `['apple', 'banana', 'dragon fruit', 'guava', 'oren', 'pear', 'pineapple', 'sugar apple']`

对应 `FruitData/label_name.py` 的 8 类中文：苹果、香蕉、火龙果、番石榴、橙子、梨、菠萝、释迦果。

### 3. 结论

- 若使用 **FruitData 训练的 8 类权重**：可识别 **8 种水果**（苹果、香蕉、火龙果、番石榴、柑橙、梨、菠萝、释迦果）。
- 若使用 **23 类权重**（与根目录 `label_name.py` 一致）：可识别 **23 类**（上述 14 蔬菜 + 9 水果）。  
本系统在加载模型后，会使用 **权重内的 `model.names`** 并尽量映射到 `label_name.Chinese_name` 的中文名。

## 三、Flask 项目中的调用方式

- **入口**：`models/cnn_model.py` 的 `predict(image_input, session=None)`。
- **优先**：调用 `models/fruit_recognition_yolo.py`，使用 FruitRecognition 目录下的 YOLO 模型（`FruitRecognition/weights/fruit-best.pt`）进行识别；若可用且结果非“未知”，则直接返回 YOLO 的类别名与置信度。
- **回退**：若 FruitRecognition 不可用（无权重或导入失败），则使用本项目的轻量 CNN 或数据库中的默认类别。

YOLO 封装逻辑（预处理、NMS、取最高置信度框、中文名映射）见 `models/fruit_recognition_yolo.py`。

## 四、权重与依赖说明

- 将 YOLO 权重放在 **`FruitRecognition/weights/fruit-best.pt`**，Flask 识别模块才会使用 FruitRecognition 的 YOLO 模型。
- 运行前需安装 FruitRecognition 所需依赖（如 PyTorch、OpenCV、numpy 等）；若仅使用 Flask 的 CNN 回退逻辑，可不安装 PyQt5。
