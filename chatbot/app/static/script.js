  (function() {
    const sessionId = "sess-" + Math.random().toString(36).substring(2);
    const logContainer = document.getElementById('log');
    const inputField = document.getElementById('input');
    const sendBtn = document.getElementById('send');
    const resetBtn = document.getElementById('reset');

    let isWaiting = false;
    let typingElement = null;

    function scrollToBottom() {
      logContainer.scrollTop = logContainer.scrollHeight;
    }

    function addMessage(text, sender) {
      const div = document.createElement('div');
      div.className = `message ${sender === 'user' ? 'user-message' : 'bot-message'}`;
      // On interprète le texte comme du HTML (pour les retours à la ligne et éventuelles mises en forme)
      div.innerHTML = text;
      logContainer.appendChild(div);
      scrollToBottom();
      return div;
    }

    function showTypingIndicator() {
      if (typingElement) typingElement.remove();
      const container = document.createElement('div');
      container.className = 'typing-indicator';
      for (let i = 0; i < 3; i++) {
        const dot = document.createElement('div');
        dot.className = 'typing-dot';
        container.appendChild(dot);
      }
      logContainer.appendChild(container);
      typingElement = container;
      scrollToBottom();
    }

    function hideTypingIndicator() {
      if (typingElement) {
        typingElement.remove();
        typingElement = null;
      }
    }

    async function sendMessage(message) {
      if (isWaiting) return;
      isWaiting = true;
      sendBtn.disabled = true;

      // Afficher le message de l'utilisateur
      addMessage(message, 'user');
      inputField.value = '';
      showTypingIndicator();

      try {
        const response = await fetch('/v1/chat', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ session_id: sessionId, message }),
        });
        const data = await response.json();
        hideTypingIndicator();
        if (response.ok) {
          // On utilise innerHTML pour permettre des retours à la ligne dans le message
          addMessage(data.reply.replace(/\n/g, '<br/>'), 'bot');
        } else {
          addMessage(`❌ Erreur : ${data.detail || 'Requête invalide'}`, 'bot');
        }
      } catch (err) {
        hideTypingIndicator();
        addMessage(`⚠️ Problème réseau : ${err.message}`, 'bot');
      } finally {
        isWaiting = false;
        sendBtn.disabled = false;
        inputField.focus();
      }
    }

    function resetConversation() {
      fetch('/v1/chat/reset', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ session_id: sessionId }),
      }).catch(e => console.warn);
      // Vider le log et remettre un message d'accueil
      logContainer.innerHTML = '';
      const welcome = document.createElement('div');
      welcome.className = 'message bot-message';
      welcome.innerHTML = '<strong>🧹 Conversation réinitialisée.</strong><br/>Décrivez à nouveau votre besoin d’infrastructure.';
      logContainer.appendChild(welcome);
      scrollToBottom();
    }

    // Événements
    sendBtn.addEventListener('click', () => {
      const msg = inputField.value.trim();
      if (msg && !isWaiting) sendMessage(msg);
    });
    inputField.addEventListener('keypress', (e) => {
      if (e.key === 'Enter' && !isWaiting && inputField.value.trim()) {
        e.preventDefault();
        sendMessage(inputField.value.trim());
      }
    });
    resetBtn.addEventListener('click', resetConversation);

    // Focus initial
    inputField.focus();
  })();
