async function triggerSync() {
  const feedback = document.getElementById("sync-feedback");
  const statusText = document.getElementById("sync-latest-status");
  const button = document.getElementById("sync-trigger");

  if (!button || !feedback) {
    return;
  }

  button.disabled = true;
  feedback.dataset.status = "";
  feedback.textContent = "正在触发同步，请稍候...";

  try {
    const response = await fetch("/api/sync/run", {
      method: "POST",
      headers: {
        "Content-Type": "application/json"
      }
    });

    const payload = await response.json();

    if (!response.ok) {
      throw new Error(payload.detail || "同步失败");
    }

    const finalStatus = payload.status || "success";
    if (statusText) {
      statusText.textContent = finalStatus;
    }
    feedback.dataset.status = finalStatus === "success" ? "success" : "error";
    feedback.textContent = `同步完成：状态 ${finalStatus}，抓取 ${payload.total_fetched}，入库 ${payload.total_upserted}。`;
  } catch (error) {
    feedback.dataset.status = "error";
    feedback.textContent = `同步失败：${error.message}`;
  } finally {
    button.disabled = false;
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const button = document.getElementById("sync-trigger");
  if (button) {
    button.addEventListener("click", triggerSync);
  }
});
