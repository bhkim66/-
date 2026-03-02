import os
import requests
from slack_bolt import App
from slack_bolt.adapter.socket_mode import SocketModeHandler
from dotenv import load_dotenv

load_dotenv()

# Slack 앱 초기화
app = App(token=os.environ.get("SLACK_BOT_TOKEN"))

# Ollama 설정
OLLAMA_HOST = os.environ.get("OLLAMA_HOST", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "dolphin3:latest")


def query_ollama(prompt: str) -> str:
    """Ollama API에 쿼리를 보내고 응답을 받습니다."""
    try:
        response = requests.post(
            f"{OLLAMA_HOST}/api/generate",
            json={
                "model": OLLAMA_MODEL,
                "prompt": prompt,
                "stream": False
            },
            timeout=120
        )
        response.raise_for_status()
        return response.json().get("response", "응답을 받지 못했습니다.")
    except requests.exceptions.ConnectionError:
        return "❌ Ollama 서버에 연결할 수 없습니다. `ollama serve` 명령으로 실행해주세요."
    except requests.exceptions.Timeout:
        return "⏱️ 응답 시간이 초과되었습니다. 다시 시도해주세요."
    except Exception as e:
        return f"❌ 오류 발생: {str(e)}"


@app.event("app_mention")
def handle_mention(event, say):
    """봇이 멘션되면 Ollama로 쿼리를 보냅니다."""
    user = event["user"]
    text = event["text"]

    # 멘션 태그 제거
    prompt = " ".join(text.split()[1:]) if text.split() else ""

    if not prompt.strip():
        say(f"<@{user}> 질문을 입력해주세요! 예: `@bot 오늘 날씨 어때?`")
        return

    # 처리 중 메시지
    say(f"<@{user}> 🤔 생각 중...")

    # Ollama 쿼리
    response = query_ollama(prompt)
    say(f"<@{user}>\n{response}")


@app.event("message")
def handle_dm(event, say):
    """DM으로 메시지가 오면 Ollama로 쿼리를 보냅니다."""
    # 봇 자신의 메시지는 무시
    if event.get("bot_id"):
        return

    # DM 채널만 처리 (channel_type이 'im'인 경우)
    if event.get("channel_type") != "im":
        return

    prompt = event.get("text", "").strip()

    if not prompt:
        say("질문을 입력해주세요!")
        return

    say("🤔 생각 중...")
    response = query_ollama(prompt)
    say(response)


@app.command("/ask")
def handle_slash_command(ack, respond, command):
    """슬래시 커맨드 /ask 처리"""
    ack()

    prompt = command.get("text", "").strip()

    if not prompt:
        respond("질문을 입력해주세요! 예: `/ask 파이썬이란?`")
        return

    respond("🤔 생각 중...")
    response = query_ollama(prompt)
    respond(response)


if __name__ == "__main__":
    print("🚀 Slack-Ollama Bot 시작!")
    print(f"📦 모델: {OLLAMA_MODEL}")
    print(f"🔗 Ollama: {OLLAMA_HOST}")

    handler = SocketModeHandler(app, os.environ.get("SLACK_APP_TOKEN"))
    handler.start()
