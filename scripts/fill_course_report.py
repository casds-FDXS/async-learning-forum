from __future__ import annotations

import sys
from pathlib import Path

from docx import Document
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


WORK_NAME = "AI协作学习论坛"
TITLE = f"{WORK_NAME}课程设计报告"


def set_run_font(run, font="宋体", size=11, bold=False):
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)
    run.font.size = Pt(size)
    run.bold = bold


def set_para_text(paragraph, text, font="宋体", size=11, bold=False, align=None):
    paragraph.clear()
    run = paragraph.add_run(text)
    set_run_font(run, font=font, size=size, bold=bold)
    if align is not None:
        paragraph.alignment = align


def set_cell_text(cell, text):
    cell.text = text
    for paragraph in cell.paragraphs:
        for run in paragraph.runs:
            set_run_font(run, size=10.5)


def apply_base_styles(doc):
    styles = doc.styles
    for style_name in ["Normal", "Body Text"]:
        if style_name in styles:
            style = styles[style_name]
            style.font.name = "宋体"
            style._element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")
            style.font.size = Pt(11)
    for style_name, size in [("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)]:
        if style_name in styles:
            style = styles[style_name]
            style.font.name = "黑体"
            style._element.rPr.rFonts.set(qn("w:eastAsia"), "黑体")
            style.font.size = Pt(size)
            style.font.bold = True


def add_heading(doc, text, level=1):
    paragraph = doc.add_heading(text, level=level)
    for run in paragraph.runs:
        set_run_font(run, font="黑体", size={1: 16, 2: 14, 3: 12}.get(level, 12), bold=True)
    return paragraph


def add_para(doc, text, first_line=True):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.line_spacing = 1.35
    paragraph.paragraph_format.space_after = Pt(6)
    if first_line:
        paragraph.paragraph_format.first_line_indent = Pt(22)
    run = paragraph.add_run(text)
    set_run_font(run)
    return paragraph


def add_item(doc, text, marker="要点"):
    return add_para(doc, f"{marker}：{text}", first_line=False)


def add_numbered_item(doc, number, text):
    return add_para(doc, f"{number}. {text}", first_line=False)


def add_code_block(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.left_indent = Pt(18)
    paragraph.paragraph_format.right_indent = Pt(6)
    paragraph.paragraph_format.space_before = Pt(3)
    paragraph.paragraph_format.space_after = Pt(6)
    for line_index, line in enumerate(text.split("\n")):
        if line_index:
            paragraph.add_run("\n")
        run = paragraph.add_run(line)
        set_run_font(run, font="Consolas", size=9.5)
    return paragraph


def add_table(doc, headers, rows, widths=None):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.style = "Table Grid"
    header_cells = table.rows[0].cells
    for index, header in enumerate(headers):
        set_cell_text(header_cells[index], header)
        header_cells[index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for paragraph in header_cells[index].paragraphs:
            paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
            for run in paragraph.runs:
                run.bold = True
    for row in rows:
        cells = table.add_row().cells
        for index, value in enumerate(row):
            set_cell_text(cells[index], str(value))
            cells[index].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    if widths:
        for row in table.rows:
            for index, width in enumerate(widths):
                row.cells[index].width = Inches(width)
    doc.add_paragraph()
    return table


def remove_template_body(doc):
    start_index = None
    for index, paragraph in enumerate(doc.paragraphs):
        if paragraph.text.strip().startswith("1. 产品概述"):
            start_index = index
            break
    if start_index is None:
        raise RuntimeError("未找到正文起始段落：1. 产品概述")
    for paragraph in list(doc.paragraphs[start_index:]):
        paragraph._element.getparent().remove(paragraph._element)


def fill_cover(doc):
    for paragraph in doc.paragraphs:
        text = paragraph.text.strip()
        if text == "课程设计报告":
            set_para_text(paragraph, TITLE, font="黑体", size=24, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER)
        elif "1.1 产品名称智能协同学习论坛" in text:
            set_para_text(paragraph, "1.1 产品名称：AI协作学习论坛")
        elif text == "1.2 解决的核心痛点（用户最烦什么？）":
            break
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                if "智能协同学习论坛" in cell.text:
                    set_cell_text(cell, cell.text.replace("智能协同学习论坛", WORK_NAME))


def write_report(doc):
    add_heading(doc, "1. 产品概述", 1)
    add_heading(doc, "1.1 产品名称", 2)
    add_para(doc, "本作品名称为“AI协作学习论坛”。它是一个面向课程讨论、小组协作和学习反思场景的本地原型系统。系统通过论坛承载学生发帖与评论，并把 AI 智能体嵌入讨论流程，使 AI 不只是回答问题，而是以学生讨论者、专家评估者、答疑助教和苏格拉底式思考教练等不同角色参与学习过程。")

    add_heading(doc, "1.2 解决的核心痛点（用户最烦什么？）", 2)
    add_para(doc, "在课程讨论和小组学习中，用户最困扰的不是“没有地方发言”，而是讨论质量难以持续提升。很多讨论会停留在表面观点，缺少追问、证据和阶段性整理；学生遇到概念问题时，也常常得不到及时、分层、耐心的解释。")
    add_item(doc, "讨论容易浅层化：学生回复有时只是表达同意或简单补充，缺少论证链条。")
    add_item(doc, "反馈不够及时：教师或助教无法随时参与每一个小组讨论。")
    add_item(doc, "观点难以打磨：学生有初步想法，但不知道如何把它变成可论证的观点。")
    add_item(doc, "公共讨论和个人草稿容易混在一起：一些未成熟想法不适合直接发布到评论区。")

    add_heading(doc, "1.3 目标用户与典型使用场景（谁会在什么时候用？）", 2)
    add_para(doc, "目标用户主要包括参与课程讨论的学生、小组协作成员，以及需要观察讨论质量的课程教师或助教。系统适合课堂延伸讨论、课后小组协作、资料分享、阶段成果复盘等场景。")
    add_table(doc, ["用户类型", "典型场景", "核心需求"], [
        ["学生", "发帖、评论、提出疑问", "获得及时反馈，理解概念，改进表达"],
        ["小组成员", "围绕共同任务讨论方案", "聚焦分歧，整理证据，形成共识"],
        ["教师/助教", "观察讨论质量和阶段成果", "发现问题，进行总结和引导"],
        ["项目展示者", "课程作业演示和原型说明", "展示 AI 产品设计、提示词工程和接口联调能力"],
    ], widths=[1.1, 2.1, 2.7])

    add_heading(doc, "2. 用户需求与产品功能设计", 1)
    add_heading(doc, "2.1 用户需求描述（用户想要什么？）", 2)
    add_para(doc, "用户希望在一个轻量、可本地运行的讨论环境中完成课程学习交流，并在关键节点获得 AI 支持。学生希望 AI 能读懂帖子上下文，而不是脱离讨论单独回答；教师希望系统能够帮助提升讨论质量，而不是让 AI 直接替学生完成答案。")
    add_item(doc, "基础论坛需求：能够查看板块、发布帖子、进入帖子详情、发表评论。")
    add_item(doc, "上下文理解需求：AI 回复需要基于帖子正文、已有评论和用户勾选的指定评论。")
    add_item(doc, "分角色协作需求：不同学习任务需要不同 AI 行为，例如同学式补充、专家式点评、助教式答疑。")
    add_item(doc, "私有思考需求：学生需要一个不污染公共评论区的想法打磨窗口。")
    add_item(doc, "演示与部署需求：项目应能本地启动，也能支持同一局域网下双端访问。")

    add_heading(doc, "2.2 产品功能设计（我做了什么来满足需求？）", 2)
    add_para(doc, "系统围绕“论坛讨论 + 多智能体协作”设计功能。前端提供讨论页面和智能体控制台，后端提供统一 API、数据存储、参数校验和模型调用能力。")
    add_table(doc, ["功能模块", "设计内容", "满足的需求"], [
        ["板块与帖子", "首页、板块列表、帖子列表、帖子详情、创建帖子", "形成课程讨论基本空间"],
        ["评论系统", "用户可在帖子下回复，数据保存到本地 JSON", "支持延时讨论和过程沉淀"],
        ["智能体协助", "学生讨论、专家评估、答疑三类公共智能体", "从不同任务切入提升讨论质量"],
        ["评论勾选", "用户可选择一条或多条评论作为重点上下文", "让 AI 聚焦具体分歧或问题"],
        ["@ 触发", "评论中输入 @学生、@专家、@答疑 触发 AI", "降低调用门槛，让 AI 自然进入讨论"],
        ["苏格拉底区", "独立多轮追问窗口，调用预览接口不落库", "保护个人草稿，帮助学生打磨想法"],
        ["后台管理", "管理员口令、统计概览、限制发言、隐藏/恢复记录", "方便演示和维护讨论数据"],
        ["局域网访问", "前端代理 /api 到本机后端", "让手机或另一台电脑也能访问论坛内容"],
    ], widths=[1.2, 2.4, 2.3])
    add_para(doc, "简化功能流程如下：")
    add_code_block(doc, "用户进入论坛 -> 选择板块 -> 查看/发布帖子 -> 发表评论\n        |\n        +-> 勾选评论或输入问题 -> 调用指定智能体 -> 后端构造提示词 -> AI 生成回复 -> 页面展示结果\n        |\n        +-> 在想法打磨区输入草稿 -> 苏格拉底追问 -> 私有多轮对话，不写入公共评论区")

    add_heading(doc, "3. 技术实现方案", 1)
    add_heading(doc, "3.1 系统架构简图", 2)
    add_para(doc, "项目采用前后端分离的本地原型结构。前端使用 HTML、Bootstrap 5 和原生 JavaScript；后端使用 Django 提供 API；数据暂存于本地 JSON 文件；AI 能力通过 DeepSeek 模型接口接入。")
    add_code_block(doc, "浏览器/手机\n   |  HTTP 请求\n前端静态页面 Tzy1234\n   |  /api 请求或前端代理\nDjango 后端 backend/forum_api\n   |  参数校验 + 提示词构建 + 数据读写\n本地 JSON 数据 backend/data/data.json\n   |\nDeepSeek 模型接口（未配置 Key 时使用模拟回复兜底）")
    add_table(doc, ["层次", "主要文件/目录", "职责"], [
        ["前端展示层", "Tzy1234/*.html, assets/js, assets/css", "页面渲染、表单提交、智能体按钮、苏格拉底对话窗口"],
        ["接口服务层", "backend/forum_api/views.py", "接收请求、校验参数、组织返回数据"],
        ["提示词层", "backend/forum_api/prompt_service.py", "根据 agentType 构造不同智能体提示词"],
        ["AI 调用层", "backend/forum_api/ai_service.py", "调用 DeepSeek 或返回模拟 AI 回复"],
        ["数据层", "backend/forum_api/storage_service.py, backend/data/data.json", "读写板块、帖子、评论和管理记录"],
    ], widths=[1.3, 2.4, 2.2])

    add_heading(doc, "3.2 提示词设计", 2)
    add_para(doc, "提示词设计的核心思想是“角色明确、上下文完整、输出有边界”。系统不是把用户问题直接丢给模型，而是先注入帖子标题、帖子正文、板块信息、全部评论、被勾选评论、本次问题、角色职责和强约束。")
    add_table(doc, ["智能体", "agentType", "职责", "输出风格"], [
        ["学生讨论智能体", "student_participant", "自然加入讨论，接住前面同学的话，补充观点或追问", "轻松、自然、像真实同学"],
        ["专家评估智能体", "expert_evaluator", "评估讨论质量、论证完整性、证据充分性", "直接但不压人，给出可执行建议"],
        ["答疑智能体", "qa_tutor", "解释概念、澄清误区、给出下一步学习建议", "清楚、耐心、像助教"],
        ["苏格拉底提问智能体", "socratic_coach", "通过连续追问帮助学生打磨想法", "温和、启发式，不直接代写答案"],
    ], widths=[1.3, 1.5, 2.1, 1.6])
    add_para(doc, "提示词原文摘录如下，实际运行时会动态拼入帖子和评论上下文：")
    add_code_block(doc, "你是“学生讨论智能体（STUDENT）”。\n角色身份与职责：你像班里一个认真但不端着的同学，刚读完帖子和评论，准备顺着大家的话接一句。\n输出要求：控制在 80-160 字，像真实同学在评论区发言。先回应前面内容，再给一个小补充或问题。\n强约束：只能基于可见上下文回答；信息不足时说明还需要补充什么；不要使用元话语开场。")
    add_para(doc, "设计说明：角色用于控制 AI 的任务边界，任务说明用于告诉模型“要解决什么问题”，输出格式用于限制回复长度和结构，强约束用于防止编造事实、暴露提示词或输出不自然的角色声明。")
    add_para(doc, "多轮对话模板主要用于苏格拉底想法打磨区。前端会把历史对话和本轮输入合并为 question，后端仍使用同一个 `/api/ai/preview` 接口返回内容，但不会写入公共评论区。")
    add_code_block(doc, "学生：我觉得协作学习的关键是观点碰撞，但不知道怎么论证。\n苏格拉底：你说的“观点碰撞”具体发生在哪个环节？它只是意见不同，还是包含证据交换和理解修正？\n学生：可能是讨论中互相反驳。\n苏格拉底：那你能不能找一个例子，说明反驳之后谁的理解发生了改变？")

    add_heading(doc, "3.3 异常处理（AI 输出不对或格式乱了怎么办？）", 2)
    add_para(doc, "系统在后端和前端都加入了基础异常处理，尽量保证课程演示不中断。")
    add_item(doc, "参数校验：缺少 agentType、postId，或 selectedCommentIds 格式错误时，后端返回统一 JSON 错误。")
    add_item(doc, "上下文校验：勾选的评论 ID 必须存在，避免 AI 分析不存在的内容。")
    add_item(doc, "模型兜底：未配置 DeepSeek API Key 或真实调用失败时，可返回“模拟 AI 回复”，保证本地演示可继续。")
    add_item(doc, "输出清洗：后端会过滤“从某某角度/作为某某智能体”等不自然元话语句子，让回复更接近正常人类发言。")
    add_item(doc, "私有/公共分离：公共 AI 使用 `/api/ai/generate` 写入评论区，苏格拉底区使用 `/api/ai/preview` 不落库。")
    add_item(doc, "局域网代理：前端代理服务可把 `/api` 转发到本机后端，解决其他设备能打开页面但拿不到论坛内容的问题。")

    add_heading(doc, "4. 测试与效果评估", 1)
    add_heading(doc, "4.1 测试结果与分析（我试了哪些例子？效果如何？）", 2)
    add_para(doc, "项目已完成后端自动化测试、Django 系统检查、前端 JS 语法检查、JSON 数据解析检查和文档编码检查。最近一次后端自动化测试结果为 27/27 通过。")
    add_table(doc, ["测试类型", "测试内容", "结果"], [
        ["Django 系统检查", "检查后端配置、路由和应用加载", "通过，无系统错误"],
        ["后端自动化测试", "健康检查、发帖、评论、AI 生成、AI 预览、管理接口、输出清洗等", "27/27 通过"],
        ["前端 JS 检查", "检查 assets/js 下脚本语法", "通过"],
        ["数据文件检查", "检查 backend/data/data.json 是否为合法 UTF-8 JSON", "通过"],
        ["接口联调", "验证 `/api/ping`、帖子详情、评论、AI 生成和预览链路", "可正常返回统一 JSON"],
        ["局域网访问", "验证前端代理模式可支持手机/另一台电脑访问论坛内容", "形成可复用启动说明"],
    ], widths=[1.4, 3.2, 1.3])
    add_para(doc, "典型测试案例包括：创建帖子和评论、调用专家评估智能体分析指定评论、在评论中输入 @答疑 自动触发答疑智能体、在苏格拉底区输入未成熟观点并进行多轮追问。测试结果表明，系统能够按照设计区分公共 AI 回复和私有 AI 预览，且接口返回格式统一。")

    add_heading(doc, "4.2 用户体验自评（我自己/朋友用起来感觉怎么样？）", 2)
    add_para(doc, "从使用体验看，系统比普通问答页更贴近真实课程讨论。用户不需要重新描述完整背景，AI 可以直接读取帖子和评论上下文；勾选评论后，AI 能聚焦指定分歧进行分析；苏格拉底区把个人草稿和公共讨论分开，减少了学生“还没想清楚就发布”的压力。")
    add_para(doc, "仍然存在的体验限制是：当前项目使用本地 JSON 文件存储，适合课程原型和演示，但不适合高并发或长期多人使用；局域网演示时需要确认端口、防火墙和设备网络环境。")

    add_heading(doc, "5. 项目总结与反思", 1)
    add_heading(doc, "5.1 项目完成情况总结（做完了什么，是否达到预期）", 2)
    add_para(doc, "本项目已完成一个可本地运行、可演示、可继续迭代的 AI 协作学习论坛原型。系统实现了板块、帖子、评论、AI 回复、@ 智能体、评论勾选、三类协同、苏格拉底私有追问区、轻量后台管理和局域网访问说明等功能，基本达到课程设计预期。")
    add_para(doc, "从 AI 产品角度看，本项目完成了从“单次问答”到“嵌入学习流程”的设计转变：AI 不再只是一个万能助手，而是根据学习任务拆分为不同智能体，分别承担讨论推进、质量评估、概念答疑和思考引导。")

    add_heading(doc, "5.2 遇到的问题及解决过程（卡在哪里？怎么搞定的？）", 2)
    add_item(doc, "AI 回复容易模板化。解决方式是重新设计四类智能体提示词，并加入后端输出清洗，过滤不自然的角色声明。", "问题一")
    add_item(doc, "公共讨论和个人思考混在一起。解决方式是增加 `/api/ai/preview`，让苏格拉底追问只在私有窗口展示，不写入评论区。", "问题二")
    add_item(doc, "其他设备能打开页面但无法加载论坛内容。解决方式是新增前端代理服务，将局域网设备访问的 `/api` 转发到本机后端。", "问题三")
    add_item(doc, "本地演示需要管理但不希望暴露 Django 默认后台。解决方式是默认关闭 `/admin/`，改为独立轻量管理页面并使用 `X-Admin-Token`。", "问题四")
    add_item(doc, "数据和文档中出现编码显示问题。解决方式是统一使用 UTF-8，并补充编码检查与文档整理。", "问题五")

    add_heading(doc, "5.3 待改进方向与未来扩展计划（如果继续做，会优化什么？）", 2)
    add_numbered_item(doc, 1, "将本地 JSON 文件存储升级为 SQLite 或 MySQL，增强数据一致性和多人使用能力。")
    add_numbered_item(doc, 2, "增加用户登录、身份权限和更细的课程/小组空间管理。")
    add_numbered_item(doc, 3, "为 AI 调用增加 requestId、耗时统计和质量评分，方便分析生成效果。")
    add_numbered_item(doc, 4, "增加 Playwright 前端端到端测试，覆盖真实浏览器中的发帖、评论和 AI 调用流程。")
    add_numbered_item(doc, 5, "增加更多学习型智能体，例如资料推荐智能体、辩论反方智能体、学习计划智能体。")
    add_numbered_item(doc, 6, "优化移动端布局和局域网一键启动体验，让课堂现场演示更顺滑。")

    add_heading(doc, "5.4 课程学习心得（对 AI 产品思维、提示词的新认识）", 2)
    add_para(doc, "通过本次课程设计，我对 AI 产品开发和提示词工程有了更具体的认识。提示词不是简单写一句“请回答问题”，而是要结合产品场景、用户任务、可见上下文和输出约束进行系统设计。尤其是在多智能体场景中，角色边界越清晰，AI 回复越容易贴近真实使用需求。")
    add_para(doc, "我也认识到，AI 产品的价值不只在于模型能力本身，还在于交互流程和系统边界。例如同样是生成文字，写入公共评论区和只在私有思考区预览，带来的学习体验完全不同。一个好的 AI 产品需要把模型能力放到合适的位置，让用户更容易思考、表达和协作，而不是简单替用户完成答案。")

    add_heading(doc, "附录", 1)
    add_heading(doc, "演示视频链接", 2)
    add_para(doc, "本次提交暂不附单独视频链接。现场演示可使用以下地址：本机访问 `http://127.0.0.1:5500/index.html`；局域网访问可参考 `read/04_局域网连接说明.md`。")
    add_heading(doc, "更多测试案例截图", 2)
    add_para(doc, "可补充截图页面包括：首页板块列表、帖子详情页、AI 协作控制台、苏格拉底想法打磨区、后台管理页面和局域网访问页面。当前项目已在 `read/综合测试报告.txt` 中记录主要测试结论。")


def main():
    if len(sys.argv) != 3:
        raise SystemExit("Usage: fill_course_report.py TEMPLATE_DOCX OUTPUT_DOCX")
    template = Path(sys.argv[1])
    output = Path(sys.argv[2])
    doc = Document(template)
    apply_base_styles(doc)
    fill_cover(doc)
    remove_template_body(doc)
    write_report(doc)
    for paragraph in doc.paragraphs:
        if paragraph.text.strip():
            paragraph.paragraph_format.widow_control = True
    doc.save(output)
    print(output)


if __name__ == "__main__":
    main()
