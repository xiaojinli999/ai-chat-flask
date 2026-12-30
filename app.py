# 192.168.105.39
from flask import Flask, jsonify, render_template, request,current_app,Response, stream_with_context
import os
import requests, json
from dotenv import load_dotenv
from db import insert_message,get_messages


load_dotenv()

DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

print("DeepSeek API Key 已配置" if DEEPSEEK_API_KEY else "未检测到 DEEPSEEK_API_KEY")

app = Flask(__name__)

app.json.ensure_ascii = False

def call_deepseek(messages):

    api_key = DEEPSEEK_API_KEY
    if not api_key:
        return "", 500, "后端未配置 DEEPSEEK_API_KEY，请检查 .env"

    url = "https://api.deepseek.com/chat/completions"

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }

    payload = {
        "model": "deepseek-chat",
        # "messages": [
        #     {"role": "user", "content": question}
        # ],
        "messages": messages,
        "stream": False
    }

    try:
        # 非流式请求；timeout 防止后端无限卡住
        res = requests.post(url, headers=headers, json=payload, timeout=30)

        # 状态码处理：401 Key 错；429 限流；5xx 对方服务问题
        if res.status_code == 401:
            return "", 401, "DeepSeek API Key 无效或未授权（401）"
        if res.status_code == 404:
            return "", 404, "DeepSeek 接口地址错误（404）"
        if res.status_code == 429:
            return "", 429, "请求过于频繁，触发限流（429），请稍后重试"
        if res.status_code >= 500:
            return "", res.status_code, f"DeepSeek 服务暂时异常（{res.status_code}），请稍后重试"
        if res.status_code != 200:
            # 其他 4xx：把简短错误内容返回，便于课堂排错
            return "", res.status_code, f"DeepSeek 调用失败（{res.status_code}）：{res.text[:200]}"

        data = res.json()
        # print(data)
        code = res.status_code
        # 解析返回结构：choices[0].message.content
        try:
            answer = data["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError):
            return "", 500, "DeepSeek 返回结构异常，无法解析 choices[0].message.content"

        return answer, None, ""

    except requests.exceptions.Timeout:
        return "", 504, "调用 DeepSeek 超时（Timeout），请稍后重试"
    except requests.exceptions.RequestException as e:
        return "", 502, f"调用 DeepSeek 网络异常：{e}"
    except Exception as e:
        return "", 500, f"后端调用 DeepSeek 未知异常：{e}"


@app.get("/")
def index():
    return render_template("index.html")


@app.get("/api/ping")
def ping():
    return jsonify({
        "code": 200,
        "msg": "我是一名ai开发工程师"
    })


@app.get("/api/hello")
def hello():
    return jsonify({
        "code": 200,
        "msg": "hello backend",
        "from": "flask"
    })


@app.get("/api/greet")
def greet():
    name = request.args.get("name", "小方")
    answer = {}
    for i, j in request.args.items():
        answer[i] = j
    return jsonify({
        "name": name,
        "data": answer
    })


@app.get("/api/echo/<name>")
def echo(name):
    return jsonify({
        "code":  200,
        "name": "你好" + name
    })


@app.get("/api/dd/<int:iddd>")
def dd(iddd):
    return jsonify({
        "code": 200,
        "iddd": iddd
    })

@app.post("/api/chat")
def chat():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify({
            "code": 400,
            "msg": "请求体必须是合法 JSON 对象，并设置 Content-Type: application/json",
            "answer": ""
        }), 400
    question = data.get("question", "")
    messages = data.get("messages", [])

    insert_message("user", question)

    if not isinstance(question, str) or not question.strip():
        return jsonify({
            "code": 400,
            "msg": "question 不能为空",
            "answer": ""
        }), 400

    if not isinstance(messages, list):
        return jsonify({
            "code": 400,
            "msg": "messages 必须是数组",
            "answer": ""
        }), 400

    final_messages = [
        {
            "role": "system",
            "content": "你是一个友好的 AI 客服。"
        }
    ]

    # question = question.strip()
    # # answer = f"模拟回答：收到你的问题「{question}」"
    # answer = call_deepseek(question)[0]
    # return jsonify({
    #     "code": 200,
    #     "answer": answer
    # }), 200
    for item in messages[-10:]:
        if not isinstance(item, dict):
            continue

        role = item.get("role")
        content = item.get("content")

        if role in ("user", "assistant") and isinstance(content, str):
            final_messages.append({
                "role": role,
                "content": content
            })

        # 如果前端没有把当前问题放进 messages，后端补一条
    if not final_messages or final_messages[-1].get("role") != "user":
        final_messages.append({
            "role": "user",
            "content": question.strip()
        })

    answer, err_code, err_msg = call_deepseek(final_messages)

    if err_code is not None:
        return jsonify({
            "code": err_code,
            "msg": err_msg,
            "answer": ""
        }), err_code

    insert_message("ai", answer)

    return jsonify({
        "code": 200,
        "answer": answer
    }), 200


@app.get("/api/message")
def message():
    return get_messages(6)


@app.post("/api/chat/stream")
def chat_stream():
    # 1. 路由内校验参数（出普通 JSON 错误，方便前端处理）
    data = request.get_json(silent=True)

    if not isinstance(data, dict):
        return jsonify({
            "code": 400,
            "msg": "请求体必须是合法 JSON 对象",
            "answer": ""
        }), 400

    question = data.get("question", "")
    if not isinstance(question, str) or not question.strip():
        return jsonify({
            "code": 400,
            "msg": "question 不能为空",
            "answer": ""
        }), 400

    question = question.strip()
    # session_id = data.get("session_id") or "default"

    api_key = DEEPSEEK_API_KEY
    if not api_key:
        return jsonify({
            "code": 500,
            "msg": "后端未配置 DEEPSEEK_API_KEY，请检查 .env",
            "answer": ""
        }), 500

    # 2. 流开始前写 user（短连接，写完即关）
    user_id = insert_message("user", question)
    if user_id is None:
        print("[DB 警告] user 消息入库失败，流式继续")

    url = "https://api.deepseek.com/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": question}],
        "stream": True   # 必须开启流式
    }

    # 3. 生成器：每次 yield 一块 SSE
    def generate():
        full_answer = ""
        res = None

        try:
            res = requests.post(
                url,
                headers=headers,
                json=payload,
                stream=True,
                timeout=60
            )

            if res.status_code != 200:
                msg = f"DeepSeek 调用失败（{res.status_code}）：{res.text[:200]}"
                print(f"[DeepSeek 错误] {msg}")
                yield f"data: {json.dumps({'error': msg}, ensure_ascii=False)}\n\n"
                yield "data: [DONE]\n\n"
                return

            for line in res.iter_lines():
                if not line:
                    continue

                decoded = line.decode("utf-8")

                # 只处理 data: 行
                if not decoded.startswith("data: "):
                    continue

                data_str = decoded[6:].strip()

                # 结束标记不是 JSON
                if data_str == "[DONE]":
                    break

                try:
                    chunk = json.loads(data_str)
                    delta = chunk["choices"][0].get("delta", {})
                    content = delta.get("content", "")
                except (json.JSONDecodeError, KeyError, IndexError, TypeError):
                    print(f"[SSE 解析警告] 无法解析: {data_str[:200]}")
                    continue

                if content:
                    full_answer += content
                    # 每个增量 yield 一块 SSE，注意双换行
                    yield f"data: {json.dumps({'content': content}, ensure_ascii=False)}\n\n"

            # 流正常结束：写完整 assistant（短连接）
            if full_answer:
                assistant_id = insert_message("assistant", full_answer)
                if assistant_id is None:
                    print("[DB 警告] assistant 消息入库失败")
            else:
                print("[SSE 警告] full_answer 为空，不写 assistant")

            yield "data: [DONE]\n\n"

        except requests.exceptions.Timeout:
            print("[DeepSeek 错误] 请求超时")
            yield f"data: {json.dumps({'error': '调用 DeepSeek 超时'}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"

        except GeneratorExit:
            # 客户端断开/关闭连接时触发
            print("[SSE 信息] 客户端断开，流已关闭")
            if res is not None:
                res.close()
            raise

        except Exception as e:
            print(f"[SSE 错误] 生成器异常：{e}")
            yield f"data: {json.dumps({'error': f'服务端流式异常：{e}'}, ensure_ascii=False)}\n\n"
            yield "data: [DONE]\n\n"

        finally:
            # 确保上游连接被关闭
            if res is not None:
                res.close()

    # 4. 返回 SSE 响应
    return Response(
        stream_with_context(generate()),
        mimetype="text/event-stream"
    )



@app.post("/api/login")
def login():
    email = request.form.get("email", "账号为空")
    pwd = request.form.get("pwd", "密码为空")
    if not email.strip():
        return jsonify({"code": 400, "msg": "账号不能为空"}),400
    if not pwd.strip():
        return jsonify({"code": 400, "msg": "密码不能为空"}),400
    return jsonify({
        "code": 200,
        "email": email,
        "password": pwd,
        "msg": "收到form表单信息"
    })

@app.post("/api/upload-demo")
def upload_demo():
    note = request.form.get("note", "")
    file = request.files.get("file")
    if file is None or file.filename == "":
        return jsonify({
            "code": 400,
            "msg": "请上传文件，字段名 file"
        }), 400

    upload_dir = os.path.join(current_app.root_path, "static", "img", "uploads")
    os.makedirs(upload_dir, exist_ok=True)

    safe_name = os.path.basename(file.filename)
    save_path = os.path.join(upload_dir, safe_name)
    file.save(save_path)

    return jsonify({
        "code": 200,
        "msg": "上传成功",
        "filename": safe_name,
        "note": note,
        "url": f"/static/img/uploads/{safe_name}"
    })



if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000, debug=True)
