# From Softmax to Sparsemax 深度调研：稀疏概率的投影、梯度与损失函数

日期：2026-12-02　｜　AI / 模型结构洞察分析　｜　论文精读与方法分析

## 1. 先看结论：它改变的是什么

Softmax 把实数分数变成概率，却会给每个有限分数一个严格大于零的概率。对于注意力和多标签选择，这意味着“不相关”的对象通常只是权重很小，不能直接被排除。Sparsemax 的核心问题是：**能否在保持归一化、连续性和可训练性的同时，让一些概率精确为零？**

论文的回答是把分数向量投影到概率单纯形，再为这种变换设计配套的凸损失。值得跟进的贡献是一条完整链：欧氏投影定义 → 阈值闭式解 → 支持集求解 → 高效反向传播 → 可处理零概率的损失函数 → 多标签和注意力验证。

作者结果也给出了清楚的边界：

- SNLI 测试准确率：SoftAttention 82.08%，SparseAttention 82.20%，只高 **0.12 个百分点**；开发集反而低 0.34 个百分点，没有统计显著性证据支持“全面更准”。
- 注意力稀疏性：开发集仅 **24.6% 的前提词被选中**。这是非零注意力覆盖率，不是准确率，更不是实测加速比。
- 五个多标签数据集的 micro/macro 共十个结果中，Sparsemax 最优 4 项，独立 Logistic 和 Softmax 各最优 3 项；不存在全面取代。
- 原文没有现代 Transformer、长上下文 LLM 或 FlashAttention 对比。本文发表于 2016 年，注意力实验采用 GRU，不能把结论直接改写成“替换今天所有 Transformer 的 softmax”。

本报告通读正式正文与补充证明，检查研究团队后续实现，并执行小规模公式数值核验；未复跑原论文数据集实验。以下区分作者原始结果、本报告推导和未来实验建议。

## 2. 论文身份与作者团队

论文完整标题为 **From Softmax to Sparsemax: A Sparse Model of Attention and Multi-Label Classification**，作者 **André F. T. Martins、Ramón F. Astudillo**。正式发表于 ICML 2016，PMLR 48:1614–1623，正文 10 页，另有 2 页补充材料。本报告以 [PMLR 正式版](https://proceedings.mlr.press/v48/martins16.html)、[正文 PDF](https://proceedings.mlr.press/v48/martins16.pdf) 和[补充证明](https://proceedings.mlr.press/v48/martins16-supp.pdf)为准。arXiv:1602.02068 的 v2 修订于 2016-02-08，是更早预印本，不混用其页码和实验超参数。

| 作者 | 2016 年论文署名 | 研究脉络与当前主页信息（2026-12-02 核验） |
|---|---|---|
| André F. T. Martins | Unbabel；Instituto de Telecomunicações / Instituto Superior Técnico，葡萄牙里斯本 | [本人主页](https://andre-martins.github.io/)列出 Técnico 副教授、IT 高级研究员与 SARDINE Lab 负责人，以及 Unbabel AI Research 职务；方向为 NLP、稀疏与结构化变换、不确定性、可解释性、机器翻译与生成评估 |
| Ramón F. Astudillo | Unbabel；INESC-ID，葡萄牙里斯本 | [本人主页](https://ramon-astudillo.github.io/)列出 IBM 的 Principal Research Scientist，研究生成模型对齐、合成数据、强化学习和推理扩展；早期从鲁棒语音处理转向 NLP、语义解析与翻译质量估计 |

论文来自当时里斯本 Unbabel 与当地学术机构的合作，不是“2016 年 IBM 的论文”。当前信息是主页自述，和论文当年的署名分开记录；不能从作者顺序推断谁负责哪项推导或实验。

## 3. 建模：为什么选单纯形投影

### 3.1 输入、输出和约束

已知实数分数向量 $z\in\mathbb R^K$，未知输出概率 $p\in\mathbb R^K$，约束集合为

$$
\Delta^{K-1}=\left\{p\in\mathbb R^K:p_i\ge0,\ \sum_{i=1}^{K}p_i=1\right\}.
$$

$K$ 可以是类别数、标签数或注意力候选词数。$z$ 是任意实数打分，不要求非负，也不是已经归一化的概率；注意力场景的 $p_i$ 表示聚合权重，不应直接当作“该词具有因果解释作用的概率”。

Softmax 的原文式 (1) 为

$$
\operatorname{softmax}_i(z)=\frac{e^{z_i}}{\sum_j e^{z_j}}.
$$

有限实数输入、精确算术下所有分量均为正。低精度下出现的下溢零是数值现象，与本文有意形成的支持集不同。

Sparsemax 的原文式 (2) 为

$$
\operatorname{sparsemax}(z)
=\mathop{\mathrm{arg\,min}}_{p\in\Delta^{K-1}}\|p-z\|_2^2.
$$

目标严格凸、可行集合闭且凸，因而投影唯一。直觉上是在所有合法概率中找到离 $z$ 最近的一个；当最近点落在单纯形边界时，一些坐标就等于零。它不是先算 softmax，再用人为阈值剪掉小概率。

### 3.2 Softmax 与 Sparsemax 的正则化视角

以下为本报告的统一解释，不是将后续术语冒充 2016 年正文的新命名：

$$
\operatorname{softmax}(z)=\mathop{\mathrm{arg\,max}}_{p\in\Delta}
\left[z^\top p+H(p)\right],\qquad H(p)=-\sum_i p_i\log p_i,
$$

$$
\operatorname{sparsemax}(z)=\mathop{\mathrm{arg\,max}}_{p\in\Delta}
\left[z^\top p-\frac12\|p\|_2^2\right].
$$

第一式用 Shannon 熵鼓励分布分散；第二式由展开 $\|p-z\|^2$ 直接得到。负平方范数并非显式惩罚“非零个数”，输出稀疏性来自这一目标与非负约束共同决定的边界解。额外加 $\|p\|_1$ 也不能在这里促进稀疏，因为合法概率恒有 $\|p\|_1=1$。

## 4. 从约束优化到阈值算法：完整推导

### 4.1 用 KKT 消去大部分未知量

附录 A.1、式 (37)–(40) 对等价的半平方目标写出拉格朗日函数。这里将原文函数参数的排版记号整理为

$$
\mathcal L(p,\mu,\tau)=\frac12\|p-z\|^2-\mu^\top p+\tau(\mathbf1^\top p-1).
$$

其中 $\mu_i\ge0$ 对应 $p_i\ge0$，$\tau\in\mathbb R$ 对应和为 1。驻点与互补松弛条件是

$$
p_i-z_i-\mu_i+\tau=0,\qquad
\mu_i p_i=0,\qquad p_i\ge0,\quad\mu_i\ge0.
$$

若 $p_i>0$，则 $\mu_i=0$，所以 $p_i=z_i-\tau$；若 $p_i=0$，则 $\mu_i=\tau-z_i\ge0$，所以 $z_i\le\tau$。合并即原文式 (3)：

$$
p_i=[z_i-\tau(z)]_+,\qquad [a]_+=\max(a,0).
$$

设支持集 $S(z)=\{i:p_i>0\}$、$s=|S(z)|$，由和为 1 得到原文式 (4)：

$$
\tau(z)=\frac{\sum_{j\in S(z)}z_j-1}{s}.
$$

关键困难由“优化所有 $p_i$”转成“找出哪些坐标在支持集里”。注意 $\tau$ 可能是负数；不能擅自把它限制为非负。

### 4.2 支持集怎样找到

将分数降序排列 $z_{(1)}\ge\cdots\ge z_{(K)}$，原文 Algorithm 1 使用

$$
k^*=\max\left\{k\in\{1,\ldots,K\}:
1+kz_{(k)}>\sum_{j=1}^{k}z_{(j)}\right\},\qquad
\tau=\frac{\sum_{j=1}^{k^*}z_{(j)}-1}{k^*}.
$$

依次计算排序前缀和，检查最后一个候选是否满足 $z_{(k)}>\tau_k$，找到最大的合法 $k$，然后对原顺序坐标做 $[z_i-\tau]_+$。严格大于号表示边界零值不计入支持集。

排序实现前向为 $O(K\log K)$，后续前缀和与截断为 $O(K)$。正文引用了基于选择/划分的线性时间单纯形投影方法，但不能把任意排序实现直接写成 $O(K)$。所谓“闭式表达”也不意味着完全免除支持集搜索。

### 4.3 手算一个例子

本报告采用 $z=(-2,0,0.5)$，排序后为 $(0.5,0,-2)$。

| 候选 $k$ | 前缀和 | $1+kz_{(k)}$ | 是否满足严格不等式 |
|---|---:|---:|---|
| 1 | 0.5 | 1.5 | 是 |
| 2 | 0.5 | 1 | 是 |
| 3 | −1.5 | −5 | 否 |

因此 $k^*=2$，$\tau=(0.5-1)/2=-0.25$，输出为

$$
\operatorname{sparsemax}(-2,0,0.5)=(0,0.25,0.75).
$$

同一输入 Softmax 约为 $(0.0486,0.3592,0.5922)$。若用 ReLU 后归一化，会得到 $(0,0,1)$，与投影不同；若所有输入都为负，ReLU 归一化甚至会遇到零分母，Sparsemax 依然有唯一合法输出。

### 4.4 基本性质与温度

原文命题 2 证明：两者都具有平移不变性、置换等变性、排序保持性和相同的零温极限。比如

$$
\operatorname{sparsemax}(z+c\mathbf1)=\operatorname{sparsemax}(z).
$$

因此减去最大分数是合法的数值稳定处理。但乘一个系数不是不变变换：$\operatorname{sparsemax}(tz)$ 会改变稀疏程度。原文用它控制预测支持集，故不能说 Sparsemax 完全没有与阈值类似的可调参数。

对于唯一最大坐标 $k$，当 $z_k\ge1+\max_{j\ne k}z_j$ 时就能精确输出 one-hot；Softmax 对有限分数通常只能逼近。这是有限间隔达到稀疏决策的性质，不是一个固定 top-k 预算：每条样本可以选不同数量的对象。

<figure class="paper-figure"><a href="/assets/papers/sparsemax/figure1-mapping.png" target="_blank" rel="noopener"><img src="/assets/papers/sparsemax/figure1-mapping.png" alt="原文 Figure 1：二维与三维的 softmax/sparsemax 映射" loading="lazy"></a><figcaption><p>原文 Figure 1，正式 PDF 第 3 页。二维是 sigmoid 与 hard sigmoid；三维显示 Sparsemax 的分段平面和饱和区域。该图为映射形状展示，不是分类准确率曲线。来源：Martins &amp; Astudillo，ICML 2016，版权归作者，学术评论引用。</p></figcaption></figure>

二分类 $z=(t,0)$ 时，原文式 (6) 简化为

$$
\operatorname{sparsemax}_1(t,0)=
\begin{cases}
0,&t\le-1,\\
(t+1)/2,&-1<t<1,\\
1,&t\ge1.
\end{cases}
$$

它连续、分段线性，在 $t=\pm1$ 有折点，不能笼统宣称变换处处可微。

## 5. 梯度：为什么可训练，又为什么可能出现零梯度

### 5.1 支持集内的 Jacobian

固定支持集、避开切换边界时，由阈值公式有 $\partial\tau/\partial z_j=1/s$（若 $j\in S$），否则为零。代入原文式 (11)–(12)：

$$
J_{ij}=\begin{cases}\delta_{ij}-1/s,&i,j\in S,\\0,&\text{其他情况},\end{cases}
\qquad
J=\operatorname{Diag}(m)-\frac{mm^\top}{s},
$$

$m_i=\mathbf1\{i\in S\}$；此处用 $m$ 避免和支持集大小 $s$ 混淆。Softmax 则为 $\operatorname{Diag}(p)-pp^\top$。前者只依赖哪些坐标被选中，不依赖支持集内各概率的具体大小。

实际反向不需要构造 $K\times K$ 矩阵。给定上游向量 $v$，原文式 (14) 为

$$
(Jv)_i=m_i\left(v_i-\frac1s\sum_{j\in S}v_j\right).
$$

解释就是“把非支持位置的梯度置零，在支持集内减去梯度平均值”。对手算例子 $S=\{2,3\}$，有

$$
J=\begin{pmatrix}0&0&0\\0&1/2&-1/2\\0&-1/2&1/2\end{pmatrix}.
$$

无需对排序操作本身求一个全局光滑导数；支持集切换点可采用广义 Jacobian 的约定。变换的不可微边界与后面的损失处处可微，是两个不同事实。

### 5.2 需要认真对待的失败条件

若支持集只含一个元素，$J=0$。对注意力中间层，这意味着经该注意力打分路径回传的局部梯度会消失；未选中的位置在局部区域也不通过 $p$ 直接得到梯度。错误选中某个词后，学习信号可能不足。

这不是说某个位置一旦归零就永远不能恢复：其他样本、共享参数、其他网络路径和分数变化都可能改变支持集。但它确实要求控制打分尺度、温度和初始化，并监测过早 one-hot 化。

反向的非零部分可在已保存支持集索引时用 $O(s)$ 计算；在普通稠密张量实现里，写出一个长度 $K$ 的梯度以及布尔掩码仍可能需要 $O(K)$ 的访存。论文的算术稀疏性结论不能不加条件地变成 GPU 吞吐保证。

## 6. Sparsemax Loss：仅替换概率映射为什么不够

### 6.1 直接对零概率取对数会出问题

标准单标签交叉熵为 $-\log p_k$。Sparsemax 可能把真实类概率设为零，损失变成无穷。加 epsilon 虽可避免数值无穷，原文式 (18) 指出这一直接改造不再保留所需的凸性；在真实类位于零概率平坦区时，还可能遇到没有有效恢复信号的问题。

作者选择从**希望得到的梯度**出发：与 Softmax 的 $p-e_k$ 一样，希望

$$
\nabla_z L_{\mathrm{sp}}(z;k)=\operatorname{sparsemax}(z)-e_k.
$$

原文式 (20) 构造出

$$
L_{\mathrm{sp}}(z;k)=-z_k+
\frac12\sum_{j\in S(z)}(z_j^2-\tau(z)^2)+\frac12.
$$

因为支持集内 $\partial\tau/\partial z_j=1/s$，对平方阈值项求导后得到 $z_j-\tau=p_j$，而真实标签项提供 $-e_k$。即使真实类当前不在支持集中，损失对它的直接梯度仍为 $-1$，梯度下降会提高其分数。这与“任意下游损失经过一个零 Jacobian 的 Sparsemax 中间层”明显不同。

原文命题 3 给出：损失凸、非负、处处可微、平移不变；且

$$
L_{\mathrm{sp}}(z;k)=0
\ \Longleftrightarrow\ \operatorname{sparsemax}(z)=e_k
\ \Longleftrightarrow\ z_k\ge1+\max_{j\ne k}z_j.
$$

“损失处处可微”不意味着 Hessian 处处存在，也不意味着整个深度网络训练目标是凸函数。固定线性打分 $z=Wx+b$ 时，式 (15) 的正则化经验风险才保留这里相应的凸性。

### 6.2 一个更容易理解的等价构造

本报告用凸共轭作补充推导：定义

$$
\Phi(z)=\max_{p\in\Delta}\left[z^\top p-\tfrac12\|p\|^2\right],
\qquad L(z;q)=\Phi(z)-z^\top q+\tfrac12\|q\|^2.
$$

最优 $p$ 唯一，故 $\nabla\Phi(z)=\operatorname{sparsemax}(z)$；于是 $\nabla L=p-q$。代入支持集阈值，正好得到原文损失。它解释了为什么一个有分段边界的概率变换，仍能作为一个处处可微凸函数的梯度。后来的 Fenchel–Young 视角可统一这类构造，但不是说这些后续命名在 2016 年正文中已经全部提出。

### 6.3 为什么和 Huber 分类损失相连

二分类令真实类为 1，margin $t=z_1-z_2$。原文式 (23) 为

$$
L_{\mathrm{sp}}(t)=\begin{cases}
-t,&t\le-1,\\
(t-1)^2/4,&-1<t<1,\\
0,&t\ge1.
\end{cases}
$$

错误很大时是线性惩罚，中间区域是二次惩罚，达到正确单位间隔后为零；接合处函数和一阶导数都连续。它是 modified Huber 的分类形式，与回归里直接惩罚残差的 Huber 不应混为一谈，也不同于错误越大梯度越大的平方 hinge。

<figure class="paper-figure"><a href="/assets/papers/sparsemax/figure2-loss.png" target="_blank" rel="noopener"><img src="/assets/papers/sparsemax/figure2-loss.png" alt="原文 Figure 2：Sparsemax 分类损失与其他二分类损失" loading="lazy"></a><figcaption><p>原文 Figure 2，正式 PDF 第 5 页。横轴是 margin，不是 epoch；图中零损失区是间隔性质，不是测试集零错误率。绿色 hinge、红色 logistic 与蓝色 Sparsemax 的比较要同时关注曲线和梯度。版权归作者，学术评论引用。</p></figcaption></figure>

### 6.4 软标签与多标签

原文将多标签集合 $Y\ne\varnothing$ 转成概率目标 $q\in\Delta$；实验中对有效标签取均匀分布 $q_i=1/|Y|$。式 (26)–(27) 为

$$
L_{\mathrm{sp}}(z;q)=-q^\top z+
\frac12\sum_{j\in S(z)}(z_j^2-\tau^2)+\frac12\|q\|^2,
\qquad \nabla_zL=p-q.
$$

这里 $p$ 表示标签之间的概率分配，和独立二元 Logistic 的每个标签边际概率不是同一种建模假设。独立 sigmoid 可允许多个标签同时接近 1，而 Sparsemax 的总质量始终为 1，标签之间存在竞争。

部署时按原文选择 $\widehat Y=\{i:\operatorname{sparsemax}_i(tz)>0\}$，还要在验证集上调尺度 $t$。虽然没有另设正概率阈值，**仍然有控制支持集的超参数**。正文叙述写 $t\ge1$，实际搜索网格包含 $0.5$；本报告按具体实验网格记录，不把文字范围改成未经核实的统一说法。

## 7. 注意力模型：原论文具体替换了哪里

<figure class="paper-figure"><a href="/assets/papers/sparsemax/figure4-attention.png" target="_blank" rel="noopener"><img src="/assets/papers/sparsemax/figure4-attention.png" alt="原文 Figure 4：SNLI 的 GRU 注意力模型" loading="lazy"></a><figcaption><p>原文 Figure 4，正式 PDF 第 7 页。前提和假设输入不同 GRU；绿色部分是注意力机制。不是 Transformer 多头自注意力结构。版权归作者，学术评论引用。</p></figcaption></figure>

前提有 $L$ 个词，状态矩阵 $H=[h_1,\ldots,h_L]\in\mathbb R^{D\times L}$；假设最终状态为 $h_N\in\mathbb R^D$。原文式 (33)–(36) 的关键路径是

$$
z_t=v^\top\tanh(W_{pm}h_t+W_{hm}h_N+b_m),\qquad
p=\rho(z),\qquad r=Hp,
$$

$$
u=\tanh(W_{pu}r+W_{hu}h_N+b_u).
$$

$W$ 为匹配维度的可训练矩阵；$z\in\mathbb R^L$、$p\in\Delta^{L-1}$、$r,u\in\mathbb R^D$。$\rho$ 分别取 Softmax 或 Sparsemax；LogisticAttention 则每个词独立 sigmoid，不保证权重和为 1。最终从 $u$ 预测蕴含、矛盾、中立标签时，依然使用普通 Softmax 分类层。

因此要分开两种实验：多标签线性分类器使用 **Sparsemax Loss**；SNLI 网络只是把**中间注意力归一化**换成 Sparsemax，并不是把所有网络输出都改成本文损失。

Sparsemax 使 $r=\sum_{t\in S}p_th_t$ 仅依赖被选状态；但此前构造所有 GRU 状态、算所有分数的成本依然存在。要获得系统加速，必须有支持稀疏聚合的实现，不能仅因为公式里的求和变短就推断整体延迟按覆盖率同比下降。

## 8. 实验设置、原图和真实对比

### 8.1 合成数据：在稀疏比例估计上有较直接的收益

每个训练集 1,200 样本、测试集 1,000 样本；模拟带多个主题的文档。标签数 $K\in\{10,50\}$，词表大小等于 $K$；有效标签数由截断/拒绝采样的 Poisson 机制生成，文档长度也是 Poisson；平均文档长度 200–2,000。主题比例分均匀混合与 flat Dirichlet 随机混合两种。正文未明确给出所有 Poisson 参数及完整随机种子协议，复现时需要核实，不能自行填上后称为严格重现。

用线性打分模型分别最小化 soft-label Logistic/Softmax 损失与 Sparsemax Loss。正则化 $\lambda\in\{10^j:j=-9,\ldots,0\}$，5 折交叉验证。注意这里的“logistic estimator”是标签分布估计，不等同下一节独立二元标签基线。

评价为原文口径的平方误差 $\|q-p\|_2^2$ 的样本平均，以及 Jensen–Shannon divergence：

$$
\mathrm{JS}(q,p)=\tfrac12\mathrm{KL}(q\|m)+\tfrac12\mathrm{KL}(p\|m),\qquad m=(p+q)/2.
$$

作者称第一个指标为 MSE，但其定义没有额外除以类别数 $K$。两者都越低越好；普通 $\mathrm{KL}(q\|p)$ 遇到 $q_i>0,p_i=0$ 会为正无穷，因此不适合作为这里的通用比较指标。正文脚注对无穷符号的文字与标准定义有出入，本报告按 KL 的数学定义说明方向。

<figure class="paper-figure"><a href="/assets/papers/sparsemax/figure3-simulation.png" target="_blank" rel="noopener"><img src="/assets/papers/sparsemax/figure3-simulation.png" alt="原文 Figure 3：文档长度与比例估计误差" loading="lazy"></a><figcaption><p>原文 Figure 3，正式 PDF 第 6 页。四个子图保留完整坐标、误差条和图例：上排均匀混合，下排随机混合；左 $K=10$，右 $K=50$。红色对应 Softmax，蓝色对应 Sparsemax；实线与虚线区分 JSD/MSE。版权归作者，学术评论引用。</p></figcaption></figure>

读图结论：长度约 200–400 时两方法较接近；信号增强后，蓝色多数低于红色，作者解释为更容易找对稀疏支持集。图形仍有波动，不是每个子图随长度严格单调。正文没有表列每个点的精确值，也没有清晰给出误差条的全部统计协议；本报告不从像素猜出所谓“精确提升百分比”，更不把它当作真实语料性能。

### 8.2 多标签基准：必须同时看 micro 和 macro

| 数据集 | 模态 | 标签数 | 训练数 | 测试数 |
|---|---|---:|---:|---:|
| Scene | 图像特征 | 6 | 1,211 | 1,196 |
| Emotions | 音乐特征 | 6 | 393 | 202 |
| Birds | 音频特征 | 19 | 323 | 322 |
| CAL500 | 音乐特征 | 174 | 400 | 100 |
| Reuters RCV1 v2 | 文本 | 103 | 23,149 | 781,265 |

以上为原文表 1。全部删除无标签样本；除 Reuters 外做特征零均值、单位方差归一化。比较：独立二元 Logistic+验证阈值、Softmax 的均匀软标签损失+阈值，以及 Sparsemax Loss+验证尺度。三者均用 L-BFGS、最多 100 epochs；小数据集 5 折，Reuters 用留出验证集。

正式版第 7 页的正则化搜索为 $\lambda\in\{10^j:j=-8,\ldots,2\}$；独立 Logistic 阈值 $\delta\in\{0.05n:n=1,\ldots,10\}$；Softmax 阈值 $p_0\in\{n/K:n=1,\ldots,10\}$；Sparsemax 尺度 $t\in\{0.5n:n=1,\ldots,10\}$。这与某些早期页面摘录范围不同，应以所读正式版为准。

Micro-F1 先汇总所有标签 TP/FP/FN，再计算 $2TP/(2TP+FP+FN)$；Macro-F1 则先逐标签算 F1，再等权平均。Macro 更容易暴露低频类别问题；不能只挑有利指标。

<figure class="paper-figure"><a href="/assets/papers/sparsemax/table2-multilabel.png" target="_blank" rel="noopener"><img src="/assets/papers/sparsemax/table2-multilabel.png" alt="原文 Table 2：五个多标签基准的 micro/macro F1" loading="lazy"></a><figcaption><p>原文 Table 2，正式 PDF 第 6 页。每项按 micro / macro 给出，越高越好。版权归作者，学术评论引用。</p></figcaption></figure>

| 数据集 | Logistic micro / macro | Softmax micro / macro | Sparsemax micro / macro |
|---|---:|---:|---:|
| Scene | 70.96 / 72.95 | 74.01 / 75.03 | 73.45 / 74.57 |
| Emotions | 66.75 / 68.56 | 67.34 / 67.51 | 66.38 / 66.07 |
| Birds | 45.78 / 33.77 | 48.67 / 37.06 | 49.44 / 39.13 |
| CAL500 | 48.88 / 24.49 | 47.46 / 23.51 | 48.47 / 26.20 |
| Reuters | 81.19 / 60.02 | 79.47 / 56.30 | 80.00 / 61.27 |

具体判断：Birds 两项领先；CAL500 与 Reuters 只在 macro 上最优，micro 仍输给独立 Logistic；Scene 两项输给 Softmax，Emotions 两项都不是最优。Birds 的 macro 相对 Softmax 高 2.07 个百分点，Reuters 的 macro 高 4.97 个百分点；但 Reuters 的 micro 相对 Logistic 低 1.19 个百分点。这些是本报告差值计算，不是额外实验。

十个指标中获胜 4 次不等于“四个数据集胜出”，也不能把不同任务指标直接算成一个通用精度提升。表中没有多随机种子置信区间或显著性检验，较小差值应谨慎解释。

### 8.3 SNLI：精度接近，选择更紧凑

使用 SNLI 1.0、约 570,000 对英文句子，沿用官方 train/dev/test 划分；前提与假设分别进入 GRU。300 维 GloVe-840B 词向量冻结，再线性投影到 $D$ 维。正文未把全部隐藏维度、batch、训练停止规则和随机种子交代完整，本报告不把引用模型里的设定自动当作此实现已确认值。

优化器 Adam，学习率 $3\times10^{-4}$，$(\beta_1,\beta_2)=(0.9,0.999)$，$\epsilon=10^{-8}$；输入输出 dropout 0.1；L2 系数从 $\{0,10^{-4},3\times10^{-4},10^{-3}\}$ 选择。

<figure class="paper-figure"><a href="/assets/papers/sparsemax/table3-snli.png" target="_blank" rel="noopener"><img src="/assets/papers/sparsemax/table3-snli.png" alt="原文 Table 3：SNLI 开发集和测试集准确率" loading="lazy"></a><figcaption><p>原文 Table 3，正式 PDF 第 8 页。版权归作者，学术评论引用。</p></figcaption></figure>

| 模型 | Dev accuracy | Test accuracy |
|---|---:|---:|
| NoAttention | 81.84 | 80.99 |
| LogisticAttention | 82.11 | 80.84 |
| SoftAttention | 82.86 | 82.08 |
| SparseAttention | 82.52 | 82.20 |

本报告计算：Sparse 对 Soft 的 test 高 0.12 个百分点，dev 低 0.34 个百分点；Sparse 对 NoAttention 的 test 高 1.21 个百分点。原文脚注同时承认 Rocktäschel 等原实现报告 82.3%，其更复杂的逐词注意力系统为 83.5%；本文并没有在所有模型间取得最高 SNLI 准确率。

<figure class="paper-figure"><a href="/assets/papers/sparsemax/table4-selected-words.png" target="_blank" rel="noopener"><img src="/assets/papers/sparsemax/table4-selected-words.png" alt="原文 Table 4：非零注意力词的原始示例" loading="lazy"></a><figcaption><p>原文 Table 4，正式 PDF 第 8 页。粗体是非零注意力词，四例都预测正确；示例来源由作者注明为 Rocktäschel 等。保留完整前提、假设与标签，版权归作者，学术评论引用。</p></figcaption></figure>

比如“骑骆驼”对应假设“骑动物”，选中的词确实更容易直观看懂；但这四个例子是挑选展示，不是全部样本分布，也不是因果忠实度测试。开发集只选择 24.6% 前提词是更广泛的稀疏性统计；换算为 75.4% 未选中是本报告的补数计算，不能叫“75.4% 加速”或“75.4% 精度提升”。

## 9. 实现检查与本报告的小规模验证

没有在正式论文中找到可直接对应全部 2016 实验配置的原始仓库链接。本报告另核对作者研究方向延续的 [deep-spin/entmax](https://github.com/deep-spin/entmax)，它是**后续实现**，不是冒称为当年原实验代码。检查快照为 `c2bec6d5e7d649cba7766c2172d89123ec2a6d70`，日期 2026-12-02；代码文件标注 MIT 许可。

- `entmax/activations.py`：先减最大值，降序排序或选择 top-k 候选，累加、求支持集、算阈值，最后 clamp。
- 部分排序中的 $k$ 是搜索候选预算；若实际支持集尚未被包住，会按 $2k$ 扩大重算。它不是强制输出恰好 $k$ 个非零，也不能保证任意猜测的小 $k$ 一次即足够。
- 自定义 backward 对零输出位置置零，在非零位置减梯度均值，与式 (14) 一致。
- `entmax/losses.py` 的 SparsemaxLoss 显式保存并使用 $p-e_k$ 回传。这也印证了“激活梯度可能为零”和“配套分类损失仍有恢复梯度”不能混淆。
- 当前包同时实现 entmax、其他稀疏映射，不能把库里后来增加的所有功能算成 2016 年论文的贡献。

本报告独立编写了 NumPy 参考实现，执行 200 个 7 维随机向量的检查：非负与和为 1、平移不变性、损失非负、Jacobian 中心差分、损失梯度中心差分，以及手算例子与单元素支持集。随机种子 20261202，差分步长 $10^{-6}$；最大绝对误差约 **$5.69\times10^{-10}$**。

这仅验证公式与参考代码的一致性，没有验证 PyTorch 后续库所有路径，也没有复现 SNLI/F1、统计显著性或 GPU 性能。浮点边界应单独测试，不能在支持集恰好切换时期待普通中心差分给出同一个经典导数。

## 10. 创新、局限与今天如何看待这篇论文

### 10.1 我认为真正的贡献

单纯形投影算法本身已有更早工作，Sparsemax 的创新不能表述成“第一次发现如何投影”。论文把它系统化为概率映射，推导可训练的 Jacobian，并构造与映射配套、可处理真实类零概率的凸损失，再验证分类和注意力两个用途。这种“映射—梯度—损失”的完整设计比单独截断小概率更重要。

它将可导的软注意力和离散选择之间留出一条中间路线：支持集是数据依赖的、概率连续变化，但可以落到严格零。其意义也包括可解释性展示，而非只能用平均准确率涨了多少评价。

### 10.2 不应过度外推的地方

| 限制 | 具体后果 |
|---|---|
| 注意力支持集边界不可微，单点支持 Jacobian 为零 | 应监测饱和和训练稳定性；不能笼统称“处处可微注意力” |
| 输出稀疏不等于参数稀疏 | 没有自动删除 GRU/Transformer 权重，也没有直接压缩 KV cache |
| 打分与排序仍有成本 | 在 GPU 上可能比高度融合的 Softmax 更慢；正文没有现代设备吞吐基准 |
| 输出分布归一化为 1 | 不能不经评估取代所有独立多标签 sigmoid 边际模型 |
| 对分数尺度敏感 | 稀疏率需要验证，不是完全免超参数的 top-k 替代 |
| 稀疏注意力只是信息展示 | 不保证因果忠实度、校准、鲁棒性或公平性 |
| 原实验规模与架构限制 | 不能从 GRU/SNLI 直接推出大模型预训练与长文本表现 |
| 配套损失不是负对数似然 | 零损失和精确概率是不同概念，不能直接沿用 likelihood/perplexity 解读 |

从今天的视角，可将它视为稀疏概率建模的一篇基础论文。后续 $\alpha$-entmax 提供 Softmax 与 Sparsemax 之间的更广泛家族，Sparsemax 对应 $\alpha=2$；这属于后续研究，不是原论文对现代 Transformer 的完整答案。若要在大模型采用，应把 Sparsemax、entmax、Softmax 和实际稀疏内核放在相同预算下重新比较。

## 11. 可执行的复现与后续实验建议

以下是本报告提出的研究计划，未声称已经执行。

1. **先验证算法而非只看分类分数。** 覆盖同分、全负值、单点支持、阈值等号、超大共同偏移与 masking；前向验证投影和 KKT，非边界点验证 Jacobian。全部候选被 mask 时须先定义语义，不能让全 $-\infty$ 产生 NaN 后再补救。
2. **拆开损失与注意力两个用途。** 分类头对比原文配套损失、Softmax CE 与 sigmoid BCE；中间注意力保持最终分类损失一致。记录真实类不在支持集时的恢复过程，避免混淆两种梯度机制。
3. **控制尺度和支持集。** 在相同模型上扫描 $t$，报告平均、分位数支持集大小与 singleton 比例，同时给 accuracy/F1、校准误差和训练曲线。不要只挑一个高稀疏率图片。
4. **重新做系统成本比较。** 对相同设备、dtype、batch 和候选长度，分别测打分、排序/选择、概率映射、稀疏聚合、完整前后向时间和峰值显存。给出 dense 与真正 sparse 实现，避免以理论非零数代替实测吞吐。
5. **检验解释是否忠实。** 对高权重词、低权重词和随机词做删除/替换干预，统计输出变化；与同稀疏率 top-k、熵正则等控制组比较，并分短句、长句、否定和多跳样本。
6. **补足可靠性。** 固定数据划分、随机种子、停止条件和超参数搜索预算，至少多个独立训练种子；SNLI 的 0.12 点差值尤其需要置信区间或配对检验。对多标签同时报告 micro/macro、预测标签数、空预测率与每类表现。

对用户关注的通信模型，也可把路径/角度候选的权重映射作为探索方向，但这是本报告的迁移建议：应验证弱路径是否被误删、真实路径数变化和低 SNR 时的支持稳定性，不能将文本实验当作通感结果。

## 参考资料与图表出处

1. Martins, A. F. T.; Astudillo, R. F. (2016). [From Softmax to Sparsemax](https://proceedings.mlr.press/v48/martins16.html). ICML 2016，PMLR 48:1614–1623；[正式正文](https://proceedings.mlr.press/v48/martins16.pdf)、[补充证明](https://proceedings.mlr.press/v48/martins16-supp.pdf)。本报告原公式编号均按正式版。
2. [Martins 本人主页](https://andre-martins.github.io/)；[Astudillo 本人主页](https://ramon-astudillo.github.io/)。当前团队方向与职务核验日 2026-12-02，历史署名以论文首页为准。
3. [deep-spin/entmax](https://github.com/deep-spin/entmax/tree/c2bec6d5e7d649cba7766c2172d89123ec2a6d70)：后续研究实现；参考 `activations.py`、`losses.py`，非完整原实验复现。
4. [Sparse Sequence-to-Sequence Models，ACL 2019](https://aclanthology.org/P19-1146/)：后续 entmax 方向；其结果没有混入本报告原论文的实验表。
5. 原始 Figure 1/2/3/4 分别取自正文 PDF 第 3/5/6/7 页，Table 2/3/4 分别取自第 6/8/8 页。保留坐标、图例、所有比较项和原图注；仅裁除无关正文并提高渲染分辨率。论文版权归 2016 年作者，图表在此用于有出处的学术评论，不将公开访问误称为已核实的任意再许可。

报告中的 KKT 分步说明、统一正则化/凸共轭视角、手算例子、差值计算、数值核验与研究建议均明确区分于作者原始实验。
