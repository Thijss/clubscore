function getCookie(name) {
  const match = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
  return match ? decodeURIComponent(match[2]) : null;
}

function showWarningMessage(text) {
  const container = document.getElementById("messages-container");
  if (!container) return;
  const message = document.createElement("div");
  message.className =
    "w-full max-w-md rounded-lg px-4 py-3 text-sm font-medium shadow-lg pointer-events-auto bg-amber-100 text-amber-800";
  message.textContent = text;
  container.appendChild(message);
  setTimeout(() => message.remove(), 4000);
}

function celebrateGoal() {
  const container = document.getElementById("confetti-container");
  if (!container) return;
  const colors = ["#f43f5e", "#10b981", "#3b82f6", "#f59e0b", "#a855f7", "#ec4899"];
  const pieceCount = 80;

  for (let i = 0; i < pieceCount; i++) {
    const piece = document.createElement("div");
    piece.className = "confetti-piece";
    piece.style.left = `${Math.random() * 100}vw`;
    piece.style.backgroundColor = colors[Math.floor(Math.random() * colors.length)];
    piece.style.animationDuration = `${2 + Math.random() * 1.5}s`;
    piece.style.animationDelay = `${Math.random() * 0.3}s`;
    container.appendChild(piece);
    piece.addEventListener("animationend", () => piece.remove());
  }
}

document.addEventListener("DOMContentLoaded", () => {
  const players = JSON.parse(document.getElementById("players-data").textContent);
  const teamPlayers = JSON.parse(
    document.getElementById("team-players-data").textContent
  );
  const matchInfo = document.getElementById("match-info");
  const goalBtn = document.getElementById("goal-btn");
  const opponentGoalBtn = document.getElementById("opponent-goal-btn");
  const panelWrapper = document.getElementById("player-buttons-wrapper");
  const backBtn = document.getElementById("back-btn");
  const ownGoalBtn = document.getElementById("own-goal-btn");
  const panel = document.getElementById("player-buttons");
  const assistChoice = document.getElementById("assist-choice");
  const assistBtn = document.getElementById("assist-btn");
  const noAssistBtn = document.getElementById("no-assist-btn");
  const assistPanel = document.getElementById("assist-player-buttons");
  const assistPanelWrapper = document.getElementById("assist-player-buttons-wrapper");
  const assistBackBtn = document.getElementById("assist-back-btn");
  const goalsCountEl = document.getElementById("goals-count");
  const opponentGoalsCountEl = document.getElementById("opponent-goals-count");
  const undoBtn = document.getElementById("undo-btn");
  const halfTimeBtn = document.getElementById("half-time-btn");
  const dateDisplay = document.getElementById("date-display");
  const dateInput = document.getElementById("date-input");
  const lockMatchBtn = document.getElementById("lock-match-btn");
  const toggleHomeBtn = document.getElementById("toggle-home-btn");
  const deleteMatchBtn = document.getElementById("delete-match-btn");
  const manageSquadBtn = document.getElementById("manage-squad-btn");
  const squadPanel = document.getElementById("squad-panel");
  const squadButtons = document.getElementById("squad-buttons");
  const squadBackBtn = document.getElementById("squad-back-btn");
  const squadSaveBtn = document.getElementById("squad-save-btn");
  const csrftoken = getCookie("csrftoken");

  if (sessionStorage.getItem("celebrateGoal")) {
    sessionStorage.removeItem("celebrateGoal");
    celebrateGoal();
  }

  let currentGoalId = null;
  let scorerId = null;
  let selectedSquadIds = new Set();

  function hideAll() {
    matchInfo.classList.add("hidden");
    panelWrapper.classList.add("hidden");
    assistChoice.classList.add("hidden");
    assistPanelWrapper.classList.add("hidden");
    squadPanel.classList.add("hidden");
  }

  function reset() {
    hideAll();
    matchInfo.classList.remove("hidden");
  }

  function updateScoreboard(data) {
    goalsCountEl.textContent = data.goals_count;
    opponentGoalsCountEl.textContent = data.opponent_goals_count;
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

  function squadButtonClass(isSelected) {
    return isSelected
      ? "rounded-lg bg-white border border-sky-400 px-3 py-2 font-medium text-slate-800 shadow-sm transition"
      : "rounded-lg bg-slate-200 border border-slate-200 px-3 py-2 font-medium text-slate-400 transition";
  }

  function buildSquadButtons() {
    squadButtons.innerHTML = "";
    teamPlayers.forEach((player) => {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.textContent = player.name;
      btn.className = squadButtonClass(selectedSquadIds.has(player.id));
      btn.addEventListener("click", () => {
        if (selectedSquadIds.has(player.id)) {
          selectedSquadIds.delete(player.id);
        } else {
          selectedSquadIds.add(player.id);
        }
        btn.className = squadButtonClass(selectedSquadIds.has(player.id));
      });
      squadButtons.appendChild(btn);
    });
  }

  // Build the initial scorer buttons once, up front (no extra request needed).
  buildPlayerButtons(panel, null, (player) => recordGoal(player));

  function updateManageSquadBtnState() {
    if (!manageSquadBtn) return;
    if (players.length === 0) {
      manageSquadBtn.classList.remove("border-slate-300");
      manageSquadBtn.classList.add("border-2", "border-rose-500", "animate-pulse");
    } else {
      manageSquadBtn.classList.remove("border-2", "border-rose-500", "animate-pulse");
      manageSquadBtn.classList.add("border-slate-300");
    }
  }

  goalBtn?.addEventListener("click", () => {
    if (players.length === 0) {
      showWarningMessage("Select players first.");
      return;
    }

    // Rebuild in case the squad was updated since the last render.
    buildPlayerButtons(panel, null, (player) => recordGoal(player));
    hideAll();
    panelWrapper.classList.remove("hidden");
  });

  backBtn.addEventListener("click", () => {
    reset();
  });

  ownGoalBtn?.addEventListener("click", () => {
    recordOwnGoal();
  });

  opponentGoalBtn?.addEventListener("click", () => {
    recordOpponentGoal();
  });

  if (undoBtn) {
    undoBtn.addEventListener("click", () => {
      if (!confirm("Undo the last event?")) return;
      recordUndo();
    });
  }

  if (halfTimeBtn) {
    halfTimeBtn.addEventListener("click", () => {
      if (halfTimeBtn.disabled) return;
      recordHalfTime();
    });
  }

  manageSquadBtn?.addEventListener("click", () => {
    selectedSquadIds = new Set(players.map((player) => player.id));
    buildSquadButtons();
    hideAll();
    squadPanel.classList.remove("hidden");
  });

  squadBackBtn?.addEventListener("click", () => {
    reset();
  });

  squadSaveBtn?.addEventListener("click", () => {
    recordSquadUpdate();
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
    sessionStorage.setItem("celebrateGoal", "1");
    window.location.reload();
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
        updateScoreboard(data);
        hideAll();
        assistChoice.classList.remove("hidden");
      });
  }

  function recordOwnGoal() {
    fetch(`/${window.GAME_ID}/own-goal/`, {
      method: "POST",
      headers: { "X-CSRFToken": csrftoken },
    })
      .then((res) => res.json())
      .then((data) => {
        currentGoalId = data.goal_id;
        scorerId = null;
        updateScoreboard(data);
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
      .then(() => {
        sessionStorage.setItem("celebrateGoal", "1");
        window.location.reload();
      });
  }

  function recordOpponentGoal() {
    fetch(`/${window.GAME_ID}/opponent-goal/`, {
      method: "POST",
      headers: { "X-CSRFToken": csrftoken },
    })
      .then((res) => res.json())
      .then(() => {
        window.location.reload();
      });
  }

  function recordUndo() {
    fetch(`/${window.GAME_ID}/undo/`, {
      method: "POST",
      headers: { "X-CSRFToken": csrftoken },
    })
      .then((res) => res.json())
      .then(() => {
        window.location.reload();
      });
  }

  function recordHalfTime() {
    fetch(`/${window.GAME_ID}/half-time/`, {
      method: "POST",
      headers: { "X-CSRFToken": csrftoken },
    })
      .then((res) => res.json())
      .then(() => {
        window.location.reload();
      });
  }

  function recordSquadUpdate() {
    const params = new URLSearchParams();
    selectedSquadIds.forEach((id) => params.append("player_ids", id));

    fetch(`/${window.GAME_ID}/players/`, {
      method: "POST",
      headers: {
        "X-CSRFToken": csrftoken,
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body: params.toString(),
    })
      .then((res) =>
        res
          .json()
          .catch(() => ({
            ok: false,
            errors: { __all__: ["Unexpected server error."] },
          }))
      )
      .then((data) => {
        if (data.ok) {
          players.length = 0;
          players.push(...data.players);
          updateManageSquadBtnState();
          reset();
        } else {
          const message =
            (data.errors && data.errors.__all__ && data.errors.__all__[0]) ||
            "Could not update the squad.";
          alert(message);
        }
      });
  }

  function updateDate(newDate) {
    fetch(`/${window.GAME_ID}/date/`, {
      method: "POST",
      headers: {
        "X-CSRFToken": csrftoken,
        "Content-Type": "application/x-www-form-urlencoded",
      },
      body: `date=${encodeURIComponent(newDate)}`,
    })
      .then((res) =>
        res
          .json()
          .catch(() => ({ ok: false, errors: { date: ["Unexpected server error."] } }))
      )
      .then((data) => {
        if (data.ok) {
          window.location.reload();
        } else {
          const message =
            (data.errors && data.errors.date && data.errors.date[0]) ||
            "Could not update the date.";
          alert(message);
          dateInput.classList.add("hidden");
          dateDisplay.classList.remove("hidden");
        }
      });
  }

  if (dateDisplay && dateInput) {
    dateDisplay.addEventListener("click", () => {
      dateDisplay.classList.add("hidden");
      dateInput.classList.remove("hidden");
      dateInput.focus();
      if (dateInput.showPicker) {
        dateInput.showPicker();
      }
    });

    dateInput.addEventListener("change", () => {
      if (dateInput.value) {
        updateDate(dateInput.value);
      }
    });

    dateInput.addEventListener("blur", () => {
      dateInput.classList.add("hidden");
      dateDisplay.classList.remove("hidden");
    });
  }

  if (lockMatchBtn) {
    lockMatchBtn.addEventListener("click", () => {
      fetch(`/${window.GAME_ID}/toggle-editable/`, {
        method: "POST",
        headers: { "X-CSRFToken": csrftoken },
      })
        .then((res) => res.json())
        .then(() => {
          window.location.href = "/";
        });
    });
  }

  if (toggleHomeBtn) {
    toggleHomeBtn.addEventListener("click", () => {
      fetch(`/${window.GAME_ID}/toggle-home/`, {
        method: "POST",
        headers: { "X-CSRFToken": csrftoken },
      })
        .then((res) => res.json())
        .then(() => {
          window.location.reload();
        });
    });
  }

  if (deleteMatchBtn) {
    deleteMatchBtn.addEventListener("click", () => {
      if (!confirm("Delete this match? This cannot be undone.")) return;
      fetch(`/${window.GAME_ID}/delete/`, {
        method: "POST",
        headers: { "X-CSRFToken": csrftoken },
      })
        .then((res) => res.json())
        .then((data) => {
          if (data.ok) {
            window.location.href = "/";
          }
        });
    });
  }
});
