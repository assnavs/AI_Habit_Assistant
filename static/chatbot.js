document.getElementById('send-btn').addEventListener('click', sendMessage);
document.getElementById('user-input').addEventListener('keypress', function(e) {
  if (e.key === 'Enter') sendMessage();
});

function sendMessage() {
  const input = document.getElementById('user-input');
  const msg = input.value.trim();
  if (!msg) return;

  const chatBox = document.getElementById('chat-box');
  chatBox.innerHTML += `<p class="text-sm text-gray-700"><strong>You:</strong> ${msg}</p>`;
  input.value = '';

  fetch('/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message: msg })
  })
  .then(res => res.json())
  .then(data => {
    chatBox.innerHTML += `<p class="text-sm text-blue-700"><strong>Coach:</strong> ${data.reply}</p>`;
    chatBox.scrollTop = chatBox.scrollHeight;
  });
}
