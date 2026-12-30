// 获取关键元素（沿用前端课）
const chatForm = document.getElementById("chat-form");
const msgInput = document.getElementById("msg-input");
const chatBox = document.getElementById("chat-box");
const sendBtn = document.getElementById("send-btn");
const stopBtn = document.getElementById("stop-btn");
const clearBtn = document.getElementById("clear-btn");

let currentController = null;

let typingTimer = null;

function appendSystemMessage(text, isError = false) {
    const p = document.createElement("p");
    p.className = isError ? "sys-msg error" : "sys-msg";
    p.textContent = text;
    chatBox.appendChild(p);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function createAiMessage() {
    const aiMsg = document.createElement("div");
    aiMsg.className = "ai-msg";

    const avatar = document.createElement("img");
    avatar.className = "avatar";
    avatar.src = "../static/img/uploads/cat.png"; // ⚠️ Flask static 路径
    avatar.alt = "AI 客服头像";

    const bubble = document.createElement("div");
    bubble.className = "bubble";

    const title = document.createElement("h3");
    title.textContent = "AI 客服";

    const content = document.createElement("p");

    const time = document.createElement("span");
    time.className = "time";
    time.textContent = "刚刚";

    bubble.appendChild(title);
    bubble.appendChild(content);
    bubble.appendChild(time);
    aiMsg.appendChild(avatar);
    aiMsg.appendChild(bubble);

    chatBox.appendChild(aiMsg);
    chatBox.scrollTop = chatBox.scrollHeight;

    return content; // 返回正文 p
}

function typeText(element, text, onDone) {
    if (typingTimer !== null) {
        clearInterval(typingTimer);
        typingTimer = null;
    }

    let index = 0;
    typingTimer = setInterval(function () {
        if (index < text.length) {
            element.textContent += text.charAt(index);
            index++;
            chatBox.scrollTop = chatBox.scrollHeight;
        } else {
            clearInterval(typingTimer);
            typingTimer = null;
            if (typeof onDone === "function") onDone();
        }
    }, 30);
}

msgInput.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && !event.shiftKey) {
        event.preventDefault();
        chatForm.requestSubmit();
    }
});


async function readSSE(response) {
  const reader = response.body.getReader();
  const decoder = new TextDecoder("utf-8");

  let buffer = "";
  let aiContentEl = null;

  while (true) {
    const { value, done } = await reader.read();

    if (done) {
      buffer += decoder.decode();
    } else {
      buffer += decoder.decode(value, { stream: true });
    }

    const lines = buffer.split(/\r?\n/);   //   "a b c".split() =>  [a,b,c]
    buffer = lines.pop() || "";

    for (const rawLine of lines) {
      const line = rawLine.trim();
      if (!line.startsWith("data:")) continue;

      //去掉 data: 前缀 slice(5) 像 python里的切片 line[5:]
      const dataStr = line.slice(5).trim();   //得到一个完整的 {"content":"内容"}

      // [DONE] 不是 JSON，先拦掉
      if (dataStr === "[DONE]") return;

      const data = JSON.parse(dataStr);

      if (data.content) {
        // 第一次收到内容才创建 AI 气泡
        if (!aiContentEl) {
          aiContentEl = createAiMessage();  // aiContenE1 = p 元素
        }

        // 逐块追加，实现打字机
        aiContentEl.textContent += data.content;
        chatBox.scrollTop = chatBox.scrollHeight;
      }
    }

    if (done) break;
  }
}

chatForm.addEventListener("submit", async function (event) {
    event.preventDefault();

    // 生成中防重复提交
//    if (sendBtn.disabled) return;

    const text = msgInput.value.trim();
    if (!text) {
        msgInput.focus();
        return;
    }
    if (currentController) {
    currentController.abort();
    currentController = null;
   }
    // 1. 追加用户气泡
    const userMsg = document.createElement("p");
    userMsg.className = "user-msg";
    userMsg.textContent = "我：" + text;
    chatBox.appendChild(userMsg);

    msgInput.value = "";
    msgInput.focus();
    chatBox.scrollTop = chatBox.scrollHeight;

    // 2. 生成中 UI
    sendBtn.disabled = false;
    sendBtn.textContent = "生成中...";
    clearBtn.disabled = false;
    stopBtn.disabled = false; // 第9节再接 AbortController

    try {
        // 3. 调用流式接口（POST JSON）
        const myController = new AbortController();
        currentController = myController;

        const response = await fetch("/api/chat/stream", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ question: text }),
            signal: myController.signal
        });

        // 4. 非 2xx 是普通 JSON 错误，不能当 SSE 读
        if (!response.ok) {
            let errMsg = "请求失败，状态码：" + response.status;
            try {
                const errData = await response.json();
                if (errData && errData.msg) errMsg = errData.msg;
            } catch (e) {}
            appendSystemMessage("❌ " + errMsg, true);
            return;
        }

        if (!response.body) {
            appendSystemMessage("❌ 当前浏览器不支持 ReadableStream。", true);
            return;
        }

        // 5. 读取 SSE 并逐字追加
        await readSSE(response);

    } catch (error) {
      if (error.name === "AbortError") {
//        appendSystemMessage("⏹ 已停止生成");
        return;
      }
      appendSystemMessage("❌ 网络异常：" + error.message, true);
    }
     finally {
        // 6. 无论成功失败都恢复按钮
        sendBtn.disabled = false;
        sendBtn.textContent = "发送";
        stopBtn.disabled = true;
        clearBtn.disabled = false;
        msgInput.focus();
    }
});


stopBtn.addEventListener("click", function () {
  if (currentController) {
    currentController.abort();
  }
  appendSystemMessage("⏹ 已停止生成");
});

clearBtn.addEventListener("click", function () {
   if (currentController) {
    currentController.abort();
    currentController = null;
   }
    chatBox.textContent = "";
    appendSystemMessage("你好！我是 AI 客服，请问有什么可以帮你？");
    sendBtn.disabled = false;
    sendBtn.textContent = "发送";
    msgInput.value = "";
    msgInput.focus();
});