document.addEventListener('DOMContentLoaded', function () {
    const chatForm = document.getElementById('chat-form');
    const messageInput = document.getElementById('message-input');
    const chatMessages = document.getElementById('chat-messages');
    const clearChatBtn = document.getElementById('clear-chat');
    const sendButton = document.getElementById('send-button');
    const characterCounter = document.getElementById('character-counter');

    function addMessage(content, isUser = false) {
        const template = document.getElementById('message-template').content.cloneNode(true);
        const messageEl = template.querySelector('.message');
        const contentEl = template.querySelector('.message-content');
        const timeEl = template.querySelector('.message-time');

        messageEl.classList.add(isUser ? 'user-message' : 'bot-message');
        contentEl.innerHTML = content.replace(/\n/g, '<br>');
        timeEl.textContent = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });

        chatMessages.appendChild(template);
        chatMessages.scrollTop = chatMessages.scrollHeight;

        return messageEl;
    }

    function showTypingIndicator() {
        const template = document.getElementById('typing-template').content.cloneNode(true);
        const indicator = template.querySelector('.typing-indicator');
        indicator.id = 'typing-indicator';
        chatMessages.appendChild(indicator);
        chatMessages.scrollTop = chatMessages.scrollHeight;
        return indicator;
    }

    function hideTypingIndicator() {
        const indicator = document.getElementById('typing-indicator');
        if (indicator) {
            indicator.remove();
        }
    }

    messageInput.addEventListener('input', function () {
        this.style.height = 'auto';
        this.style.height = this.scrollHeight + 'px';
    });

    chatForm.addEventListener('submit', async function (e) {
        e.preventDefault();
        const message = messageInput.value.trim();
        if (!message) return;

        addMessage(message, true);
        messageInput.value = '';
        messageInput.style.height = 'auto';

        messageInput.disabled = true;
        sendButton.disabled = true;

        const typingIndicator = showTypingIndicator();
        let errorOccurred = false;

        try {
            // Add a timeout for the fetch request (35 seconds)
            const controller = new AbortController();
            const timeoutId = setTimeout(() => controller.abort(), 35000);

            const response = await fetch('/api/chat', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').getAttribute('content')
                },
                body: JSON.stringify({ message }),
                signal: controller.signal
            });
            clearTimeout(timeoutId);

            if (!response.ok) {
                const errorData = await response.json().catch(() => ({}));
                throw new Error(errorData.error || 'Failed to get response from server');
            }

            const data = await response.json();

            if (response.ok) {
                addMessage(data.response, false);
            } else {
                throw new Error(data.error || 'Terjadi kesalahan');
            }
        } catch (error) {
            console.error('Error:', error);
            addMessage('Maaf, terjadi kesalahan. Silakan coba lagi nanti.', false);
        } finally {
            hideTypingIndicator();
            messageInput.disabled = false;
            sendButton.disabled = false;
            messageInput.focus();
        }
    });

    clearChatBtn.addEventListener('click', async function () {
        if (confirm('Apakah Anda yakin ingin menghapus riwayat percakapan?')) {
            try {
                const response = await fetch('/api/clear', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': document.querySelector('meta[name="csrf-token"]').getAttribute('content')
                    }
                });

                if (response.ok) {
                    const messages = chatMessages.querySelectorAll('.message, .typing-indicator');
                    messages.forEach(msg => {
                        if (!msg.classList.contains('welcome-message')) {
                            msg.remove();
                        }
                    });
                }
            } catch (error) {
                console.error('Error clearing chat:', error);
                alert('Gagal menghapus riwayat percakapan');
            }
        }
    });

    messageInput.addEventListener('input', function () {
        const count = this.value.length;
        characterCounter.textContent = `${count}/600`; // Add a span#character-counter in HTML
    });
    

    messageInput.focus();
});
