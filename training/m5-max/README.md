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

## 1 · 在目标 Mac 配环境

使用原生 arm64 终端和 uv；若尚未安装 uv，可通过 Homebrew 执行 `brew install uv`。首次训练需要联网取得模型和编码器。预留模型缓存、检查点及导出文件的磁盘空间。

```sh
git clone https://github.com/xujialuikigai-lgtm/shuzhiren007.git
cd shuzhiren007/training/m5-max
uv venv --python 3.12 .venv
uv pip install --python .venv/bin/python 'mflux==0.24.0'
.venv/bin/python -c 'import platform, mlx.core as mx; print(platform.machine(), mx.default_device(), mx.metal.is_available())'
```

已有仓库时在仓库根目录执行 `git pull --ff-only`，随后进入 `training/m5-max`。看到 arm64、GPU 和 True 后继续。后续命令均在此目录执行。

## 2 · 克隆后即可运行的 20 步短测

```sh
mkdir -p smoke-data
cp ../../image/approved-views/front.png smoke-data/front.png
echo 'Portrait of szr007person, front view, swept-back black hair, gray vest, white shirt and striped blue tie, white background.' > smoke-data/front.txt
.venv/bin/mflux-train --config smoke.json --dry-run
.venv/bin/mflux-train --config smoke.json
```

[短测配置](smoke.json)采用单图、20 轮、batch 1、最长边 512、8 位底模、rank 16、梯度检查点。第 10 和 20 次更新保存权重。记录模型下载与缓存完成后的每步耗时、内存压力和输出目录。先走通第 4 节的导出和 ComfyUI 加载，再投入正式训练。

## 3 · 用真人照片试训

把随交接提供的本地文件 `M5-Max-实拍起步包.zip` 传到目标机「下载」目录，执行下列命令。该包提供 3 张带说明的训练照（真人正脸、戴眼镜朝左斜侧、低头屈指）和 1 张留出照（掌侧屈指）。留出照与其中一张姿势接近，只能做初步对照。也可自行建 `private-data/train`，放入实拍照片和同名 UTF-8 文本，每张文字含人物代号 `szr007person`、角度、可见服装、背景或遮挡。

```sh
unzip -n ~/Downloads/M5-Max-实拍起步包.zip
.venv/bin/mflux-train --config pilot.json --dry-run
.venv/bin/mflux-train --config pilot.json
```

[试训配置](pilot.json)采用最长边 768、batch 1、rank 16、AdamW 学习率 0.0001、24 轮，每 24 次更新存档。3 张图约 72 次更新，用来识别明显偏差。要评估真实泛化能力，优先补无眼镜朝右的脸、眼平左右侧面、自然说话表情和便装。可从约 12–20 张不同实拍起步，另留 2–4 张不同拍次的照片验收。照片增加后总更新数为训练照片数 × 轮数；按不同阶段的样图选择版本。配置中的 `steps: 40` 是扩散时间步设置。

若机器出现持续交换内存或进程被终止，先关掉并行出图，保留 `gradient_checkpointing`，退回 512 尺寸后再测。若脸和白衬衫总一起出现，补相同人物穿不同上衣、不同背景的照片；若右转时下巴变化大，优先补该方向的真人照片。重复裁同一张不会增加角度信息。

## 4 · 导出并在 ComfyUI 验证

MFLUX 会给重复运行生成独立的输出目录。在本次运行的 `checkpoints` 中选一份 ZIP。以下示例使用首次短测的第 20 步，可替换为试训选中的 ZIP 和新的输出文件名。

```sh
find runs -name '*_checkpoint.zip'
.venv/bin/python export_comfy.py runs/smoke/checkpoints/0000020_checkpoint.zip exports/szr007-smoke-20.safetensors
```

[导出脚本](export_comfy.py)仅提取清单里的 adapter，并将本方案训练的 12 个单流块的两组线性层重命名为 ComfyUI 的 FLUX 键，保留权重值。本配置的缩放为 1。原始 ZIP 可供 `.venv/bin/mflux-train --resume 路径/检查点.zip` 恢复训练。

把导出的文件复制到目标 ComfyUI 的 `models/loras/`，刷新模型列表。在官方 Klein 文生图模板中选择 **4B Base**，在扩散模型加载器与采样器之间插入 **Load LoRA (Model Only)**。先以强度 0 和 1 对比，固定底模、提示词、分辨率、采样参数和种子 42；再换种子 137 复查。控制台如有未加载的权重键，先核对 4B Base、导出的文件与 ComfyUI 版本。短测能出图且权重确实生效后，开始用正式检查点判断脸像不像。

| 验收镜头 | 固定测试提示词 | 重点 |
| --- | --- | --- |
| 正脸换装 | Photo of szr007person, front view, swept-back black hair, plain black T-shirt, medium shot, warm indoor light. | 眉眼、唇形、下巴与正脸一致，衣服能换掉 |
| 右转换景 | Photo of szr007person on a city street, three-quarter view, nose pointing toward the right edge of the frame, green jacket. | 和真人比鼻尖、下颌线；缺实拍处记录为待验证 |
| 半身口播 | Waist-up photo of szr007person speaking to camera, both hands visible below the chest, blue sweater, home office. | 讲话时仍像本人，手势自然、嘴部清楚 |
| 全身 MV | Full-body photo of szr007person in casual clothes on a stage, head to toe, soft side light. | 放大脸看是否漂移，衣服和场景是否听提示词 |

保留与真人留出照最接近、且能换装换景的检查点，同时记下权重、种子和每步耗时。将选中的人物图作为口播或 MV 图生视频的输入；这份 LoRA 对应 Klein 图像底模。

官方参考：[MFLUX 发行版](https://pypi.org/project/mflux/0.24.0/) · [FLUX.2 训练说明](https://github.com/mflux-community/mflux/blob/main/src/mflux/models/flux2/README.md#training) · [数据布局与检查点](https://github.com/mflux-community/mflux/blob/main/src/mflux/models/common/README.md#training-lora) · [ComfyUI 官方 Klein 模板](https://github.com/Comfy-Org/workflow_templates/blob/main/templates/image_flux2_klein_text_to_image.json)
