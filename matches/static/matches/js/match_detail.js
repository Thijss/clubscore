function getCookie(name) {
  const match = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
  return match ? decodeURIComponent(match[2]) : null;
}

document.addEventListener("DOMContentLoaded", () => {
  const players = JSON.parse(document.getElementById("players-data").textContent);
  const matchInfo = document.getElementById("match-info");
  const goalBtn = document.getElementById("goal-btn");
  const opponentGoalBtn = document.getElementById("opponent-goal-btn");
  const panelWrapper = document.getElementById("player-buttons-wrapper");
  const backBtn = document.getElementById("back-btn");
  const panel = document.getElementById("player-buttons");
  const assistChoice = document.getElementById("assist-choice");
  const assistBtn = document.getElementById("assist-btn");
  const noAssistBtn = document.getElementById("no-assist-btn");
  const assistPanel = document.getElementById("assist-player-buttons");
  const assistPanelWrapper = document.getElementById("assist-player-buttons-wrapper");
  const assistBackBtn = document.getElementById("assist-back-btn");
  const feedback = document.getElementById("goal-feedback");
  const csrftoken = getCookie("csrftoken");

  let currentGoalId = null;
  let scorerId = null;

  function hideAll() {
    matchInfo.classList.add("hidden");
    panelWrapper.classList.add("hidden");
    assistChoice.classList.add("hidden");
    assistPanelWrapper.classList.add("hidden");
    feedback.classList.add("hidden");
  }

  function reset() {
    hideAll();
    matchInfo.classList.remove("hidden");
  }

  function buildPlayerButtons(container, excludePlayerId, onClick) {
    container.innerHTML = "";
    players
      .filter((player) => player.id !== excludePlayerId)
      .forEach((player) => {
        const btn = document.createElement("button");
        btn.textContent = player.name;
        btn.className =
          "rounded-lg bg-slate-100 px-3 py-2 font-medium text-slate-800 hover:bg-sky-100 transition";
        btn.addEventListener("click", () => onClick(player));
        container.appendChild(btn);
      });
  }

  // Build the initial scorer buttons once, up front (no extra request needed).
  buildPlayerButtons(panel, null, (player) => recordGoal(player));

  goalBtn.addEventListener("click", () => {
    hideAll();
    panelWrapper.classList.remove("hidden");
  });

  backBtn.addEventListener("click", () => {
    reset();
  });

  opponentGoalBtn.addEventListener("click", () => {
    recordOpponentGoal();
  });

  assistBtn.addEventListener("click", () => {
    hideAll();
    buildPlayerButtons(assistPanel, scorerId, (player) => recordAssist(player));
    assistPanelWrapper.classList.remove("hidden");
  });

  assistBackBtn.addEventListener("click", () => {
    hideAll();
    assistChoice.classList.remove("hidden");
  });

  noAssistBtn.addEventListener("click", () => {
    feedback.textContent = "Goal recorded, no assist.";
    reset();
    feedback.classList.remove("hidden");
  });

  function recordGoal(player) {
    fetch(`/${window.GAME_ID}/goal/${player.id}/`, {
      method: "POST",
      headers: { "X-CSRFToken": csrftoken },
    })
      .then((res) => res.json())
      .then((data) => {
        currentGoalId = data.goal_id;
        scorerId = player.id;
        hideAll();
        assistChoice.classList.remove("hidden");
      });
  }

  function recordAssist(player) {
    fetch(`/${window.GAME_ID}/goal/${currentGoalId}/assist/${player.id}/`, {
      method: "POST",
      headers: { "X-CSRFToken": csrftoken },
    })
      .then((res) => res.json())
      .then((data) => {
        feedback.textContent = `Assist recorded for ${data.player}!`;
        reset();
        feedback.classList.remove("hidden");
      });
  }

  function recordOpponentGoal() {
    fetch(`/${window.GAME_ID}/opponent-goal/`, {
      method: "POST",
      headers: { "X-CSRFToken": csrftoken },
    })
      .then((res) => res.json())
      .then(() => {
        feedback.textContent = "Opponent goal recorded.";
        reset();
        feedback.classList.remove("hidden");
      });
  }
});
