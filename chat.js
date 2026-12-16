(() => {
  'use strict';

  const CHAT_API_URL = 'https://fazal-rabbi-abbasi-website-dcbx.vercel.app/api/chat';

  const widget = document.querySelector('[data-chat-widget]');
  if (!widget) return;

  const launcher = widget.querySelector('[data-chat-launcher]');
  const panel = widget.querySelector('[data-chat-panel]');
  const messagesEl = widget.querySelector('[data-chat-messages]');
  const suggestionsEl = widget.querySelector('[data-chat-suggestions]');
  const form = widget.querySelector('[data-chat-form]');
  const input = widget.querySelector('[data-chat-input]');
  const sendBtn = widget.querySelector('[data-chat-send]');
  const clearBtn = widget.querySelector('[data-chat-clear]');
  const closeBtn = widget.querySelector('[data-chat-close]');

  const welcomeText =
    "Hi! Ask me about Fazal's projects, skills, experience or how to contact him.";

  let history = [];
  let isSending = false;

  function scrollToBottom() {
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  }

  function renderInline(text) {
    const codeSpans = [];
    let safe = escapeHtml(text).replace(/`([^`]+)`/g, (_, code) => {
      codeSpans.push(`<code>${code}</code>`);
      return `\u0000${codeSpans.length - 1}\u0000`;
    });
    safe = safe.replace(/\[([^\]]+)\]\((https?:\/\/[^\s)]+)\)/g, (_, label, url) => {
      return `<a href="${url}" target="_blank" rel="noopener noreferrer">${label}</a>`;
    });
    safe = safe.replace(/\*\*([^*]+)\*\*/g, '<strong>$1</strong>');
    safe = safe.replace(/(^|[^*])\*([^*\n]+)\*/g, '$1<em>$2</em>');
    safe = safe.replace(/\u0000(\d+)\u0000/g, (_, index) => codeSpans[Number(index)]);
    return safe;
  }

  function renderMarkdown(text) {
    const lines = String(text).replace(/\r\n/g, '\n').split('\n');
    const parts = [];
    let listItems = [];

    const flushList = () => {
      if (listItems.length) {
        parts.push(`<ul>${listItems.map((item) => `<li>${renderInline(item)}</li>`).join('')}</ul>`);
        listItems = [];
      }
    };

    let paragraph = [];
    const flushParagraph = () => {
      if (paragraph.length) {
        parts.push(`<p>${paragraph.map(renderInline).join('<br>')}</p>`);
        paragraph = [];
      }
    };

    lines.forEach((line) => {
      const trimmed = line.trim();
      const listMatch = /^[-*]\s+(.+)$/.exec(trimmed);
      if (listMatch) {
        flushParagraph();
        listItems.push(listMatch[1]);
      } else if (!trimmed) {
        flushList();
        flushParagraph();
      } else {
        flushList();
        paragraph.push(trimmed);
      }
    });
    flushList();
    flushParagraph();
    return parts.join('') || '<p></p>';
  }

  function addMessage(role, text, options = {}) {
    const wrapper = document.createElement('div');
    wrapper.className = `chat-msg chat-msg--${role}${options.error ? ' is-error' : ''}`;

    const bubble = document.createElement('div');
    bubble.className = 'chat-msg__bubble';

    if (role === 'assistant') {
      bubble.innerHTML = renderMarkdown(text);
    } else {
      bubble.textContent = text;
    }

    wrapper.appendChild(bubble);

    if (options.pending) {
      wrapper.classList.add('is-pending');
      bubble.innerHTML = '<span class="chat-typing" aria-hidden="true"><span></span><span></span><span></span></span><span class="sr-only">Thinking…</span>';
    }

    if (options.sources && options.sources.length) {
      const sources = document.createElement('div');
      sources.className = 'chat-sources';
      const label = document.createElement('span');
      label.className = 'chat-sources__label';
      label.textContent = 'Sources';
      sources.appendChild(label);
      options.sources.forEach((item) => {
        const chip = document.createElement('span');
        chip.className = 'chat-source';
        const file = String(item.source || 'knowledge').replace(/\.md$/i, '');
        const heading = String(item.heading || '').trim();
        chip.textContent = heading ? `${file} · ${heading}` : file;
        chip.title = heading ? `${item.source} — ${heading}` : String(item.source || '');
        sources.appendChild(chip);
      });
      wrapper.appendChild(sources);
    }

    messagesEl.appendChild(wrapper);
    scrollToBottom();
    return { wrapper, bubble };
  }

  function setOpen(open) {
    panel.hidden = !open;
    launcher.setAttribute('aria-expanded', String(open));
    widget.classList.toggle('is-open', open);
    if (open) {
      window.requestAnimationFrame(() => {
        input.focus();
        scrollToBottom();
      });
    }
  }

  launcher.addEventListener('click', () => setOpen(panel.hidden));
  closeBtn.addEventListener('click', () => {
    setOpen(false);
    launcher.focus();
  });

  widget.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && !panel.hidden) {
      event.preventDefault();
      setOpen(false);
      launcher.focus();
    }
  });

  clearBtn.addEventListener('click', () => {
    if (panel.hidden) setOpen(true);
    history = [];
    messagesEl.innerHTML = '';
    addMessage('assistant', welcomeText);
    suggestionsEl.hidden = false;
    input.value = '';
    autoResize();
    updateSendState();
    input.focus();
  });

  function autoResize() {
    if (panel.hidden) return;
    input.style.height = 'auto';
    input.style.height = `${Math.min(input.scrollHeight, 110)}px`;
  }

  function updateSendState() {
    sendBtn.disabled = isSending || input.value.trim().length === 0;
  }

  function parseSSEBlock(block) {
    let eventName = 'message';
    const dataLines = [];
    block.split('\n').forEach((rawLine) => {
      const line = rawLine.replace(/\r$/, '');
      if (line.startsWith('event:')) eventName = line.slice(6).trim();
      else if (line.startsWith('data:')) dataLines.push(line.slice(5).trim());
    });
    if (!dataLines.length) return null;
    let data = {};
    try {
      data = JSON.parse(dataLines.join('\n'));
    } catch {
      return null;
    }
    return { event: eventName, data };
  }

  async function readError(response) {
    const fallback =
      response.status === 429
        ? 'Too many questions right now. Please wait a minute and try again.'
        : 'The assistant is unavailable right now. Please try again or use the contact form.';
    try {
      const data = await response.json();
      if (typeof data.detail === 'string' && data.detail) return data.detail;
      return fallback;
    } catch {
      return fallback;
    }
  }

  async function ask(question) {
    const text = question.trim();
    if (!text || isSending) return;

    isSending = true;
    updateSendState();
    suggestionsEl.hidden = true;
    addMessage('user', text);
    input.value = '';
    autoResize();

    const pending = addMessage('assistant', '', { pending: true });
    let answer = '';
    let sources = [];
    let streamError = '';

    try {
      const response = await fetch(CHAT_API_URL, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'text/event-stream' },
        body: JSON.stringify({ message: text, history: history.slice(-8) }),
      });

      if (!response.ok) {
        throw new Error(await readError(response));
      }

      if (!response.body) {
        throw new Error('Your browser does not support streaming answers.');
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder();
      let buffer = '';

      const handleBlock = (block) => {
        const parsed = parseSSEBlock(block);
        if (!parsed) return false;
        const { event, data } = parsed;
        if (event === 'token') {
          answer += data.text || '';
          pending.wrapper.classList.remove('is-pending');
          pending.bubble.innerHTML = renderMarkdown(answer);
          scrollToBottom();
        } else if (event === 'sources') {
          sources = Array.isArray(data.sources) ? data.sources : [];
        } else if (event === 'error') {
          streamError = data.message || 'Something went wrong while answering.';
        } else if (event === 'done') {
          return true;
        }
        return false;
      };

      let finished = false;
      while (!finished) {
        const { value, done } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true }).replace(/\r\n/g, '\n');
        let boundary = buffer.indexOf('\n\n');
        while (boundary !== -1) {
          const block = buffer.slice(0, boundary);
          buffer = buffer.slice(boundary + 2);
          if (handleBlock(block)) {
            finished = true;
            break;
          }
          boundary = buffer.indexOf('\n\n');
        }
      }
      if (!finished && buffer.trim()) handleBlock(buffer);
      if (finished) {
        try {
          await reader.cancel();
        } catch {
          /* stream already closed */
        }
      }
    } catch (error) {
      streamError = error instanceof Error && error.message ? error.message : 'Could not reach the assistant.';
    } finally {
      pending.wrapper.classList.remove('is-pending');
      let finalText = answer.trim();
      if (streamError) {
        finalText = finalText
          ? `${finalText}\n\n${streamError}`
          : streamError;
        if (!answer.trim()) pending.wrapper.classList.add('is-error');
      }
      if (!finalText) {
        finalText = 'I could not produce an answer. Please try again or use the contact form.';
        pending.wrapper.classList.add('is-error');
      }
      pending.bubble.innerHTML = renderMarkdown(finalText);

      if (sources.length && answer.trim() && !streamError) {
        const sourceRow = document.createElement('div');
        sourceRow.className = 'chat-sources';
        const label = document.createElement('span');
        label.className = 'chat-sources__label';
        label.textContent = 'Sources';
        sourceRow.appendChild(label);
        sources.forEach((item) => {
          const chip = document.createElement('span');
          chip.className = 'chat-source';
          const file = String(item.source || 'knowledge').replace(/\.md$/i, '');
          const heading = String(item.heading || '').trim();
          chip.textContent = heading ? `${file} · ${heading}` : file;
          sourceRow.appendChild(chip);
        });
        pending.wrapper.appendChild(sourceRow);
      }

      if (answer.trim() && !streamError) {
        history.push({ role: 'user', content: text });
        history.push({ role: 'assistant', content: answer.trim() });
        history = history.slice(-8);
      }

      isSending = false;
      updateSendState();
      scrollToBottom();
      if (!panel.hidden) input.focus();
    }
  }

  form.addEventListener('submit', (event) => {
    event.preventDefault();
    ask(input.value);
  });

  input.addEventListener('input', () => {
    autoResize();
    updateSendState();
  });

  input.addEventListener('keydown', (event) => {
    if (event.key === 'Enter' && !event.shiftKey && !event.isComposing) {
      event.preventDefault();
      if (!isSending) ask(input.value);
    }
  });

  suggestionsEl.querySelectorAll('[data-chat-suggestion]').forEach((button) => {
    button.addEventListener('click', () => {
      const question = button.textContent.trim();
      input.value = question;
      updateSendState();
      ask(question);
    });
  });

  updateSendState();
})();
