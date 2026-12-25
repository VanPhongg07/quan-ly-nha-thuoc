(function () {
  const style = document.createElement("style");
  style.textContent = `
    #ai-chat-fab {
      position: fixed;
      right: 18px;
      bottom: 74px;
      z-index: 9999;
      background: #0052cc;
      color: #ffffff;
      border: none;
      border-radius: 999px;
      padding: 12px 18px;
      font-weight: 700;
      font-size: 13.5px;
      cursor: pointer;
      box-shadow: 0 6px 18px rgba(0, 82, 204, 0.35);
    }
    #ai-chat-fab:hover {
      background: #003e99;
    }
    #ai-chat-box {
      position: fixed;
      right: 18px;
      bottom: 130px;
      z-index: 9999;
      width: 350px;
      max-width: calc(100vw - 36px);
      height: 440px;
      background: #ffffff;
      border: 1px solid #cbd5e1;
      border-radius: 14px;
      box-shadow: 0 12px 28px rgba(15, 23, 42, 0.18);
      display: none;
      flex-direction: column;
      overflow: hidden;
      font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
    }
    #ai-chat-header {
      background: #0052cc;
      color: #ffffff;
      padding: 12px 14px;
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-weight: 700;
      font-size: 14px;
    }
    #ai-chat-messages {
      flex: 1;
      padding: 12px;
      overflow-y: auto;
      background: #f8fafc;
      display: flex;
      flex-direction: column;
      gap: 8px;
    }
    .ai-msg {
      padding: 9px 12px;
      border-radius: 10px;
      font-size: 13.5px;
      max-width: 86%;
      line-height: 1.45;
      white-space: pre-wrap;
    }
    .ai-msg.user {
      align-self: flex-end;
      background: #0052cc;
      color: #ffffff;
    }
    .ai-msg.bot {
      align-self: flex-start;
      background: #ffffff;
      border: 1px solid #e2e8f0;
      color: #0f172a;
    }
    #ai-chat-form {
      display: flex;
      border-top: 1px solid #e2e8f0;
      padding: 8px;
      background: #ffffff;
      gap: 6px;
    }
    #ai-chat-input {
      flex: 1;
      border: 1px solid #cbd5e1;
      border-radius: 8px;
      padding: 8px 10px;
      outline: none;
      font-size: 13.5px;
    }
    #ai-chat-send {
      background: #0052cc;
      color: #ffffff;
      border: none;
      border-radius: 8px;
      padding: 0 14px;
      cursor: pointer;
      font-weight: 700;
    }
  `;
  document.head.appendChild(style);

  const fab = document.createElement("button");
  fab.id = "ai-chat-fab";
  fab.type = "button";
  fab.textContent = "đŸ’¬ TÆ° váº¥n AI";
  document.body.appendChild(fab);

  const box = document.createElement("div");
  box.id = "ai-chat-box";
  box.innerHTML = `
    <div id="ai-chat-header">
      <span>DÆ°á»£c sÄ© AI - QLNHATHUOC</span>
      <button id="ai-chat-close" type="button" style="background:none;border:none;color:#fff;font-size:20px;cursor:pointer;line-height:1;">&times;</button>
    </div>
    <div id="ai-chat-messages">
      <div class="ai-msg bot">Xin chĂ o! Báº¡n cáº§n tÆ° váº¥n thuá»‘c, kiá»ƒm tra tá»“n kho hay tra cá»©u lĂ´ cáº­n háº¡n?</div>
    </div>
    <form id="ai-chat-form">
      <input id="ai-chat-input" type="text" placeholder="Nháº­p cĂ¢u há»i..." autocomplete="off" />
      <button id="ai-chat-send" type="submit">Gá»­i</button>
    </form>
  `;
  document.body.appendChild(box);

  const messages = box.querySelector("#ai-chat-messages");
  const form = box.querySelector("#ai-chat-form");
  const input = box.querySelector("#ai-chat-input");

  function getToken() {
    if (window.QLNT_AUTH && typeof window.QLNT_AUTH.getToken === "function") {
      return window.QLNT_AUTH.getToken();
    }
    return (
      localStorage.getItem("access_token") ||
      localStorage.getItem("token") ||
      sessionStorage.getItem("access_token") ||
      sessionStorage.getItem("token") ||
      ""
    );
  }

  window.openAiChat = function () {
    box.style.display = "flex";
    input.focus();
  };

  fab.addEventListener("click", () => {
    const isOpen = box.style.display === "flex";
    box.style.display = isOpen ? "none" : "flex";
    if (!isOpen) input.focus();
  });

  box.querySelector("#ai-chat-close").addEventListener("click", () => {
    box.style.display = "none";
  });

  function addMessage(text, role) {
    const div = document.createElement("div");
    div.className = `ai-msg ${role}`;
    div.textContent = text;
    messages.appendChild(div);
    messages.scrollTop = messages.scrollHeight;
    return div;
  }

  form.addEventListener("submit", async (e) => {
    e.preventDefault();
    const text = input.value.trim();
    if (!text) return;

    addMessage(text, "user");
    input.value = "";

    const pending = addMessage("Äang tra cá»©u...", "bot");
    const token = getToken();
    const apiBase =
      (window.CONFIG && window.CONFIG.API_BASE_URL) || ((window.location.hostname === "localhost" || window.location.hostname === "127.0.0.1") ? "http://127.0.0.1:8000/api" : "");

    try {
      const res = await fetch(`${apiBase}/ai/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({ message: text }),
      });
      if (!res.ok) throw new Error(`HTTP ${res.status}`);
      const data = await res.json();
      pending.textContent =
        data.reply || data.answer || data.message || "ÄĂ£ nháº­n cĂ¢u há»i nhÆ°ng chÆ°a cĂ³ ná»™i dung tráº£ lá»i.";
    } catch {
      pending.textContent =
        "ChÆ°a káº¿t ná»‘i Ä‘Æ°á»£c POST /api/ai/chat trĂªn FastAPI (cá»•ng 8000). Báº¡n cĂ³ thá»ƒ thĂªm route /api/ai/chat á»Ÿ backend Ä‘á»ƒ tráº£ lá»i theo dá»¯ liá»‡u thuá»‘c thá»±c táº¿.";
    }
  });
})();