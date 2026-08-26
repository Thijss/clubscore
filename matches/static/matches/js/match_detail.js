function getCookie(name) {
  const match = document.cookie.match(new RegExp("(^| )" + name + "=([^;]+)"));
  return match ? decodeURIComponent(match[2]) : null;
}

document.addEventListener("DOMContentLoaded", () => {
  const unlockMatchBtn = document.getElementById("unlock-match-btn");
  const csrftoken = getCookie("csrftoken");

  if (unlockMatchBtn) {
    unlockMatchBtn.addEventListener("click", () => {
      fetch(`/${window.GAME_ID}/toggle-editable/`, {
        method: "POST",
        headers: { "X-CSRFToken": csrftoken },
      })
        .then((res) => res.json())
        .then(() => {
          window.location.href = `/${window.GAME_ID}/edit/`;
        });
    });
  }
});
