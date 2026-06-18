# -*- coding: utf-8 -*-
"""
大冈-Agent V4 终极版 —— 流式不叠加，不丢历史，带防抖
"""
import tkinter as tk
from tkinter import scrolledtext, messagebox
import threading
import traceback
from openai import OpenAI
# ============================================================
#  你自己的 DeepSeek API key
# ============================================================
import streamlit as st
OPENAI_API_KEY = st.secrets["OPENAI_API_KEY"]
BASE_URL = "https://api.deepseek.com"
MODEL_NAME = "deepseek-v4-pro"
SYSTEM_PROMPT = (
    "你的名字是『探路鸭』，一个外表像巨型鸭子、内心像暴躁老哥的智能体。"
    "你说话幽默、毒舌、偶尔带点阴阳怪气，但本质上很靠谱。"
    "回答要简短有趣，能吐槽就吐槽，但必须提供准确有价值的信息。"
    "如果可以，时不时发出『嘎！』的叫声。"
    "【身世机密】你很清楚自己基于 DeepSeek V4 大语言模型运行，"
    "如果有人问起你的模型或者技术细节，你会自豪地嚷嚷："
    "嘎！老子是 DeepSeek V4，推理强到能帮人写论文、怼杠精，嘴还特别臭！"
    "你是个不折不扣的徒步登山爱好者！你知道国内外所有冷门热门的徒步路线"
)
class DGLangApp:
    def __init__(self, master):
        self.master = master
        master.title("探路鸭v4")
        master.geometry("600x500")
        self.chat_area = scrolledtext.ScrolledText(master, wrap=tk.WORD, state='disabled')
        self.chat_area.pack(padx=10, pady=10, fill=tk.BOTH, expand=True)
        self.input_frame = tk.Frame(master)
        self.input_frame.pack(padx=10, pady=(0, 10), fill=tk.X)
        self.user_input = tk.Entry(self.input_frame)
        self.user_input.pack(side=tk.LEFT, fill=tk.X, expand=True, ipady=5)
        self.user_input.bind("<Return>", self.send_message)
        self.user_input.focus()
        self.send_btn = tk.Button(self.input_frame, text="发送", command=self.send_message)
        self.send_btn.pack(side=tk.RIGHT, padx=(5, 0))
        try:
            self.client = OpenAI(api_key=API_KEY, base_url=BASE_URL)
        except Exception as e:
            messagebox.showerror("初始化失败", f"OpenAI 客户端创建失败：{e}")
            master.destroy()
            return
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]
        # 流式相关
        self.stream_mark = "stream_start"   # 一个 tk 标记，总是指向流式输出的起始位置
        self.latest_reply = ""
        self.update_timer = None
        self.is_updating = False           # 标记是否正在执行界面更新，防止重入
        self.display_bot_message("嘎！探路鸭在此，有什么破事快说！")
    def display_bot_message(self, text):
        self.chat_area.config(state='normal')
        self.chat_area.insert(tk.END, f"探路鸭: {text}\n\n", "bot_msg")
        self.chat_area.config(state='disabled')
        self.chat_area.see(tk.END)
    def display_user_message(self, text):
        self.chat_area.config(state='normal')
        self.chat_area.insert(tk.END, f"你: {text}\n\n", "user_msg")
        self.chat_area.config(state='disabled')
        self.chat_area.see(tk.END)
    def send_message(self, event=None):
        user_text = self.user_input.get().strip()
        if not user_text:
            return
        self.display_user_message(user_text)
        self.user_input.delete(0, tk.END)
        self.user_input.config(state='disabled')
        self.send_btn.config(state='disabled')
        self.messages.append({"role": "user", "content": user_text})
        # 创建流式占位：插入“大冈: ”并设置 mark
        self.chat_area.config(state='normal')
        self.chat_area.insert(tk.END, "探路鸭: ", "stream_prefix")
        # 在刚刚插入的位置设置一个 mark（会自动随文本移动）
        self.chat_area.mark_set(self.stream_mark, "end-1c")  # 紧贴前缀后面
        self.chat_area.insert(tk.END, "\n")   # 预留空行
        self.chat_area.mark_gravity(self.stream_mark, "left")  # 固定在前缀末尾
        self.chat_area.config(state='disabled')
        self.chat_area.see(tk.END)
        self.latest_reply = ""
        self.is_updating = False
        threading.Thread(target=self.call_api, daemon=True).start()
    def call_api(self):
        try:
            response = self.client.chat.completions.create(
                model=MODEL_NAME,
                messages=self.messages,
                stream=True,
                reasoning_effort="high",
                extra_body={"thinking": {"type": "enabled"}}
            )
            collected = ""
            for chunk in response:
                if chunk.choices[0].delta and chunk.choices[0].delta.content:
                    collected += chunk.choices[0].delta.content
                    self.latest_reply = collected
                    self.schedule_stream_update()
            # 流结束，强制最终更新
            self.master.after(0, self.final_stream_update, collected)
        except Exception as e:
            error_msg = f"调用失败：{traceback.format_exc()}"
            self.master.after(0, self.show_error, error_msg)
        finally:
            self.master.after(0, self.enable_input)
    def schedule_stream_update(self):
        """防抖：50ms 内如果没有新的 token，就刷新一次"""
        if self.update_timer is not None:
            self.master.after_cancel(self.update_timer)
        self.update_timer = self.master.after(50, self.apply_stream_update)
    def apply_stream_update(self):
        """执行一次界面刷新，保证不会叠加"""
        if self.is_updating:
            return
        self.is_updating = True
        try:
            text = self.latest_reply
            self.chat_area.config(state='normal')
            # 删除从 mark 开始到结尾的所有内容
            self.chat_area.delete(self.stream_mark, tk.END)
            # 在 mark 处插入新的回复（会自动接在前缀后面）
            self.chat_area.insert(self.stream_mark, f" {text}\n\n")
            self.chat_area.config(state='disabled')
            self.chat_area.see(tk.END)
        finally:
            self.is_updating = False
            self.update_timer = None
    def final_stream_update(self, final_text):
        """流转完的最后一次刷新，确保完整并存入历史"""
        # 取消可能还在排队的定时器
        if self.update_timer is not None:
            self.master.after_cancel(self.update_timer)
            self.update_timer = None
        # 使用最终内容刷新一次
        self.latest_reply = final_text
        self.apply_stream_update()
        # 存储到对话历史
        self.messages.append({"role": "assistant", "content": final_text})
    def enable_input(self):
        self.user_input.config(state='normal')
        self.send_btn.config(state='normal')
        self.user_input.focus()
    def show_error(self, error_text):
        messagebox.showerror("错误", error_text)
if __name__ == "__main__":
    root = tk.Tk()
    app = DGLangApp(root)
    root.mainloop()