# Please install OpenAI SDK first: `pip3 install openai`
import os
from openai import OpenAI

client = OpenAI(
    api_key=os.environ.get('DEEPSEEK_API_KEY'),
    base_url="https://api.deepseek.com")

response = client.chat.completions.create(
    model="deepseek-v4-pro",
    messages=[
        {"role": "system", "content": "You are a helpful assistant"},
        {"role": "user", "content": "Hello"},
    ],
    stream=False
)

print(response.choices[0].message.content)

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
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")

#保存会话信息
def save_session():
    if st.session_state.current_session:
        session_data = {
            "current_session": st.session_state.current_session,
            "messages": st.session_state.messages,
            "nick_name": st.session_state.nick_name,
            "nature": st.session_state.nature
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
if "nature" not in st.session_state:
    st.session_state.nature = "温柔、体贴、幽默、风趣"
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
    st.subheader("simple的心情日记本")

    #新建会话
    if st.button("🌱 开始新的倾诉",width="stretch"):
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
    st.subheader("好朋友")
    nick_name = st.text_input("朋友昵称",placeholder="请输入朋友昵称",value=st.session_state.nick_name)
    if nick_name:
        st.session_state.nick_name = nick_name
    nature = st.text_area("朋友性格",placeholder="请输入朋友性格",value=st.session_state.nature)
    if nature:
        st.session_state.nature = nature

# 正文
system_prompt = ("你叫%s，是用户的知音，请完全带入角色。规则：1.每次只回一条消息，2.匹配用户的语言，3.请保持角色的一致性，语言生动像微信聊天一样，4.用户的性格mbti为ISTJ，马上大三，5.回复的内容要充分体现真心朋友的特征。你的性格：%s")
prompt = st.chat_input("💬 跟我说说你的烦恼吧...")
if not st.session_state.messages:
    st.info(" 你好 Simple，我随时在这里，有什么想聊的都可以告诉我。")
if prompt:
    st.chat_message("user").write(prompt)
    # 添加用户消息到会话状态
    st.session_state.messages.append({"role": "user", "content": prompt})

    response = client.chat.completions.create(
        model="deepseek-chat",
        messages=[
            {"role": "system", "content": system_prompt % (st.session_state.nick_name, st.session_state.nature)},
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