# 福耀智析 · 资本的透光率

用 Power BI 分析福耀玻璃的盈利质量、现金流与资本回报，并与信义玻璃、耀皮玻璃对比。24 页交互报表覆盖 2020 年中报至 2026 年中报，共 13 个报告期。另附 Windows 本地助手，支持直接问数、风险筛查和六种格式导出。

![财务综合首页，切换量利组合与现金流向](demo/02%20财务综合首页.gif)

[财务分析报告](docs/财务分析报告.pdf) · [逐页动图](demo/) · [课堂汇报](docs/课堂汇报.pptx) · [详细操作指南](docs/使用指南.md) · [导出样例](examples/)

## 获取项目

~~~powershell
git clone --depth 1 https://github.com/sttyyy/fuyao-powerbi.git
cd fuyao-powerbi
~~~

也可以[下载 ZIP](https://github.com/sttyyy/fuyao-powerbi/archive/refs/heads/main.zip)，完整解压到本机可写目录。公开下载无需项目密钥。

| 使用方式 | 入口 | 需要的环境 |
| --- | --- | --- |
| 阅读结论或观看演示 | [PDF](docs/财务分析报告.pdf) 或 [25 个动图](demo/) | 浏览器即可 |
| 筛选、钻取和模拟 | [离线报表](src/福耀玻璃财务分析_离线浏览.pbix) | Windows 和支持自定义视觉对象的 [Power BI Desktop](https://powerbi.microsoft.com/desktop/) |
| 直接问数、风险筛查和导出 | 根目录的 Fuyao.exe | 同上，设置 Desktop 为 PBIX 默认打开程序。无需安装 Python |

## 第一次打开

1. 用 Desktop 打开 src 下的 PBIX。数据已嵌入，**无需刷新**。模型可能保留制作时的本地路径，仓库中的底表供核对使用，若要刷新请先在 Power Query 中核对数据源路径。
2. 编辑模式下按住 **Ctrl** 单击“进入报告”和导航按钮。图表内的标签、年份和滑块直接操作。首页选至少两期后点击“播放”。
3. 进入[杜邦分析](demo/12%20杜邦分析体系.gif)，拖动净利率观察 ROE，再点“恢复实际值”。进入[同业对标](demo/13%20财务同业对标分析.gif)，选择三家公司都有年报的年份。
4. 要体验问数，请运行 **Fuyao.exe**，密钥留空，点击“打开全新报表”，保持设置窗口运行。在新窗口进入“福耀智析”，选择福耀玻璃、年报和 2020–2025 年，输入“近三年营收和净利润对比”。在“导出与预览”生成文件，结果保存在用户主目录的“福耀智析导出”文件夹。

![盈利质量问数演示](demo/25%20福耀智析%20·%20盈利质量问数.gif)

直接打开离线 PBIX 时没有本机服务。若问数或导出断开，请关闭旧版助手，确认本机 127.0.0.1 的 18858 端口可用，再从助手打开新副本。不要转发含会话标识的临时报表。若组织策略限制 EXE 或自定义视觉对象，请使用 PDF 和动图。

## 数据与解读

- [底表](data/)包含 4,236 条财务记录，按公司、报告期末和科目唯一标识。[原始工作簿](data/raw/)和[附注](data/附注/)可用于追溯。金额以人民币元存储，每股收益为元/股，导出示例中的金额换算为亿元。
- 报表同时保留合计和明细，汇总时应选定科目。年度同比请比较相同报告类型。详见[数据来源与勾稽](data/数据来源与勾稽.md)。
- 模拟结果不会写回原数据。风险提示用于课堂讨论和进一步核验，不构成审计意见或投资建议。

## 从源码运行与验证

在 Windows 项目根目录执行。测试环境为 Python 3.14.5，需包含 Tkinter 和微软雅黑字体。源码与预打包程序任选一种启动，避免端口冲突。

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -B src/smoke_test.py
.\.venv\Scripts\python.exe src/assistant.py
~~~

离线测试在临时目录生成 PBIX 副本，检查页数、财务记录、审计筛查及 XLSX、DOCX、PPTX、HTML、PDF、PNG 输出。PNG 使用现有样图验证写入。测试不启动 Desktop，不验证界面交互或在线接口。[原交付版验收记录](docs/验收记录.txt)另列人工检查范围。

如需重新打包，在根目录执行以下命令。生成文件位于 src/dist/Fuyao.exe。

~~~powershell
.\.venv\Scripts\python.exe -m pip install pyinstaller==6.22.3
Push-Location src
..\.venv\Scripts\python.exe -m PyInstaller Fuyao.spec
Pop-Location
~~~

## 可选联网功能与许可

在线解读使用 DeepSeek，搜索使用博查。可在助手中配置或使用环境变量 DEEPSEEK_API_KEY 和 BOCHA_API_KEY。已有本机配置可能被复用，留空不会清除。在线请求可能发送问题、对话和所选指标并产生费用。“保存并测试”会实际调用接口。请勿提交密钥或敏感信息。

[src/skills](src/skills/) 保留 PPT Master 和 Financial Services 的相关规则及许可。第三方材料遵循各自许可，详见[使用指南](docs/使用指南.md)。
