// notifications.js - WebSocket alarm notifications

(function() {
    // Connect to SocketIO for real-time alarm events
    if (typeof io !== 'undefined') {
        const socket = io();

        socket.on('connect', () => {
            console.log('WebSocket connected for alarm notifications');
        });

        socket.on('alarm', (data) => {
            showAlarmToast(data);
        });

        socket.on('disconnect', () => {
            console.log('WebSocket disconnected');
        });
    }

    function showAlarmToast(alarm) {
        const toast = document.createElement('div');
        const severityColors = {
            critical: 'bg-red-600',
            high: 'bg-orange-500',
            medium: 'bg-yellow-500',
            low: 'bg-blue-500',
        };
        const bgColor = severityColors[alarm.severity] || 'bg-gray-600';

        toast.className = `fixed top-4 right-4 z-[100] ${bgColor} text-white rounded-lg shadow-lg p-4 max-w-sm
                          transform transition-all duration-300 translate-x-full`;
        toast.innerHTML = `
            <div class="flex items-start space-x-3">
                <div class="flex-shrink-0">
                    <svg class="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                        <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2"
                              d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3 0 11-6 0v-1m6 0H9"/>
                    </svg>
                </div>
                <div class="flex-1">
                    <p class="font-semibold text-sm">CH${alarm.channel_id} - ${alarm.alarm_type}</p>
                    <p class="text-xs mt-1 opacity-90">${alarm.description || 'New alarm event'}</p>
                </div>
                <button onclick="this.parentElement.parentElement.remove()" class="text-white/70 hover:text-white">
                    &times;
                </button>
            </div>
        `;

        document.body.appendChild(toast);
        requestAnimationFrame(() => {
            toast.classList.remove('translate-x-full');
        });

        // Auto-remove after 8 seconds
        setTimeout(() => {
            toast.classList.add('translate-x-full');
            setTimeout(() => toast.remove(), 300);
        }, 8000);
    }
})();
