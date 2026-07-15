const loginEl = document.getElementById("login");
const cameraEl = document.getElementById("camera");
const videoEl = document.getElementById("video");
const canvasEl = document.getElementById("canvas");
const cameraStatusEl = document.getElementById("camera-status");
const playingEl = document.getElementById("playing");
const statusEl = document.getElementById("status");
const revealBtn = document.getElementById("reveal-btn");
const answerEl = document.getElementById("answer");
const scanNextBtn = document.getElementById("scan-next-btn");

const canvasCtx = canvasEl.getContext("2d", { willReadFrequently: true });

let activeCardId = null;
let cameraStream = null;
let scanning = false;

function loginUrl() {
    return `/login?next=${encodeURIComponent(location.pathname + location.search)}`;
}

function goToLogin() {
    location.href = loginUrl();
}

function showLogin() {
    stopScanning();
    loginEl.hidden = false;
    cameraEl.hidden = true;
    playingEl.hidden = true;
    loginEl.querySelector("a").href = loginUrl();
}

function showCamera() {
    loginEl.hidden = true;
    playingEl.hidden = true;
    cameraEl.hidden = false;
    startScanning();
}

function showPlaying() {
    loginEl.hidden = true;
    cameraEl.hidden = true;
    playingEl.hidden = false;
    answerEl.hidden = true;
    revealBtn.hidden = false;
    revealBtn.disabled = false;
    scanNextBtn.hidden = true;
}

async function startScanning() {
    if (scanning) {
        return;
    }

    try {
        cameraStream = await navigator.mediaDevices.getUserMedia({
            video: { facingMode: "environment" }
        });
    } catch {
        cameraStatusEl.textContent = "Could not access the camera - check permissions.";
        return;
    }

    scanning = true;
    videoEl.srcObject = cameraStream;
    await videoEl.play();
    requestAnimationFrame(scanFrame);
}

function stopScanning() {
    scanning = false;

    if (cameraStream) {
        cameraStream.getTracks().forEach((track) => track.stop());
        cameraStream = null;
    }
}

function extractCardId(decodedText) {
    //Decoded QR content is a full https://.../reveal/<card_id> URL
    const match = decodedText.match(/\/reveal\/([^/?#]+)/);
    return match ? match[1] : null;
}

function scanFrame() {
    if (!scanning) {
        return;
    }

    if (videoEl.readyState === videoEl.HAVE_ENOUGH_DATA) {
        canvasEl.width = videoEl.videoWidth;
        canvasEl.height = videoEl.videoHeight;
        canvasCtx.drawImage(videoEl, 0, 0, canvasEl.width, canvasEl.height);

        const frame = canvasCtx.getImageData(0, 0, canvasEl.width, canvasEl.height);
        const code = jsQR(frame.data, frame.width, frame.height);

        if (code) {
            const cardId = extractCardId(code.data);
            if (cardId) {
                //Debounce: stop scanning before playCard runs, so the same card can't fire twice
                stopScanning();
                playCard(cardId);
                return;
            }
        }
    }

    requestAnimationFrame(scanFrame);
}

async function playCard(cardId) {
    activeCardId = cardId;
    showPlaying();
    statusEl.textContent = "Starting playback...";

    try {
        const response = await fetch(`/api/play/${cardId}`, { method: "POST" });

        if (response.status === 401) {
            goToLogin();
            return;
        }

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
        const response = await fetch(`/api/metadata/${activeCardId}`);

        if (response.status === 401) {
            goToLogin();
            return;
        }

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
        scanNextBtn.hidden = false;
    } catch {
        statusEl.textContent = "Could not reach the reveal service.";
        revealBtn.disabled = false;
    }
});

scanNextBtn.addEventListener("click", () => {
    activeCardId = null;
    showCamera();
});

if (!initialState.loggedIn) {
    showLogin();
} else if (initialState.initialCardId) {
    playCard(initialState.initialCardId);
} else {
    showCamera();
}
