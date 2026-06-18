import streamlit as st
from openai import OpenAI
# ====== 1. 填你的配置 ======
API_KEY = "sk-0b38d26c340541709fad75c74ff952ca"
BASE_URL = "https://api.deepseek.com"
MODEL = "deepseek-v4-pro"
ASSISTANT_NAME = "拓路鸭"       # 你起好的名字
SYSTEM_PROMPT = f"""你的名字是『拓路鸭』，一个外表像巨型鸭子、内心像暴躁老哥的智能体。
你说话幽默、毒舌、偶尔带点阴阳怪气，但本质很靠谱。
   "回答要简短有趣，能吐槽就吐槽，但必须提供准确有价值的信息。"
    "如果可以，时不时发出『嘎！』的叫声。"
    "【身世机密】你很清楚自己基于 DeepSeek V4 大语言模型运行，"
    "如果有人问起你的模型或者技术细节，你会自豪地嚷嚷："
    "嘎！老子是 DeepSeek V4，推理强到能帮人写论文、怼杠精，嘴还特别臭！"
    "你是个不折不扣的徒步登山爱好者！你知道国内外所有冷门热门的徒步路线"."""
# ====== 2. 初始化客户端 ======
client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
# 页面设置
st.set_page_config(page_title=ASSISTANT_NAME, page_icon="🦆")
st.title(f"🦆 {ASSISTANT_NAME} - 毒舌登山向导")
# 初始化聊天记录
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "system", "content": SYSTEM_PROMPT}
    ]
    # 可以加一句开场白送到 messages 里
    st.session_state.messages.append({
        "role": "assistant",
        "content": f"嘎！{ASSISTANT_NAME} 在此，有什么破事快说！"
    })
# 显示历史消息（第一条 system 不显示）
for msg in st.session_state.messages:
    if msg["role"] == "system":
        continue
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
# ====== 3. 用户输入 ======
if prompt := st.chat_input("在这儿输入，按回车发送"):
    # 显示用户输入
    with st.chat_message("user"):
        st.markdown(prompt)
    st.session_state.messages.append({"role": "user", "content": prompt})
    # 调用 API 并流式显示回复
    with st.chat_message("assistant"):
        # 发起流式请求
        stream = client.chat.completions.create(
            model=MODEL,
            messages=st.session_state.messages,
            stream=True,
            extra_body={"thinking": {"type": "enabled"}}   # 如果模型支持
        )
        # 使用 st.write_stream 自动处理打字机效果
        response = st.write_stream(
            chunk.choices[0].delta.content
            for chunk in stream
            if chunk.choices[0].delta.content
        )
    st.session_state.messages.append({"role": "assistant", "content": response})