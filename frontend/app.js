const messageList = document.querySelector("#messageList");
const chatForm = document.querySelector("#chatForm");
const messageInput = document.querySelector("#messageInput");
const sendButton = document.querySelector("#sendButton");
const userIdInput = document.querySelector("#userIdInput");
const sessionIdInput = document.querySelector("#sessionIdInput");
const aiUrlInput = document.querySelector("#aiUrlInput");
const resetSessionButton = document.querySelector("#resetSessionButton");
const connectionStatus = document.querySelector("#connectionStatus");

function setStatus(text, type = "idle") {
  connectionStatus.textContent = text;
  connectionStatus.dataset.type = type;
}

function scrollToBottom() {
  messageList.scrollTop = messageList.scrollHeight;
}

function parseAdviceSections(content) {
  const sectionPattern = /- (확인한 환자 상태|주의해야 할 점|일반적으로 고려할 수 있는 성분\/약|피해야 할 약 또는 조합|상담이 필요한 경우):/g;
  const matches = [...content.matchAll(sectionPattern)];
  if (matches.length < 2) return null;

  return matches.map((match, index) => {
    const start = match.index + match[0].length;
    const end = matches[index + 1]?.index ?? content.length;
    return {
      title: match[1],
      body: content.slice(start, end).trim(),
    };
  });
}

function renderMessageContent(bubble, role, content) {
  if (role !== "assistant") {
    const text = document.createElement("p");
    text.textContent = content;
    bubble.append(text);
    return;
  }

  const sections = parseAdviceSections(content);
  if (!sections) {
    const text = document.createElement("p");
    text.textContent = content;
    bubble.append(text);
    return;
  }

  const sectionList = document.createElement("div");
  sectionList.className = "advice-sections";

  sections.forEach((section) => {
    const item = document.createElement("section");
    item.className = "advice-section";

    const title = document.createElement("h2");
    title.textContent = section.title;

    const body = document.createElement("p");
    body.textContent = section.body || "정보 없음";

    item.append(title, body);
    sectionList.append(item);
  });

  bubble.append(sectionList);
}

function addMessage(role, content) {
  const article = document.createElement("article");
  article.className = `message ${role}`;

  const bubble = document.createElement("div");
  bubble.className = "bubble";

  const label = document.createElement("strong");
  label.textContent = role === "user" ? "나" : "PillMate";

  bubble.append(label);
  renderMessageContent(bubble, role, content);
  article.append(bubble);
  messageList.append(article);
  scrollToBottom();
}

function normalizeBaseUrl(url) {
  return url.trim().replace(/\/+$/, "");
}

async function requestMedicationAdvice(message) {
  const aiBaseUrl = normalizeBaseUrl(aiUrlInput.value || "http://127.0.0.1:8001");
  const sessionId = sessionIdInput.value ? Number(sessionIdInput.value) : null;
  const userId = userIdInput.value ? Number(userIdInput.value) : null;

  const payload = {
    message,
    save_history: true,
  };

  if (sessionId) {
    payload.session_id = sessionId;
  } else {
    payload.user_id = userId;
  }

  const response = await fetch(`${aiBaseUrl}/chat/medication-advice`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "챗봇 응답을 가져오지 못했습니다.");
  }
  return data;
}

chatForm.addEventListener("submit", async (event) => {
  event.preventDefault();

  const message = messageInput.value.trim();
  if (!message) return;

  addMessage("user", message);
  messageInput.value = "";
  messageInput.focus();
  sendButton.disabled = true;
  setStatus("답변 생성 중", "loading");

  try {
    const result = await requestMedicationAdvice(message);
    if (result.session_id) {
      sessionIdInput.value = result.session_id;
    }
    addMessage("assistant", result.answer);
    setStatus(`세션 ${result.session_id || "-"}`, "success");
  } catch (error) {
    addMessage("assistant", error.message);
    setStatus("오류", "error");
  } finally {
    sendButton.disabled = false;
  }
});

resetSessionButton.addEventListener("click", () => {
  sessionIdInput.value = "";
  messageList.innerHTML = "";
  addMessage(
    "assistant",
    "새 상담을 시작할게요. 첫 메시지를 보내면 사용자 ID 기준으로 새 세션이 자동 생성됩니다.",
  );
  setStatus("새 상담", "idle");
  messageInput.focus();
});

messageInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter" && !event.shiftKey) {
    event.preventDefault();
    chatForm.requestSubmit();
  }
});
