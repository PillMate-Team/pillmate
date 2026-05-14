const API_BASE_URL = "http://127.0.0.1:8000";

const loginScreen = document.querySelector("#loginScreen");
const signupScreen = document.querySelector("#signupScreen");
const loginForm = document.querySelector("#loginForm");
const signupForm = document.querySelector("#signupForm");
const loginMessage = document.querySelector("#loginMessage");
const signupMessage = document.querySelector("#signupMessage");

function showScreen(screenName) {
  const isSignup = screenName === "signup";
  loginScreen.classList.toggle("is-active", !isSignup);
  signupScreen.classList.toggle("is-active", isSignup);
  loginMessage.textContent = "";
  signupMessage.textContent = "";
}

function setMessage(element, text, type = "") {
  element.textContent = text;
  element.classList.toggle("is-error", type === "error");
  element.classList.toggle("is-success", type === "success");
}

async function requestJson(path, options) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || "요청 처리에 실패했습니다.");
  }
  return data;
}

function setSubmitting(form, isSubmitting) {
  const button = form.querySelector("button[type='submit']");
  button.disabled = isSubmitting;
}

document.querySelector("#goSignup").addEventListener("click", () => showScreen("signup"));
document.querySelector("#backToLogin").addEventListener("click", () => showScreen("login"));
document.querySelector("#loginFromSignup").addEventListener("click", () => showScreen("login"));

document.querySelectorAll("[data-disabled-feature]").forEach((button) => {
  button.addEventListener("click", () => {
    setMessage(loginMessage, "아직 준비 중인 기능입니다.", "error");
  });
});

document.querySelectorAll("[data-toggle-password]").forEach((button) => {
  button.addEventListener("click", () => {
    const input = document.querySelector(`#${button.dataset.togglePassword}`);
    input.type = input.type === "password" ? "text" : "password";
  });
});

loginForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(loginForm);
  const payload = {
    email: formData.get("email").trim(),
    password: formData.get("password"),
  };

  setSubmitting(loginForm, true);
  setMessage(loginMessage, "로그인 중입니다...");
  try {
    const result = await requestJson("/auth/login", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    localStorage.setItem("pillmateUser", JSON.stringify(result.user));
    setMessage(loginMessage, `${result.user.name}님, 로그인되었습니다.`, "success");
  } catch (error) {
    setMessage(loginMessage, error.message, "error");
  } finally {
    setSubmitting(loginForm, false);
  }
});

signupForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  const formData = new FormData(signupForm);
  const password = formData.get("password");
  const passwordConfirm = formData.get("passwordConfirm");

  if (password !== passwordConfirm) {
    setMessage(signupMessage, "비밀번호가 서로 다릅니다.", "error");
    return;
  }

  const payload = {
    name: formData.get("name").trim(),
    email: formData.get("email").trim(),
    password,
    birth_year: null,
    gender: null,
  };

  setSubmitting(signupForm, true);
  setMessage(signupMessage, "계정을 만드는 중입니다...");
  try {
    const user = await requestJson("/users", {
      method: "POST",
      body: JSON.stringify(payload),
    });
    signupForm.reset();
    document.querySelector("#loginEmail").value = user.email;
    showScreen("login");
    setMessage(loginMessage, "회원가입이 완료되었습니다. 비밀번호를 입력해 로그인하세요.", "success");
  } catch (error) {
    setMessage(signupMessage, error.message, "error");
  } finally {
    setSubmitting(signupForm, false);
  }
});
