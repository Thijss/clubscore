function getCookie(name) {
  const match = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
  return match ? decodeURIComponent(match[2]) : null;
}

document.addEventListener("DOMContentLoaded", () => {
  const players = JSON.parse(document.getElementById("players-data").textContent);
  const matchInfo = document.getElementById("match-info");
  const goalBtn = document.getElementById("goal-btn");
  const panel = document.getElementById("player-buttons");
  const feedback = document.getElementById("goal-feedback");
  const csrftoken = getCookie("csrftoken");

  // Build player buttons once, up front (no extra request needed).
  players.forEach((player) => {
    const btn = document.createElement("button");
    btn.textContent = player.name;
    btn.className =
      "rounded-lg bg-slate-100 px-3 py-2 font-medium text-slate-800 hover:bg-sky-100 transition";
    btn.addEventListener("click", () => recordGoal(player));
    panel.appendChild(btn);
  });

  goalBtn.addEventListener("click", () => {
    matchInfo.classList.add("hidden");
    feedback.classList.add("hidden");
    panel.classList.remove("hidden");
  });

  function recordGoal(player) {
    fetch(`/${window.GAME_ID}/goal/${player.id}/`, {
      method: "POST",
      headers: { "X-CSRFToken": csrftoken },
    })
      .then((res) => res.json())
      .then((data) => {
        feedback.textContent = `Goal recorded for ${data.player}!`;
        feedback.classList.remove("hidden");
        panel.classList.add("hidden");
        matchInfo.classList.remove("hidden");
      });
  }
});
