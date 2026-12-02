# Presentation speaker notes

Main talk: 12.0 minutes; backup slides excluded.

The PPTX contains the same Chinese notes in PowerPoint speaker view.

## 1. Cross-Taxon Species Identification

Suggested time: 25s

这次项目评估现成视觉语言模型如何识别自然生物图片中的物种。我们固定了300张iNaturalist验证集照片，比较填空、选择题和不同分类层级。五个通用模型加BioCLIP参考，总共完成9600道题。今天重点讲任务设计和三个结果：候选信息、分类粒度、以及评分接口的影响。

## 2. How close do VLMs come to a specialist baseline?

Suggested time: 45s

看到这张图，大多数人能够判断是鸟，甚至像麻雀。但是任务要求更具体的物种学名。我们的主要问题是：同图、同候选四选一，通用VLM能否达到BioCLIP这个现成生物视觉基线的水平？题型和粒度用于解释比较。如果只要求属、科或目，结果又会怎样？图片是有许可的示意照片，并非被测原图；右侧候选集合来自固定题目设计，答案示范用来说明评分。

## 3. A frozen, balanced 300-photo subset

Suggested time: 50s

主数据来自iNaturalist 2017官方验证集。十个类群各选六个物种，每个物种五张照片，所以每类群30张，总共60物种、300图。物种按预先规则选择，照片用固定种子抽样，并尽量保证同一物种来自不同署名摄影者。这是小规模便利样本，并不代表完整iNaturalist分布。

## 4. BioCLIP is our principal fixed baseline

Suggested time: 55s

先介绍我们的主要baseline。BioCLIP是现成的生物图像与文本编码器。固定预训练权重，不做额外训练。图片和候选学名分别编码后，用余弦相似度排名，输出最高分对应的字母。主要比较选四选一，因为每个模型看到相同照片和候选，使用同一评分。它用224像素默认预处理，VLM用800像素图，这个差异会披露。

## 5. Five VLMs are the systems under evaluation

Suggested time: 55s

被测的五个通用端点是GPT-6.1-Sol、GPT-5.6-Sol、DeepSeek-V4.1-Flash、GLM-5.4和Seed-2.1-Pro。我们使用TRAEX目录路由，不能把这些名字当作完全不可变的公开权重版本。BioCLIP作为现成、固定权重的非生成式对照。VLM看到完整800像素图，BioCLIP用标准224像素裁切，所以比较的是整个接口。

## 6. Primary result: VLMs measured against BioCLIP

Suggested time: 50s

主要结果先和BioCLIP比较。BioCLIP为269/300，即89.7%；Seed为265/300，即88.3%。实际差距是4/300，即1.3个百分点，不是用四舍五入百分数相减的1.4。Seed的配对区间跨零，因此我们说观测结果接近，不说已超过或者显著低于基线。其他VLM的观测分数也更低。

## 7. Supporting analyses explain the primary comparison

Suggested time: 55s

主实验把每张图分别做成填空、二选一、四选一和八选一，300乘4是1200道题。候选集合嵌套，二选一候选包含在四选一中，四选一包含在八选一中。附加实验另取按类群平衡的100张图，对物种、属、科、目分别四选一，是400道题。每道题独立调用，不向模型透露其他答案。

## 8. Supporting result: response-format sensitivity

Suggested time: 65s

这张表解释不同题型带来的变化，不是VLM相对BioCLIP的提升。BioCLIP依旧是物种选择任务的基线。通用模型填空准确率从43.0%到67.7%，四选一从76.7%到88.3%。GPT-6.1从50.3%提高到82.3%，DeepSeek从43%到78%。Seed在通用模型中各题型的观测分数最高。BioCLIP四选一达到89.7%。注意它的自由命名是从固定名称池检索，和VLM完全自由生成不是同一个答案空间。

## 9. Overall scores hide group-specific behavior

Suggested time: 50s

同样四选一条件下，不同类群表现差异很大。GPT-6.1在这30张鸟类照片上100%，两栖类56.7%；Seed的鸟类90%，两栖类83.3%。不能因此断言鸟类普遍容易，因为每组只有六个物种，抽样规则也不是全库随机。图更适合用来展示这个样本中的模型差异。

## 10. Auxiliary analysis: taxonomic specificity

Suggested time: 60s

分类粒度实验固定四选一，只改目标层级。所有通用模型的目级分数比物种级高7到16个点。BioCLIP却在物种90%、属81%、科67%、目76%。它直接把图片与该层级名称的文字向量比较，这些是直接层级名称查询的辅助结果，不能当成主要层级识别baseline；我们没有另做物种预测后的taxonomy projection。结果反映所测接口，不能单凭它断言编码器丢失了粗粒度生物信息。

## 11. A wrong species name and an invalid format are different errors

Suggested time: 55s

这里展示真实保留的错误回答。Viola ocellata被答成Viola tricolor，属是一样的，但物种不同，所以物种级记错。另一个因素是指令遵循：GLM有115道选择题输出不符合单字母规则，经常在字母后加物种名。我们按冻结规则计分，原文保留。这解释了为什么需要把识别、命名和格式行为拆开看。

## 12. Interpretation and remaining limitations

Suggested time: 60s

全部9600道题都得到了响应，所以API成功返回并不等于物种识别正确。结论只限于这个公开照片样本。无法排除预训练见过图片；每类群只有六个物种。官方社区标签可能使用单张图片之外的上下文，我们没有声称完成额外专家可回答性审查。不同模型的预处理、名字空间，以及不同层级候选语义也影响比较。

## 13. BioCLIP anchors the benchmark interpretation

Suggested time: 50s

总结先回到baseline主线。BioCLIP是主要参考，Seed的观测值接近它但不能说超越；题型、粒度和类群是帮助解释这个比较的变量。第一，命名和候选选择是不同的任务，候选信息会带来很大的分数变化。第二，分类目标变粗时成绩一般提高，但接口和候选语义同样重要。第三，现成的专门视觉模型是必要对照，单独给一个LLM总分很难解释结果。我们的贡献是一个固定、可复现、可审计的评估协议，以及完整的模型输出。

## 14. Explore the cases and reproduce the results

Suggested time: 45s

演示页可以切换模型、题型和分类层级，查看逐题原始回答和标准标签。代码、冻结题目、输出与评分数据已经公开。原始图片受到再分发条款限制，因此网页使用本地加载；介绍图中的照片则是许可明确的示意照片。二维码指向公开结果页，可以现场打开。

## 15. Construction details for questions and uncertainty

Suggested time: 45s — backup

这页备用。候选嵌套，二选一两个正确位置各150次；四选一各75次；八选一各37或38次。分类粒度子集每类群10张，覆盖所有选定物种。置信区间在类群内按物种聚类重采样2000次，保留同物种照片相关性。只答属在物种级不算正确；未解析回答原文保留。

## 16. References and photographic attribution

Suggested time: 30s — backup

参考文献包括iNaturalist数据集、BioCLIP和RealBirdID。照片来源、作者与许可均保留在公开仓库中，摄影图只是任务示意，不进入300张正式测试集或分母。包含这些照片的注释图使用CC BY-SA 4.0。
