const statusEl = document.getElementById("status");
const revealBtn = document.getElementById("reveal-btn");
const answerEl = document.getElementById("answer");

async function startPlayback() {
    try {
        const response = await fetch(`/reveal/${cardId}/play`, { method: "POST" });
        const data = await response.json();

        statusEl.textContent = response.ok
            ? "Playing - guess the song!"
            : (data.error || "Could not start playback.");
    } catch {
        statusEl.textContent = "Could not reach the reveal service.";
    }
}

revealBtn.addEventListener("click", async () => {
    revealBtn.disabled = true;

    try {
        const response = await fetch(`/reveal/${cardId}/metadata`);
        const data = await response.json();

        if (!response.ok) {
            statusEl.textContent = data.error || "Could not load the answer.";
            revealBtn.disabled = false;
            return;
        }

        answerEl.innerHTML = `
            <span class="year">${data.release_date}</span>
            ${data.artists} - ${data.title}
        `;
        answerEl.hidden = false;
        revealBtn.hidden = true;
    } catch {
        statusEl.textContent = "Could not reach the reveal service.";
        revealBtn.disabled = false;
    }
});

startPlayback();
