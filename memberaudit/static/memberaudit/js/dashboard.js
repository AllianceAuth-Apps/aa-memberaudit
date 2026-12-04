/** Functionality for dashboard card. */

"use strict";

/* Fetch player count from endpoint and update DOM element. */
window.addEventListener("DOMContentLoaded", () => {
    const elemPlayerCount = document.getElementById("dashboard-player-count");

    fetch(elemPlayerCount.dataset.url)
        .then((response) => {
            if (response.ok) {
                return response.json();
            }
            throw new Error("Something went wrong");
        })
        .then((responseJson) => {
            const playerCount = responseJson.player_count;
            if (playerCount == null) {
                elemPlayerCount.textContent = "?";
            } else {
                elemPlayerCount.textContent = playerCount.toLocaleString();
            }
        })
        .catch((error) => {
            console.log(error);
            elemPlayerCount.textContent = "ERROR";
        });
});

/* Fetch total asset value from endpoint and update DOM element. */
window.addEventListener("DOMContentLoaded", () => {
    const elemAssetValue = document.getElementById("dashboard-asset-value");

    fetch(elemAssetValue.dataset.url)
        .then((response) => {
            // a redirect means the session has expired (login page)
            if (response.ok && !response.redirected) {
                return response.text();
            }
            throw new Error("Something went wrong");
        })
        .then((html) => {
            elemAssetValue.innerHTML = html;
        })
        .catch((error) => {
            console.log(error);
            elemAssetValue.textContent = "ERROR";
        });
});
