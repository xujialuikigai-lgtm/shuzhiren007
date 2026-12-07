# 在 M5 Max 64 GB 上训练数字人的脸部 LoRA

在目标 Mac 上用 MFLUX 0.24.0 和 FLUX.2 Klein Base 4B 训练静态人物，再用 ComfyUI 测换装、换景和远景。场景模型和视频模型可独立选择。这份交接包已核对配置、素材及导出路径，实际训练速度、显存峰值和人物相似度要在目标机测量。

## 已确认的人物

![五角度对照，从画面左侧到画面右侧](../../image/approved-views/contact-sheet.jpg)

方向按鼻尖在画面中朝哪边命名。45°、90°表示目标视角，实际生成角度为近似值。

| 原尺寸文件 | 来源与作用 |
| --- | --- |
| [正脸](../../image/approved-views/front.png) | 真人正脸局部换发型并调色。五官、脸型、发际线与柔光黑色后梳发型的造型基准。 |
| [朝左斜侧](../../image/approved-views/left-three-quarter.png) | AI 生成并获认可。参考转头时眉眼、脸颊和下颌的整体观感；朝左有真人斜侧照辅助比对。 |
| [朝右斜侧](../../image/approved-views/right-three-quarter.png) | AI 生成并获认可。用于右转的造型对照，右侧具体轮廓仍待真人照校准。 |
| [朝左侧面](../../image/approved-views/left-profile.png) | AI 生成并获认可。观察鼻尖、嘴唇、下巴的相对位置。 |
| [朝右侧面](../../image/approved-views/right-profile.png) | AI 生成并获认可。观察侧脸外轮廓、耳位及后脑发型。 |

第一版以实拍学习身份，以上五图用于造型验收。短测会单独借用已确认正脸来验证技术流程。造型对照图、手部裁切图与整张合照拼图均放在正式训练目录之外。

## 按顺序执行

**两台机器的分工**：本机提供下表中的资料。所有安装、训练、导出和出图操作都在另一台 **M5 Max、64 GB** 上执行。

| 需要的资料 | 怎么取得 | 什么时候用 |
| --- | --- | --- |
| 方案、配置、导出脚本、五张确认图 | 第 1 步从 GitHub 下载 | 短测、导出和造型对照 |
| `M5-Max-实拍起步包.zip` | 从本机项目的 `output/` 目录通过隔空投送或 U 盘传到 M5 Max，放入「下载」 | 第 5 步真人试训；它单独交付 |
| ComfyUI 和 Klein 4B Base 模板 | 使用目标机已有的 ComfyUI；首次配置可打开[官方工作流](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/image_flux2_klein_text_to_image.json)，按模板提示下载模型 | 第 4 步验证训练结果能否接入现有出图流程 |

### 第 1 步 · 下载项目，确认终端所在目录

在 M5 Max 打开「终端」。**首次下载**时运行：

```sh
git clone https://github.com/xujialuikigai-lgtm/shuzhiren007.git
cd shuzhiren007/training/m5-max
```

**已有仓库**时，在仓库根目录运行 `git pull --ff-only`，再运行 `cd training/m5-max`。两条路径任选一条。运行 `pwd` 和 `ls README.md smoke.json pilot.json export_comfy.py`；路径以 `training/m5-max` 结尾、四个文件都存在，就可以继续。后面的命令都从这个目录运行。

### 第 2 步 · 安装训练工具，确认能用苹果 GPU

使用原生 arm64 终端。先运行 `uv --version`；若提示找不到命令，已安装 Homebrew 的机器可以运行 `brew install uv`，也可以按 [uv 官方安装说明](https://docs.astral.sh/uv/getting-started/installation/) 安装。

```sh
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python 'mflux==0.24.0'
.venv/bin/python -c 'import platform, mlx.core as mx; print(platform.machine(), mx.default_device(), mx.metal.is_available())'
```

前两行创建项目专用环境并安装指定版本。最后一行预期显示 `arm64`、GPU 设备和 `True`。若显示 `x86_64`，切回原生终端并重新创建环境。模型首次运行还需联网下载，请留出模型缓存和检查点的磁盘空间。

### 第 3 步 · 用一张正脸跑 20 步，验证训练能完成

以下前三行准备一组「图＋同名文字」；`szr007person` 是后续出图使用的人物代号。`--dry-run` 只检查配置与数据路径。通过后再执行最后一行，在目标机开始短测。

```sh
mkdir -p smoke-data
cp ../../image/approved-views/front.png smoke-data/front.png
echo 'Portrait of szr007person, front view, swept-back black hair, gray vest, white shirt and striped blue tie, white background.' > smoke-data/front.txt
.venv/bin/mflux-train --config smoke.json --dry-run
.venv/bin/mflux-train --config smoke.json
```

[短测配置](smoke.json)使用单图、20 轮、batch 1、最长边 512、8 位底模、rank 16 和梯度检查点。执行 `find runs -name '*_checkpoint.zip'`，应能找到本次第 10、20 步的 ZIP。记下下载完成后的每步耗时、内存压力和实际输出目录。短测验收的是训练与导出流程，人物相似度在第 7 步判断。

### 第 4 步 · 把短测权重接进 ComfyUI

1. 在终端运行下方命令。输入是 MFLUX 的检查点 ZIP，输出是 ComfyUI 使用的权重文件。示例路径对应第一次运行；重跑时按第 3 步查到的实际路径替换，并给新导出文件换名。
2. 在 Finder 把导出的文件复制到**这次启动的 ComfyUI** 的 `models/loras/` 目录，刷新模型列表或重启 ComfyUI。
3. 打开 Klein 文生图模板，选择 **FLUX.2 Klein 4B Base**。沿扩散模型加载器的 `MODEL` 输出插入 **Load LoRA (Model Only)** 节点，再把节点的 `MODEL` 输出接回原采样分支。选择刚复制的文件。
4. 用第 7 步的「正脸换装」提示词，固定种子 42，把生成后的种子控制设为 `fixed`。分别用强度 0、1 各生成一次。通过标准是两次均成功出图，控制台没有未匹配的 LoRA 权重，并且启用权重对同种子输出产生影响。若两次图完全相同，先检查节点是否接入正在运行的分支、是否选对权重，再开始真人试训。

```sh
.venv/bin/python export_comfy.py runs/smoke/checkpoints/0000020_checkpoint.zip exports/szr007-smoke-20.safetensors
ls -lh exports/szr007-smoke-20.safetensors
```

[导出脚本](export_comfy.py)从 ZIP 中提取 adapter，将此配置的 12 个单流块对应到 ComfyUI 的 FLUX 权重名称，保留张量值。

### 第 5 步 · 传入真人照片，核对训练和留出数据

确认 ZIP 已放到 M5 Max 的「下载」目录，再在原终端运行：

```sh
unzip -n ~/Downloads/M5-Max-实拍起步包.zip
ls private-data/train private-data/holdout
.venv/bin/mflux-train --config pilot.json --dry-run
```

起步包应显示 **3 组训练图文**（正脸、戴眼镜朝左斜侧、低头屈指）和 **1 组留出图文**（掌侧屈指）。每张图配一个同名 `.txt`。[试训配置](pilot.json)只读取 `private-data/train`，留出照留到对照时再看。留出照与其中一张训练照姿势接近，适合初步比对。日后补照片时，优先选无眼镜朝右的脸、左右侧面、自然说话和便装；可从 12–20 张不同实拍、另留 2–4 张不同拍次的照片起步。

### 第 6 步 · 训练真人 LoRA，导出候选版本

```sh
.venv/bin/mflux-train --config pilot.json
find runs -name '*_checkpoint.zip'
```

默认最长边 768、batch 1、rank 16、AdamW 学习率 0.0001、24 轮。用起步包的 3 张图预计更新 72 次，每 24 次存档；若增减训练照，按实际步数挑选检查点。`steps: 40` 表示扩散时间步设置。首次使用原始起步包训练完成后，运行：

```sh
for step in 0000024 0000048 0000072; do
  .venv/bin/python export_comfy.py "runs/pilot/checkpoints/${step}_checkpoint.zip" "exports/szr007-pilot-${step}.safetensors" || break
done
```

在 `exports/` 应看到三个不同步数的候选文件。把它们复制到第 4 步使用的 LoRA 目录，再刷新列表。训练中断时，用 `.venv/bin/mflux-train --resume 实际检查点ZIP路径` 从已保存的进度继续，并保留原数据目录。若持续内存交换或进程被终止，先关闭并行出图，保留梯度检查点，把 `pilot.json` 的 `max_resolution` 调为 512 后重新试训。

### 第 7 步 · 比较候选版本，交回成品

对三个候选使用相同底模、相同提示词、相同尺寸和采样参数，先用相同的 LoRA 强度和固定种子 42 比较，再用种子 137 复查。每个镜头保留一张强度为 0 的对照图。提示词中的人物代号要与训练时一致。

| 验收镜头 | 固定测试提示词 | 重点 |
| --- | --- | --- |
| 正脸换装 | Photo of szr007person, front view, swept-back black hair, plain black T-shirt, medium shot, warm indoor light. | 眉眼、唇形、下巴与正脸一致，衣服能换掉 |
| 右转换景 | Photo of szr007person on a city street, three-quarter view, nose pointing toward the right edge of the frame, green jacket. | 和真人比鼻尖、下颌线；缺实拍处记录为待验证 |
| 半身口播 | Waist-up photo of szr007person speaking to camera, both hands visible below the chest, blue sweater, home office. | 讲话时仍像本人，手势自然、嘴部清楚 |
| 全身 MV | Full-body photo of szr007person in casual clothes on a stage, head to toe, soft side light. | 放大脸看是否漂移，衣服和场景是否听提示词 |

选与真人留出照最接近、又能换装换景的版本。若白衬衫总跟着人物出现，补便装照片；若右转时下巴变化明显，补该方向的实拍后再训。交回选中的 `.safetensors`、四类验收图、实际使用的 ComfyUI 工作流 JSON，并标明检查点步数、LoRA 强度、种子、每步耗时及仍不稳定的角度。将选中的人物图作为口播或 MV 图生视频的输入；这份 LoRA 对应 Klein 图像底模。

官方参考：[MFLUX 发行版](https://pypi.org/project/mflux/0.24.0/) · [FLUX.2 训练说明](https://github.com/mflux-community/mflux/blob/main/src/mflux/models/flux2/README.md#training) · [数据布局与检查点](https://github.com/mflux-community/mflux/blob/main/src/mflux/models/common/README.md#training-lora) · [ComfyUI 官方 Klein 模板](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/image_flux2_klein_text_to_image.json)
