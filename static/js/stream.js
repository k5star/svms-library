// stream.js - HLS.js live stream player

const players = {};

async function startStream(channelId) {
    const statusEl = document.getElementById(`status-${channelId}`);
    statusEl.textContent = 'Starting...';

    try {
        const resp = await fetch(`/stream/${channelId}/start`, { method: 'POST' });
        const data = await resp.json();

        if (data.status === 'started') {
            statusEl.textContent = 'Connecting...';
            // Wait a moment for FFmpeg to generate initial segments
            setTimeout(() => initPlayer(channelId), 3000);
        } else {
            statusEl.textContent = 'Failed to start';
        }
    } catch (e) {
        statusEl.textContent = 'Error';
        console.error('Start stream error:', e);
    }
}

async function stopStream(channelId) {
    const statusEl = document.getElementById(`status-${channelId}`);

    // Destroy player
    if (players[channelId]) {
        players[channelId].destroy();
        delete players[channelId];
    }

    // Clear video element
    const container = document.getElementById(`player-${channelId}`);
    container.innerHTML = `<div class="flex items-center justify-center h-full text-gray-500">
        <span>CH ${channelId} - Click Start</span>
    </div>`;

    try {
        await fetch(`/stream/${channelId}/stop`, { method: 'POST' });
        statusEl.textContent = 'Stopped';
    } catch (e) {
        statusEl.textContent = 'Error stopping';
    }
}

function initPlayer(channelId) {
    const container = document.getElementById(`player-${channelId}`);
    const statusEl = document.getElementById(`status-${channelId}`);
    const hlsUrl = `/stream/${channelId}/hls/playlist.m3u8`;

    // Create video element
    container.innerHTML = '';
    const video = document.createElement('video');
    video.className = 'w-full h-full object-contain';
    video.autoplay = true;
    video.muted = true;
    video.controls = true;
    container.appendChild(video);

    if (Hls.isSupported()) {
        const hls = new Hls({
            liveSyncDurationCount: 3,
            liveMaxLatencyDurationCount: 6,
            enableWorker: true,
        });
        hls.loadSource(hlsUrl);
        hls.attachMedia(video);
        hls.on(Hls.Events.MANIFEST_PARSED, () => {
            video.play();
            statusEl.textContent = 'Live';
            statusEl.className = 'text-xs text-green-600 ml-2 font-medium';
        });
        hls.on(Hls.Events.ERROR, (event, data) => {
            if (data.fatal) {
                statusEl.textContent = 'Stream error';
                statusEl.className = 'text-xs text-red-500 ml-2';
            }
        });
        players[channelId] = hls;
    } else if (video.canPlayType('application/vnd.apple.mpegurl')) {
        // Safari native HLS
        video.src = hlsUrl;
        video.addEventListener('loadedmetadata', () => {
            video.play();
            statusEl.textContent = 'Live';
        });
    } else {
        statusEl.textContent = 'HLS not supported';
    }
}

function streamApp() {
    return {};
}
