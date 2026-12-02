# 跨类群图像物种识别 Benchmark

以固定预训练 **BioCLIP 为主要非生成式 baseline**，在 iNaturalist 2017 validation 的冻结 300 图、60 物种、十类群 benchmark 上评估 GPT-6.1-Sol、GPT-5.6-Sol、DeepSeek-V4.1-Flash、GLM-5.4、Seed-2.1-Pro-0915。四选一作为同图、同候选、同评分的主要比较；题型、选项数量、类群和分类粒度为附加分析。没有新增模型训练。

每个模型的矩阵为 300 图 × 填空/2/4/8 选项 = 1,200 题，加 100 图 × 物种/属/科/目四选一 = 400 题，共 1,600 题。不同题型与层级使用独立调用。BioCLIP 是非生成式视觉编码器；其填空对照在完整 2017 名称池检索，属于闭词表分类，与 VLM 自由生成的设置区别报告。

## 数据与范围

十个类群分别为 Plantae、Insecta、Aves、Reptilia、Mammalia、Fungi、Amphibia、Mollusca、Arachnida、Actinopterygii。每类群六物种，每种五图，共六十物种、三百图。

先按官方 category ID 顺序选取符合物种级双名和自动维度要求的前六个物种，随后使用固定种子 20261201 选择每物种五张、来自不同署名摄影者的图片。这是预先声明的便利样本，不宣称代表完整数据集的随机样本。入选数据、备用图清单、被自动规则排除的候选及原因记录在 source_plan.json 中。原始 2017 元数据不含 observation ID；不同摄影者不能被写成已验证不同 observation ID。

用户明确取消额外人工筛图，直接用官方标签评分。保留自动解码、维度、来源及重复检查，不会因模型答错而删图。没有宣称逐图人工确认了可回答性。

原始 2017 标签只有物种和大类。属、科、目与名称别名来自固定的 GBIF 精确物种匹配；GBIF 对部分爬行动物和软体动物未赋予中间层级时，采用 iNaturalist 精确物种祖先记录补全。原始标签、接受名、别名、来源与解析失败均保留。

## 题目与评分

- 候选从超过六十个目标的更大 2017 物种池选取，优先同属、同科、同目。2 选项是 4 选项的子集，4 选项是 8 选项的子集。
- 正确答案位置全局平衡：2 选项各 150，4 选项各 75，8 选项各 37/38；分类粒度实验的四选一各 25。
- 分类粒度固定每类群十图、每层级四选一。当类群不足四个不同的目时，干扰项按预先规则扩展到同门或同界，并记录分类距离。结果描述这些题目的表现，不声称隔离了所有候选难度差异。
- 模型输入只有 RGB 图片与该题文本。图片文件名、作者、地点、日期、答案和其他题型输出不传给模型；不提供工具。
- 填空接受冻结字典中的学名、同物异名与已知英文俗名；只答属在物种级记错，派生属级结果单独保存。多种猜测不自动判对，无法解析的原文保留。
- 选择题接受单个合法字母，可含末尾句点或括号。超范围字母、多选或缺失回答记错。
- 随机猜测基线：50%、25%、12.5%；分类粒度四选一均 25%。填空不设置任意词表下的随机猜测率。
- 按题型、类群、粒度和物种保存结果；总体及类群宏平均均报告。置信区间在类群内按物种聚类重采样，同物种五张图不能视为五个独立物种。

## 安装与准备

Python 3.11，Linux 或其他支持 Python/Pillow 的系统。VLM 调用无需 GPU。当前环境包含已验证的依赖；下载包提供固定版本。

```bash
UV_CACHE_DIR=/tmp/species-vision-uv uv venv --python 3.11 .venv
UV_CACHE_DIR=/tmp/species-vision-uv uv pip install --python .venv/bin/python -r requirements.lock.txt
.venv/bin/python -m src.fetch_benchmark
.venv/bin/python -m src.fetch
.venv/bin/python -m src.prepare
.venv/bin/python -m src.taxonomy
.venv/bin/python -m src.questions
.venv/bin/python -m src.random_archive --workers 6
.venv/bin/python -m src.validate_data
.venv/bin/python -m unittest discover -s tests -v
```

使用公开数据仓库中的冻结标签与题目快照，避免重新请求 taxonomy 导致分类来源随时间变化。prepare、questions 发现已有快照时复用。原始压缩包不能按文件名直接 HTTP 读取；部分选定照片位于后续新增记录段，低 category ID 不保证较短压缩前缀。随机提取脚本只在 DEFLATE 原样存储块累计恢复完整 32KiB 字典后开始解码，并用 TAR 校验和、官方路径与尺寸校验定位原始 JPEG。控制测试将随机解码字节与完整 gzip 解码逐字节比较。它保持全部冻结图片 ID，不以相似照片替换，也不下载完整 186GB。原来的顺序前缀读取脚本保留用于诊断。

配置自有 Responses 兼容模型接口，私钥文件应在公开目录之外：

```bash
.venv/bin/python -m src.configure --base-url YOUR_RESPONSES_BASE_URL --key-file /absolute/path/private.key
.venv/bin/python -m src.run --config configs/runtime.local.json --smoke --cohort my-run
.venv/bin/python -m src.run --config configs/runtime.local.json --cohort my-run
```

模型使用 `traex/` 前缀的 TRAEX API Guide 精确路由名，通过用户已有的 TRAE 自配代理接入；这不是 OpenAI 官方 provider。可用 `--models-json` 配置其他接口的实际模型名称。原始回答与缺失覆盖率分开保存，不将未运行模型或题目写成实测结果。

v1.0 共同设置为 low reasoning、2048 请求输出上限、300 秒 HTTP 超时，每模型最多两个并发请求。GPT-5.6 首次图像接口预检在 120 秒超时，独立代理的完整图像预检在 277.6 秒返回正确计数，因此正式多模型矩阵统一使用 300 秒传输超时。先前在 120 秒内已经完成的回答通过提示词和输入图片哈希检查后原样保留，不重新抽取更好的答案。网络/服务错误最多三次请求尝试；科学答错不重试。未下载图片不被当成已回答或模型失败；图片补齐后补跑缺失题目。

`configs/benchmark-v1.0.lock.json` 固定数据清单、分类快照、所有题目、模型设置及源码哈希。`src.run_matrix` 用于当前实验的五模型连续运行与旧回答导入；全新复现可用通用 `src.run`，逐模型以两个 worker 执行，并显式指定所需模型键。

## 固定 BioCLIP 基线

```bash
UV_CACHE_DIR=/tmp/species-vision-uv uv pip install --python .venv/bin/python \
  --index-url https://download.pytorch.org/whl/cpu torch==2.9.1 torchvision==0.24.1
UV_CACHE_DIR=/tmp/species-vision-uv uv pip install --python .venv/bin/python -r requirements-bioclip.txt
.venv/bin/python -m src.fetch --bioclip
.venv/bin/python -m src.bioclip --cohort my-run
```

权重固定到 `imageomics/bioclip` revision `ce901ab3c6a913f9e9ef94ce6d27761069f4f01c`，无新增训练，标准 224px 中心裁剪。图像与文本特征可复用；固定余弦相似度直接选择候选。VLM 接收完整 800px 图片，预处理和自由回答空间的差异单独说明。BioCLIP 的共享文本预计算与图像编码耗时分开记录，不能把复用后的每题编码时间当成与 VLM 请求时间完全一致的成本指标。

## 评分、报告与网页

```bash
.venv/bin/python -m src.score --cohort my-run --models gpt61sol,deepseek,bioclip
.venv/bin/python -m src.report --cohort my-run
.venv/bin/python -m src.site
```

输出包括 `results/metrics.json`、`predictions.csv`、`report.md`、三组独立 PNG/PDF 图表，以及支持 scope/case/model/kind/rank 深链接的网页。原始模型回复和请求状态在 `runs/<cohort>/<model>/*.json`，所有失败保留。API 返回的 token 与耗时保存，货币成本不可获取。接口请求输出上限不等于已经验证的精确计费上限。

论文采用原 Overleaf 项目的 ICML 双栏模板，正文、实验表格和图表均属于本物种识别项目。`docs/latex/` 保存模板依赖，`docs/report/` 提供当前论文源文件和 PDF；未完成的结果会明确标为 interim。生成与同步命令如下：

```bash
.venv/bin/python -m src.paired --cohort my-run
.venv/bin/python -m src.paper --output /path/to/paper-source
tectonic -X compile /path/to/paper-source/main.tex
.venv/bin/python -m src.sync_overleaf --checkout /path/to/overleaf-checkout --source /path/to/paper-source
```

同步脚本把论文写入 Overleaf 根目录的 `main.tex`，`example_paper.tex` 也指向该主论文。`--replace-original` 仅用于首次替换已有模板正文；它先在仓库外备份原项目，再移除原正文与图表并保留样式。默认同步只更新本项目论文。Git 推送需使用 Overleaf 自己的认证，凭据不进入公开仓库。

官方条款禁止再分发图片。公开页面与代码包提供图片出处、作者、许可、固定标签与获取脚本，不复制原图；原图在本地 `data/images`。网页可选择本地图片目录，直接在浏览器中查看对应样本，不向服务器上传。完整本地素材与公开课程包分开保存。

结论限定为这组 iNaturalist 公开图片上的实际识别表现，不代表未见物种泛化，也不能排除模型预训练图片重叠。每物种五张图只用于观察错误分布，不作普遍物种难度判断。

## 参考与 AI 使用

- Van Horn et al., iNaturalist Species Classification and Detection Dataset, <https://arxiv.org/abs/1707.06642>；<https://github.com/visipedia/inat_comp/tree/master/2017>。
- RealBirdID, <https://arxiv.org/abs/2603.27033>，仅借鉴其单图可回答性讨论，本项目未实施其不可回答挑战集。
- BioCLIP, <https://huggingface.co/imageomics/bioclip>。

TRAE 辅助进行工程、实验执行、校验和报告起草；被测模型输出单独保存。课程提交时请如实描述学生贡献与 AI 使用。

论文第一页含照片、任务流程与数据构成示意图；另有填空／四选一及分类粒度的具体例子。示意照片来自许可明确的 Wikimedia Commons，独立于正式测试图片。出处、作者与许可保存在 assets/illustrations/credits.json，论文附录也给出署名。图表可用 `.venv/bin/python -m src.intro_figures` 重建，不重新调用模型或改变评分。

## Presentation

可编辑演示稿和预览保存在 `docs/presentation/`：16页，其中14页主讲约12分钟、2页备用页。英文幻灯片配有中文演讲者备注，另附 `speaker-notes.md`。三位作者及邮箱已加入论文与PPT。

使用独立环境构建，不改变实验依赖：

```bash
uv venv --python 3.11 .venv-presentation
uv pip install --python .venv-presentation/bin/python -r requirements-presentation.txt
.venv-presentation/bin/python -m src.presentation
```

PPTX 的文字、表格和大部分示意元素可编辑；照片及科研图表为图片。PDF预览由同一布局生成，用于快速浏览；实际PowerPoint字体替换可能影响少量排版。摄影图仅用于示意，原始测试图、题目和9600条结果保持冻结。

主要基线比较可由 `.venv/bin/python -m src.baseline_comparison` 对现有回答离线生成，输出配对 VLM-minus-BioCLIP 差值及物种聚类区间，不重新调用模型。BioCLIP 的闭词表填空与直接属／科／目文字查询只作单独解释，不当作开放命名或经过 taxonomy projection 的层级识别基线。
