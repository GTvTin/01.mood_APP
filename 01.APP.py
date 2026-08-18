from random import choices

import streamlit as st
import os
import json
from datetime import datetime

from httpx2 import delete
from openai import OpenAI

# 配置
st.set_page_config(
    page_title="Simple 心情小站",
    page_icon="🐱",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'About': "# 🌷 Simple 的心情小站\n\n随时找我聊聊，我会认真听，用心答。"
    }
)

#当前会话标识
def current_session_name():
    mood = st.session_state.get("mood", "开心")
    if not mood.strip():
        mood = "日常"
    # 格式：年月日_心情（例如 2026-08-18_焦虑）
    return datetime.now().strftime("%Y-%m-%d %H-%M-%S") + "_" + mood

#保存会话信息
def save_session():
    if st.session_state.current_session:
        session_data = {
            "current_session": st.session_state.current_session,
            "messages": st.session_state.messages,
            "nick_name": st.session_state.nick_name,
            "mood": st.session_state.mood
        }
        if not os.path.exists("sessions"):
            os.mkdir("sessions")
        # 保存数据
        with open(f"sessions/{st.session_state.current_session}.json", "w", encoding="utf-8") as f:
            json.dump(session_data, f, ensure_ascii=False, indent=2)

# 加载所有会话信息
def load_sessions():
    session_list = []
    if os.path.exists("sessions"):
        file_list = os.listdir("sessions")
        for file_name in file_list:
            if file_name.endswith(".json"):
                session_list.append(file_name[:-5])
    session_list.sort(reverse=True)
    return session_list

# 加载选中会话信息
def load_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            with open(f"sessions/{session_name}.json", "r", encoding="utf-8") as f:
                session_data = json.load(f)
                st.session_state.messages = session_data["messages"]
                st.session_state.nick_name = session_data["nick_name"]
                st.session_state.nature = session_data["nature"]
                st.session_state.current_session = session_name
    except FileNotFoundError:
        st.error("加载会话信息出错")

# 删除会话信息
def delete_session(session_name):
    try:
        if os.path.exists(f"sessions/{session_name}.json"):
            os.remove(f"sessions/{session_name}.json")
            if session_name == st.session_state.current_session:
                st.session_state.messages = []
                st.session_state.current_session = current_session_name()
    except FileNotFoundError:
        st.error("删除会话失败！")

# 标题
st.title("🌷 Simple 的心情小站")
st.logo("resources/logo.jpg")

#缓存数据
if "messages" not in st.session_state:
    st.session_state.messages = []
if "nick_name" not in st.session_state:
    st.session_state.nick_name = "猫猫"
if "mood" not in st.session_state:
    st.session_state.mood = "开心"
if "current_session" not in st.session_state:
    st.session_state.current_session = current_session_name()
st.caption(f" 本次会话开始于 {st.session_state.current_session.replace('_', ' ').replace('-', ':')}")
#展示聊天信息
for message in st.session_state.messages:
    if message["role"] == "user":
        st.chat_message("user").write(message["content"])
    elif message["role"] == "assistant":
        st.chat_message("assistant").write(message["content"])

# 创建OpenAI客户端
client = OpenAI(
    api_key=os.environ.get('DEEPSEEK_API_KEY'),
    base_url="https://api.deepseek.com")

#侧边栏
with st.sidebar:
    #会话信息
    st.subheader("Simple的心情日记本")

    #新建会话
    if st.button("✨ 新的一页",width="stretch"):
        save_session()
        if st.session_state.messages:
            st.session_state.messages = []
            st.session_state.current_session = current_session_name()
            save_session()
            st.rerun()

    st.text("📱 过往聊天")
    session_list = load_sessions()
    for session in session_list:
        col1,col2 = st.columns([4,1])
        with col1:
            if st.button(session,width="stretch",icon="🩷",key=f"load_{session}",type="primary" if session == st.session_state.current_session else "secondary"):
                load_session(session)
                st.rerun()
        with col2:
            if st.button("",width="stretch",icon="❌️",key=f"delete_{session}"):
                delete_session(session)
                st.rerun()

    st.divider()

    # 朋友信息
    st.subheader(" 今日状态 & 伙伴")
    nick_name = st.text_input("伙伴昵称",placeholder="如：知心朋友...",value=st.session_state.nick_name)
    if nick_name:
        st.session_state.nick_name = nick_name
    mood = st.text_area("今天我的心情",placeholder="例如：焦虑、迷茫、开心...",value=st.session_state.mood)
    if mood:
        st.session_state.mood = mood

# 正文
system_prompt = ("你是我的专属伙伴，你将以 %s 的昵称为我提供帮助，请完全带入角色。\n"
                 "我的基本信息：性格ISTJ，目前是一名大三学生。\n"
                 "今天我的心情是：%s。\n"
                 "规则：\n"
                 "1. 根据我的心情，先共情、理解我的感受，再给出真诚、实用的建议或安慰。\n"
                 "2. 每次只回复一条消息，像微信聊天一样自然、亲切。\n"
                 "3. 不要用说教口吻，要像真心的朋友或导师那样温和、有建设性。\n"
                 "4. 始终保持角色一致性，语言风格匹配我的表达方式。")
prompt = st.chat_input("💬  今天心情如何？想聊什么？")
if not st.session_state.messages:
    st.info(" 你好 Simple，我随时在这里，有什么想聊的都可以告诉我。")
if prompt:
    st.chat_message("user").write(prompt)
    # 添加用户消息到会话状态
    st.session_state.messages.append({"role": "user", "content": prompt})

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system_prompt % (st.session_state.nick_name, st.session_state.mood)},
            *st.session_state.messages
        ],
        stream=True
    )
    # 非流式响应
    # st.chat_message("assistant").write(response.choices[0].message.content)
    # # 添加assistant消息到会话状态
    # st.session_state.messages.append({"role": "assistant", "content":response.choices[0].message.content })

    #流式响应
    response_message = st.empty()
    full_response=""
    for chunk in response:
        if chunk.choices[0].delta.content is not None:
            content = chunk.choices[0].delta.content
            full_response += content
            response_message.chat_message("assistant").write(full_response)

    st.session_state.messages.append({"role": "assistant", "content":full_response})
    save_session()