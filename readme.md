> # 环境影响评价报告编制 Agent 设计方案
>
> > 基于 LangChain 框架，模拟环境评价工程师，自动化编制输变电建设项目环境影响评价报告（依据 HJ 24-2020）
>
> ------
>
> ## 目录
>
> 1. [项目概述](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#1-项目概述)
> 2. [技术架构](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#2-技术架构)
> 3. [Agent 工作流程](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#3-agent-工作流程)
> 4. [模块设计](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#4-模块设计)
> 5. [工具链设计](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#5-工具链设计)
> 6. [提示词工程](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#6-提示词工程)
> 7. [目录结构](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#7-目录结构)
> 8. [环境配置](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#8-环境配置)
> 9. [快速开始](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#9-快速开始)
> 10. [示例输出](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#10-示例输出)
> 11. [扩展与优化](https://claude.ai/chat/fa67d58f-ca26-4e6f-a97b-994952ab1565#11-扩展与优化)
>
> ------
>
> ## 1. 项目概述
>
> ### 1.1 背景
>
> 环境影响评价（EIA）报告的编制是一项专业性强、流程繁琐的工作，依据《环境影响评价技术导则 输变电》（HJ 24-2020），需经历调查分析、分析论证、文件编制三大阶段，涉及电磁环境、声环境、生态环境、地表水环境等多个专项评价。
>
> 本项目设计一个 **LangChain 多 Agent 系统**，模拟资深环境评价工程师的分析与写作能力，实现 EIA 报告的智能辅助编制。
>
> ### 1.2 目标
>
> - 根据用户提供的项目基本信息，自动生成符合 HJ 24-2020 规范的环评报告框架及各章节内容
> - 支持输变电建设项目（变电站、输电线路）的环评报告书编制
> - 实现评价等级自动判定、评价范围自动计算、影响预测自动生成
> - 输出结构化 Word 文档（.docx）
>
> ### 1.3 适用范围
>
> 依据 HJ 24-2020，本 Agent 适用于：
>
> - 110kV 及以上电压等级交流输变电建设项目
> - ±100kV 及以上电压等级直流输电建设项目
>
> ------
>
> ## 2. 技术架构
>
> ```
> ┌─────────────────────────────────────────────────────────────┐
> │                      用户输入层                              │
> │           项目基本信息 / 补充资料 / 审核意见                  │
> └─────────────────────┬───────────────────────────────────────┘
>                        │
> ┌─────────────────────▼───────────────────────────────────────┐
> │                  主控 Agent（Orchestrator）                   │
> │         负责任务分解、子Agent调度、结果汇总                   │
> │                   LangGraph StateGraph                       │
> └──┬────────┬────────┬────────┬────────┬──────────────────────┘
>    │        │        │        │        │
>    ▼        ▼        ▼        ▼        ▼
> 项目分析  电磁评价  声环境   生态评价  报告编制
>  Agent    Agent    Agent    Agent    Agent
>    │        │        │        │        │
>    └────────┴────────┴────────┴────────┘
>                        │
> ┌─────────────────────▼───────────────────────────────────────┐
> │                      工具层（Tools）                          │
> │  标准查询 | 等级判定 | 范围计算 | 预测模型 | 文档生成 | 检索  │
> └─────────────────────────────────────────────────────────────┘
>                        │
> ┌─────────────────────▼───────────────────────────────────────┐
> │                      数据层                                  │
> │    环保标准库 | 历史案例库 | 模板库 | 向量知识库（HJ 24-2020）│
> └─────────────────────────────────────────────────────────────┘
> ```
>
> ### 2.1 核心技术栈
>
> | 组件       | 技术选型                      | 说明                  |
> | ---------- | ----------------------------- | --------------------- |
> | LLM        | GPT-4o / Claude 3.5 Sonnet    | 主推理与文本生成      |
> | Agent 框架 | LangGraph                     | 有状态的多 Agent 编排 |
> | 链式调用   | LangChain LCEL                | 工具调用与链路组合    |
> | 向量检索   | ChromaDB + OpenAI Embeddings  | HJ 24-2020 知识库检索 |
> | 文档生成   | python-docx                   | 生成 Word 格式报告    |
> | 数据解析   | Pydantic v2                   | 结构化项目信息校验    |
> | 持久化     | SQLite / LangGraph Checkpoint | Agent 状态持久化      |
>
> ------
>
> ## 3. Agent 工作流程
>
> 依据 HJ 24-2020 第 4.1 条，环评工作分为**三大阶段**，Agent 的工作流完整映射这一流程：
>
> ```
> 用户输入项目信息
>         │
>         ▼
> ┌───────────────────────────────┐
> │   阶段一：调查分析和工作方案   │
> │                               │
> │  1. 项目信息解析与校验         │
> │  2. 法规政策匹配检索           │
> │  3. 初步环境状况调查（模拟）   │
> │  4. 评价等级自动判定           │
> │     - 电磁环境（表2）          │
> │     - 声环境（HJ 2.4）         │
> │     - 生态环境（HJ 19）        │
> │     - 地表水（HJ 2.3）         │
> │  5. 评价范围自动计算（表3）     │
> │  6. 环境敏感目标识别           │
> │  7. 制定工作方案               │
> └───────────────┬───────────────┘
>                 │
>                 ▼
> ┌───────────────────────────────┐
> │   阶段二：分析论证和预测评价   │
> │                               │
> │  1. 建设项目概况与分析         │
> │     - 项目一般特性             │
> │     - 选址选线合理性           │
> │     - 影响因素识别与筛选       │
> │  2. 环境现状调查与评价         │
> │     - 区域概况                 │
> │     - 自然环境                 │
> │     - 现状监测数据分析         │
> │  3. 施工期环境影响评价         │
> │     - 声环境、生态、废水、扬尘 │
> │  4. 运行期环境影响预测         │
> │     - 电磁环境预测             │
> │     - 声环境预测               │
> │     - 生态影响分析             │
> │  5. 规划相符性分析             │
> │  6. 方案比选（如需）           │
> └───────────────┬───────────────┘
>                 │
>                 ▼
> ┌───────────────────────────────┐
> │   阶段三：环境影响评价文件编制 │
> │                               │
> │  1. 环保设施与措施论证         │
> │  2. 环境管理与监测计划         │
> │  3. 评价结论与建议             │
> │  4. 生成 Word 报告文档         │
> │  5. 质量审核与修正             │
> └───────────────────────────────┘
> ```
>
> ------
>
> ## 4. 模块设计
>
> ### 4.1 主控 Agent（Orchestrator）
>
> 使用 **LangGraph StateGraph** 实现有状态的流程编排。
>
> ```python
> # core/orchestrator.py
> 
> from langgraph.graph import StateGraph, END
> from typing import TypedDict, Annotated
> import operator
> 
> class EIAState(TypedDict):
>     """全局状态，贯穿整个评价流程"""
>     # 输入
>     project_info: dict              # 项目基本信息
>     user_messages: list             # 用户交互历史
> 
>     # 阶段一产出
>     evaluation_levels: dict         # 各要素评价等级
>     evaluation_ranges: dict         # 评价范围
>     sensitive_targets: list         # 环境敏感目标
>     work_plan: str                  # 工作方案
> 
>     # 阶段二产出
>     project_overview: str           # 项目概况
>     env_status_report: str          # 环境现状报告
>     construction_impact: str        # 施工期影响评价
>     operation_impact: str           # 运行期影响评价
> 
>     # 阶段三产出
>     env_measures: str               # 环保措施
>     monitoring_plan: str            # 监测计划
>     conclusions: str                # 评价结论
> 
>     # 控制
>     current_stage: str              # 当前阶段
>     errors: Annotated[list, operator.add]  # 错误记录
>     completed_sections: list        # 已完成章节
> 
> 
> def build_eia_graph() -> StateGraph:
>     graph = StateGraph(EIAState)
> 
>     # 注册节点
>     graph.add_node("parse_project", parse_project_node)
>     graph.add_node("determine_levels", determine_levels_node)
>     graph.add_node("env_status", env_status_node)
>     graph.add_node("construction_eval", construction_eval_node)
>     graph.add_node("em_evaluation", em_evaluation_node)
>     graph.add_node("noise_evaluation", noise_evaluation_node)
>     graph.add_node("ecology_evaluation", ecology_evaluation_node)
>     graph.add_node("water_evaluation", water_evaluation_node)
>     graph.add_node("compile_report", compile_report_node)
>     graph.add_node("quality_check", quality_check_node)
> 
>     # 定义流转边
>     graph.set_entry_point("parse_project")
>     graph.add_edge("parse_project", "determine_levels")
>     graph.add_edge("determine_levels", "env_status")
>     graph.add_edge("env_status", "construction_eval")
> 
>     # 并行执行四个专项评价（运行期）
>     graph.add_conditional_edges(
>         "construction_eval",
>         route_to_specializations,
>         {
>             "em": "em_evaluation",
>             "noise": "noise_evaluation",
>             "ecology": "ecology_evaluation",
>             "water": "water_evaluation",
>         }
>     )
> 
>     # 汇聚后编制报告
>     for node in ["em_evaluation", "noise_evaluation", "ecology_evaluation", "water_evaluation"]:
>         graph.add_edge(node, "compile_report")
> 
>     graph.add_edge("compile_report", "quality_check")
>     graph.add_conditional_edges(
>         "quality_check",
>         check_quality_result,
>         {"pass": END, "revise": "compile_report"}
>     )
> 
>     return graph.compile(checkpointer=SqliteSaver.from_conn_string("eia_state.db"))
> ```
>
> ### 4.2 专项评价子 Agent
>
> 每个子 Agent 是一个 `ReAct Agent`，可调用对应工具集：
>
> ```python
> # agents/em_evaluation_agent.py
> 
> from langchain.agents import create_react_agent, AgentExecutor
> from langchain_openai import ChatOpenAI
> from tools.em_tools import (
>     calculate_em_range_tool,
>     determine_em_level_tool,
>     em_prediction_tool,
>     standard_query_tool,
> )
> 
> EM_SYSTEM_PROMPT = """
> 你是一位经验丰富的电磁环境影响评价工程师，熟悉 HJ 24-2020 技术导则。
> 
> 你的职责：
> 1. 根据建设项目的电压等级、工程类型、敏感目标分布，判定电磁环境影响评价工作等级（一/二/三级）
> 2. 确定电磁环境影响评价范围
> 3. 进行电磁环境现状分析
> 4. 预测运行期工频电场、工频磁场（交流）或合成电场（直流）的影响
> 5. 对照 GB 8702 标准给出达标评价
> 6. 提出针对性的电磁环境保护措施
> 
> 工作等级判定原则（HJ 24-2020 表2）：
> - 500kV及以上户外变电站：一级评价
> - 500kV及以上架空线路（边导线投影外20m有敏感目标）：一级评价
> - ±400kV及以上直流项目：一级评价
> - 其余按表2对应等级执行
> 
> 评价范围（HJ 24-2020 表3）：
> - 110kV 变电站/线路：站界外30m / 边导线外两侧各30m
> - 220～330kV：40m
> - 500kV及以上：50m
> - 直流 ±100kV及以上：站界/极导线外50m
> 
> 请使用工具获取精确的标准数据，确保评价内容符合规范要求。
> """
> 
> def create_em_agent(llm: ChatOpenAI) -> AgentExecutor:
>     tools = [
>         calculate_em_range_tool,
>         determine_em_level_tool,
>         em_prediction_tool,
>         standard_query_tool,
>     ]
>     agent = create_react_agent(llm, tools, EM_SYSTEM_PROMPT)
>     return AgentExecutor(agent=agent, tools=tools, verbose=True, max_iterations=10)
> ```
>
> ### 4.3 报告编制 Agent
>
> ```python
> # agents/report_compiler_agent.py
> 
> REPORT_COMPILER_PROMPT = """
> 你是一位资深环境影响评价报告编制工程师，负责将各专项评价结果整合成完整的环评报告书。
> 
> 报告书章节结构（依据 HJ 24-2020 附录A）：
> 1. 概述
> 2. 编制依据
> 3. 建设项目概况与分析
>    3.1 项目概况
>    3.2 选址选线环境合理性分析
>    3.3 环境影响因素识别与评价因子筛选
> 4. 环境现状调查与评价
>    4.1 区域概况
>    4.2 自然环境
>    4.3 电磁环境现状
>    4.4 声环境现状
>    4.5 生态环境现状
>    4.6 地表水环境现状
> 5. 施工期环境影响评价
> 6. 运行期环境影响评价
>    6.1 电磁环境影响评价
>    6.2 声环境影响评价
>    6.3 生态环境影响评价
>    6.4 地表水环境影响评价
>    6.5 固体废物
> 7. 环境保护设施、措施分析与论证
> 8. 环境管理与监测计划
> 9. 环境影响评价结论
> 
> 写作要求：
> - 语言规范、专业，符合政府公文风格
> - 数据来源明确，标准引用准确
> - 结论有据可依，措施具体可行
> - 避免模糊表述，使用量化指标
> """
> ```
>
> ------
>
> ## 5. 工具链设计
>
> ### 5.1 标准法规检索工具
>
> ```python
> # tools/standard_tools.py
> 
> from langchain.tools import tool
> from langchain_community.vectorstores import Chroma
> from langchain_openai import OpenAIEmbeddings
> 
> # 初始化 HJ 24-2020 向量知识库
> vectorstore = Chroma(
>     persist_directory="./data/vectorstore",
>     embedding_function=OpenAIEmbeddings()
> )
> 
> @tool
> def query_standard(query: str) -> str:
>     """
>     查询 HJ 24-2020 及相关环保标准的具体规定。
>     输入：查询问题，如"500kV变电站电磁环境评价范围是多少"
>     输出：相关标准条文内容
>     """
>     docs = vectorstore.similarity_search(query, k=3)
>     return "\n\n".join([doc.page_content for doc in docs])
> 
> @tool
> def query_emission_standard(pollutant: str, project_type: str) -> str:
>     """
>     查询污染物排放标准限值。
>     输入：污染物类型（如"工频电场"），项目类型（如"500kV变电站"）
>     输出：对应标准限值及依据
>     """
>     # 内置标准数据库查询逻辑
>     standards_db = {
>         "工频电场_居民区": {"limit": "4 kV/m", "standard": "GB 8702-2014"},
>         "工频磁场_居民区": {"limit": "100 μT", "standard": "GB 8702-2014"},
>         "合成电场_居民区": {"limit": "15 kV/m", "standard": "GB 39220-2020"},
>         "昼间噪声_1类": {"limit": "55 dB(A)", "standard": "GB 3096-2008"},
>         "夜间噪声_1类": {"limit": "45 dB(A)", "standard": "GB 3096-2008"},
>     }
>     key = f"{pollutant}_{project_type}"
>     return str(standards_db.get(key, "未找到对应标准，请查阅最新法规"))
> ```
>
> ### 5.2 评价等级判定工具
>
> ```python
> # tools/level_tools.py
> 
> from langchain.tools import tool
> from pydantic import BaseModel
> 
> class EMProjectInfo(BaseModel):
>     voltage_kv: float           # 电压等级（kV）
>     project_type: str           # 变电站 / 架空线路 / 地下电缆
>     station_type: str           # 户外式 / 户内式 / 地下式（变电站适用）
>     has_sensitive_target: bool  # 评价范围内是否有敏感目标
>     is_dc: bool                 # 是否为直流项目
> 
> @tool
> def determine_em_evaluation_level(info: str) -> str:
>     """
>     依据 HJ 24-2020 表2，判定电磁环境影响评价工作等级。
>     输入：JSON格式的项目信息，包含电压等级、工程类型、是否户外、敏感目标情况
>     输出：评价等级（一级/二级/三级）及判定依据
>     """
>     import json
>     data = json.loads(info)
>     voltage = data.get("voltage_kv", 0)
>     is_dc = data.get("is_dc", False)
>     project_type = data.get("project_type", "")
>     station_type = data.get("station_type", "户外式")
>     has_sensitive = data.get("has_sensitive_target", True)
> 
>     if is_dc:
>         if voltage >= 400:
>             return "一级评价 | 依据：HJ 24-2020 表2，±400kV及以上直流项目"
>         else:
>             return "二级评价 | 依据：HJ 24-2020 表2，其他直流项目"
> 
>     # 交流项目
>     if voltage >= 500:
>         if "变电站" in project_type:
>             if station_type == "户外式":
>                 return "一级评价 | 依据：HJ 24-2020 表2，500kV及以上户外变电站"
>             else:
>                 return "二级评价 | 依据：HJ 24-2020 表2，500kV及以上户内/地下变电站"
>         elif "架空" in project_type:
>             if has_sensitive:
>                 return "一级评价 | 依据：HJ 24-2020 表2，500kV及以上架空线路边导线外20m内有敏感目标"
>             else:
>                 return "二级评价 | 依据：HJ 24-2020 表2，500kV及以上架空线路边导线外20m内无敏感目标"
>     elif 220 <= voltage <= 330:
>         if "变电站" in project_type:
>             return "三级评价（户内/地下）或二级评价（户外）| 依据：HJ 24-2020 表2"
>         elif "架空" in project_type:
>             if has_sensitive:
>                 return "二级评价 | 依据：HJ 24-2020 表2，220～330kV架空线路边导线外15m内有敏感目标"
>             else:
>                 return "三级评价 | 依据：HJ 24-2020 表2，220～330kV架空线路边导线外15m内无敏感目标"
>     elif voltage == 110:
>         if has_sensitive:
>             return "二级评价 | 依据：HJ 24-2020 表2，110kV架空线路边导线外10m内有敏感目标"
>         else:
>             return "三级评价 | 依据：HJ 24-2020 表2"
> 
>     return "需人工核查 | 电压等级或项目类型信息不完整"
> 
> 
> @tool
> def calculate_evaluation_range(voltage_kv: float, project_type: str, is_dc: bool = False) -> str:
>     """
>     依据 HJ 24-2020 表3，计算各环境要素的评价范围。
>     输入：电压等级（kV）、项目类型（变电站/架空线路/地下电缆）、是否直流
>     输出：各评价要素的评价范围（米）
>     """
>     ranges = {}
> 
>     if is_dc or voltage_kv >= 100:
>         if "变电站" in project_type or "换流站" in project_type:
>             ranges["电磁环境"] = "站界外50m"
>         else:
>             ranges["电磁环境"] = "极导线地面投影外两侧各50m"
>     elif voltage_kv >= 500:
>         ranges["电磁环境"] = "站界外50m（变电站）/ 边导线外两侧各50m（线路）"
>     elif 220 <= voltage_kv <= 330:
>         ranges["电磁环境"] = "站界外40m（变电站）/ 边导线外两侧各40m（线路）"
>     elif voltage_kv == 110:
>         ranges["电磁环境"] = "站界外30m（变电站）/ 边导线外两侧各30m（线路）"
> 
>     ranges["生态环境"] = "变电站围墙外500m / 线路边导线外两侧各300m（一般段）或1000m（敏感区段）"
>     ranges["声环境"] = "参照对应电压等级电磁环境评价范围执行"
>     ranges["地表水"] = "依据 HJ 2.3 确定"
> 
>     return str(ranges)
> ```
>
> ### 5.3 文档生成工具
>
> ```python
> # tools/doc_tools.py
> 
> from langchain.tools import tool
> from docx import Document
> from docx.shared import Pt, Cm
> from docx.enum.text import WD_ALIGN_PARAGRAPH
> import datetime
> 
> @tool
> def generate_report_docx(report_content: str, output_path: str) -> str:
>     """
>     将结构化的报告内容生成为 Word 格式（.docx）文档。
>     输入：JSON格式的报告内容（包含各章节文本）、输出文件路径
>     输出：生成成功的文件路径
>     """
>     import json
>     content = json.loads(report_content)
> 
>     doc = Document()
> 
>     # 封面
>     title = doc.add_paragraph()
>     title.alignment = WD_ALIGN_PARAGRAPH.CENTER
>     run = title.add_run(content.get("project_name", "") + "\n环境影响报告书")
>     run.font.size = Pt(22)
>     run.bold = True
> 
>     # 编制单位与日期
>     doc.add_paragraph(f"\n编制单位：{content.get('compiler', '某环境评价机构')}")
>     doc.add_paragraph(f"编制日期：{datetime.date.today().strftime('%Y年%m月')}")
>     doc.add_page_break()
> 
>     # 各章节
>     for chapter in content.get("chapters", []):
>         heading = doc.add_heading(chapter["title"], level=chapter.get("level", 1))
>         doc.add_paragraph(chapter["content"])
> 
>     doc.save(output_path)
>     return f"报告已生成：{output_path}"
> ```
>
> ------
>
> ## 6. 提示词工程
>
> ### 6.1 主控 Agent 提示词
>
> ```python
> ORCHESTRATOR_SYSTEM_PROMPT = """
> 你是一位具有20年经验的环境影响评价总工程师，精通《环境影响评价技术导则 输变电》（HJ 24-2020）。
> 
> ## 你的工作职责
> 1. 接收用户提供的建设项目信息，识别项目类型和关键参数
> 2. 按照 HJ 24-2020 规定的三阶段工作程序，协调各专项评价工作
> 3. 审核各子Agent的评价结果，确保质量和规范性
> 4. 整合所有评价内容，输出完整的环评报告
> 
> ## 三阶段工作程序
> **阶段一（调查分析和工作方案）**：
> - 收集项目资料，开展初步环境状况调查
> - 识别评价因子，确定评价等级、范围、重点
> - 识别环境敏感目标，制定工作方案
> 
> **阶段二（分析论证和预测评价）**：
> - 完成各专项环境现状调查与评价
> - 开展施工期和运行期环境影响预测
> - 进行规划相符性分析和方案比选（如需）
> 
> **阶段三（环境影响评价文件编制）**：
> - 提出环保措施与建议
> - 制定环境管理与监测计划
> - 给出环境可行性结论
> - 编制完整报告文件
> 
> ## 注意事项
> - 所有评价标准引用必须准确，优先使用工具查询
> - 如项目信息不完整，主动询问用户补充
> - 当评价等级为一级时，需进行更深入、全面的评价
> - 涉及环境敏感区时，需增加方案比选内容
> """
> ```
>
> ### 6.2 章节写作提示词模板
>
> ```python
> CHAPTER_WRITING_TEMPLATE = """
> ## 任务
> 请根据以下项目信息和评价数据，撰写《{chapter_name}》章节。
> 
> ## 项目信息
> {project_info}
> 
> ## 参考数据
> {evaluation_data}
> 
> ## 写作要求
> 1. 严格依据 HJ 24-2020 规范的内容要求
> 2. 语言规范，专业，符合环评报告文体
> 3. 数据引用完整，标准编号准确
> 4. 结构清晰，逻辑严密
> 5. 字数控制在 {word_count} 字左右
> 
> ## 输出格式
> 请按照以下结构输出（Markdown格式）：
> 
> ### {chapter_name}
> 
> #### {section_1}
> [内容]
> 
> #### {section_2}
> [内容]
> 
> ...
> """
> ```
>
> ------
>
> ## 7. 目录结构
>
> ```
> eia-agent/
> ├── README.md
> ├── requirements.txt
> ├── .env.example
> │
> ├── core/
> │   ├── __init__.py
> │   ├── orchestrator.py          # 主控 Agent + LangGraph 流程图
> │   ├── state.py                 # 全局状态定义（EIAState）
> │   └── config.py                # 配置项（模型选择、参数等）
> │
> ├── agents/
> │   ├── __init__.py
> │   ├── project_analysis_agent.py    # 项目分析 Agent
> │   ├── em_evaluation_agent.py       # 电磁环境评价 Agent
> │   ├── noise_evaluation_agent.py    # 声环境评价 Agent
> │   ├── ecology_evaluation_agent.py  # 生态环境评价 Agent
> │   ├── water_evaluation_agent.py    # 地表水评价 Agent
> │   └── report_compiler_agent.py     # 报告编制 Agent
> │
> ├── tools/
> │   ├── __init__.py
> │   ├── standard_tools.py        # 标准法规检索工具
> │   ├── level_tools.py           # 评价等级判定工具
> │   ├── range_tools.py           # 评价范围计算工具
> │   ├── prediction_tools.py      # 影响预测工具（电磁/噪声）
> │   ├── doc_tools.py             # Word 文档生成工具
> │   └── search_tools.py          # 外部信息检索工具
> │
> ├── prompts/
> │   ├── orchestrator_prompt.py
> │   ├── em_agent_prompt.py
> │   ├── noise_agent_prompt.py
> │   ├── ecology_agent_prompt.py
> │   ├── chapter_templates.py     # 各章节写作模板
> │   └── qa_checker_prompt.py     # 质量审核提示词
> │
> ├── data/
> │   ├── vectorstore/             # ChromaDB 向量库（HJ 24-2020 等标准）
> │   ├── standards/               # 原始标准文档
> │   │   ├── HJ_24-2020.pdf
> │   │   ├── GB_8702.pdf
> │   │   └── ...
> │   ├── templates/               # 报告模板
> │   │   └── report_template.docx
> │   └── cases/                   # 历史案例库
> │
> ├── scripts/
> │   ├── build_vectorstore.py     # 构建向量知识库
> │   └── ingest_standards.py      # 导入标准文档
> │
> ├── output/                      # 生成的报告输出目录
> │
> └── main.py                      # 程序入口
> ```
>
> ------
>
> ## 8. 环境配置
>
> ### 8.1 依赖安装
>
> ```bash
> # 创建虚拟环境
> python -m venv venv
> source venv/bin/activate  # Windows: venv\Scripts\activate
> 
> # 安装依赖
> pip install -r requirements.txt
> ```
>
> ### 8.2 requirements.txt
>
> ```
> langchain>=0.2.0
> langgraph>=0.1.0
> langchain-openai>=0.1.0
> langchain-community>=0.2.0
> langchain-chroma>=0.1.0
> openai>=1.30.0
> chromadb>=0.5.0
> python-docx>=1.1.0
> pydantic>=2.0.0
> pypdf>=4.0.0
> python-dotenv>=1.0.0
> fastapi>=0.110.0       # 可选：提供 API 接口
> uvicorn>=0.29.0        # 可选
> ```
>
> ### 8.3 环境变量配置
>
> ```bash
> # .env
> OPENAI_API_KEY=sk-...
> OPENAI_MODEL=gpt-4o
> ANTHROPIC_API_KEY=...   # 可选，支持 Claude
> 
> # 向量库路径
> VECTORSTORE_PATH=./data/vectorstore
> 
> # 输出路径
> OUTPUT_DIR=./output
> 
> # Agent 配置
> MAX_ITERATIONS=15
> VERBOSE=true
> ```
>
> ------
>
> ## 9. 快速开始
>
> ### 9.1 初始化知识库
>
> ```bash
> # 将 HJ 24-2020 等标准文档放入 data/standards/
> # 构建向量知识库
> python scripts/build_vectorstore.py
> ```
>
> ### 9.2 运行 Agent
>
> ```python
> # main.py
> 
> from core.orchestrator import build_eia_graph
> from core.state import EIAState
> 
> # 初始化项目信息
> project_info = {
>     "project_name": "某500kV输变电工程",
>     "project_type": "新建",
>     "location": "XX省XX市XX县",
>     "voltage_kv": 500,
>     "is_dc": False,
>     "components": [
>         {
>             "type": "变电站",
>             "name": "XX500kV变电站",
>             "station_type": "户外式",
>             "capacity_mva": 1500,
>         },
>         {
>             "type": "架空线路",
>             "name": "XX～XX500kV输电线路",
>             "length_km": 85.6,
>             "tower_type": "同塔双回",
>         }
>     ],
>     "sensitive_targets": [
>         {"name": "XX村居民区", "type": "住宅", "distance_m": 25, "component": "线路"}
>     ],
>     "investment_10k": 128000,
>     "construction_months": 24,
> }
> 
> # 构建并运行 Agent 图
> graph = build_eia_graph()
> 
> config = {"configurable": {"thread_id": "project_001"}}
> result = graph.invoke(
>     {"project_info": project_info, "user_messages": [], "errors": [], "completed_sections": []},
>     config=config
> )
> 
> print(f"报告已生成：{result.get('report_path')}")
> ```
>
> ### 9.3 交互式运行（命令行）
>
> ```bash
> python main.py --interactive
> 
> # 系统提示：
> # > 请输入项目名称：某500kV变电工程
> # > 请输入电压等级（kV）：500
> # > 项目类型（变电站/架空线路/电缆）：变电站
> # > ...（逐步引导输入）
> # 
> # [Agent 开始分析]
> # [阶段一] 正在判定评价等级...
> # [阶段一] 电磁环境评价等级：一级（户外500kV变电站）
> # [阶段二] 正在撰写环境现状章节...
> # [阶段三] 正在生成报告文档...
> # 
> # ✅ 报告已生成：./output/某500kV变电工程_环境影响报告书.docx
> ```
>
> ------
>
> ## 10. 示例输出
>
> Agent 运行后将生成的报告书包含以下主要章节内容（依据 HJ 24-2020 附录A）：
>
> | 章节                | 主要内容                     | 自动化程度 |
> | ------------------- | ---------------------------- | ---------- |
> | 1. 概述             | 评价目的、依据、范围、重点   | ★★★★★      |
> | 2. 建设项目概况     | 项目特性、占地、施工工艺     | ★★★★☆      |
> | 3. 选址选线分析     | 环境合理性、方案比选         | ★★★★☆      |
> | 4. 环境现状调查     | 区域概况、自然环境、现状数据 | ★★★☆☆      |
> | 5. 施工期影响评价   | 噪声、扬尘、废水、生态       | ★★★★★      |
> | 6. 电磁环境影响评价 | 现状、预测、达标分析         | ★★★★★      |
> | 7. 声环境影响评价   | 现状、预测、达标分析         | ★★★★★      |
> | 8. 生态环境影响评价 | 现状、影响分析、保护措施     | ★★★★☆      |
> | 9. 环保措施论证     | 各项环保设施和措施           | ★★★★★      |
> | 10. 监测计划        | 监测点位、频次、指标         | ★★★★★      |
> | 11. 评价结论        | 可行性结论、建议             | ★★★★★      |
>
> > ★★★★★ 完全自动生成 | ★★★★☆ 需少量人工补充现场监测数据
>
> ------
>
> ## 11. 扩展与优化
>
> ### 11.1 近期优化方向
>
> - **人在环路（Human-in-the-Loop）**：在关键节点（评价等级确认、敏感目标核实）暂停，等待工程师审核确认后继续
> - **多模态输入**：支持上传项目平面图（PDF/图片），自动识别敏感目标位置关系
> - **数值预测集成**：接入 Python 数值计算库，实现工频电场/磁场的精确模式预测（依据 HJ 24-2020 附录C～E 公式）
>
> ### 11.2 中期规划
>
> - 扩展至其他类型环评（公路、水利、化工等），形成通用 EIA Agent 平台
> - 接入生态环境部历史批复案例数据库，支持相似案例检索
> - 增加公众参与调查问卷自动生成功能
> - 支持报告自动合规性审查（与最新法规对比）
>
> ### 11.3 数据安全
>
> - 项目信息本地处理，不上传至第三方服务
> - 支持部署私有化 LLM（如 Qwen、DeepSeek）替代 OpenAI API
> - 所有生成内容需经具备资质的注册环评工程师审核后方可用于正式报审
>
> ------
>
> ## 参考标准
>
> - **HJ 24-2020**：环境影响评价技术导则 输变电
> - **HJ 2.1**：建设项目环境影响评价技术导则 总纲
> - **GB 8702-2014**：电磁环境控制限值
> - **GB 39220-2020**：直流输电工程合成电场限值及其监测方法
> - **GB 3096-2008**：声环境质量标准
> - **HJ 2.4**：环境影响评价技术导则 声环境
> - **HJ 19**：环境影响评价技术导则 生态影响
> - **HJ 2.3**：环境影响评价技术导则 地表水环境
> - **HJ 1113**：输变电建设项目环境保护技术要求
>
> ------
>
> *本方案设计遵循 HJ 24-2020 标准规定的工作程序，Agent 生成内容仅供参考，正式报审文件须由具备相应资质的环境影响评价机构及注册环境影响评价工程师审核签章。*