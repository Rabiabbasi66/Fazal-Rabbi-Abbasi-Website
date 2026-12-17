/* ==========================================================================
   Fazal-E-Rabbi Abbasi — portfolio interactions
   - typed status pill, mobile nav, scroll progress, section fade-ins
   - skills rendered from the existing skill groups
   - contact form via Formspree (with portfolio backend fallback)
   ========================================================================== */

const SKILLS = [
  {
    title: 'Languages & Frontend',
    items: ['Python', 'HTML', 'CSS', 'JavaScript', 'React', 'Three.js (basic)'],
  },
  {
    title: 'Mobile',
    items: ['Flutter', 'React Native'],
  },
  {
    title: 'Backend & APIs',
    items: ['FastAPI', 'REST APIs', 'Redis', 'Postman'],
  },
  {
    title: 'Databases',
    items: ['MongoDB', 'PostgreSQL'],
  },
  {
    title: 'AI & ML',
    items: [
      'LLMs',
      'Prompt engineering',
      'Token prediction (how LLMs generate text)',
      'Ultralytics YOLOv8 (classification)',
      'Streamlit',
      'Modal',
    ],
  },
  {
    title: 'DevOps & Cloud',
    items: ['Linux', 'Docker', 'Nginx', 'Git', 'GitHub', 'CI/CD', 'GitHub Actions'],
  },
  {
    title: 'Deployment',
    items: ['Vercel', 'Netlify'],
  },
];

/* Paste your Formspree form ID here (the part after /f/ in https://formspree.io/f/<id>).
   Until it is set, the form sends through the existing portfolio backend endpoint. */
const FORMSPREE_FORM_ID = '';
const FORMSPREE_ENDPOINT = FORMSPREE_FORM_ID ? `https://formspree.io/f/${FORMSPREE_FORM_ID}` : '';
const CONTACT_FALLBACK_ENDPOINT = 'https://fazal-rabbi-abbasi-website-dcbx.vercel.app/contact';

const reducedMotion = window.matchMedia('(prefers-reduced-motion: reduce)');
const $ = (selector, root = document) => root.querySelector(selector);
const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

/* ---------- Current year ---------- */
const yearEl = $('#year');
if (yearEl) yearEl.textContent = String(new Date().getFullYear());

/* ---------- Mobile navigation ---------- */
const nav = $('#nav');
const navToggle = $('#nav-toggle');

function setMenu(open) {
  if (!nav || !navToggle) return;
  nav.classList.toggle('is-open', open);
  navToggle.setAttribute('aria-expanded', String(open));
  navToggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
}

if (nav && navToggle) {
  navToggle.addEventListener('click', () => {
    setMenu(!nav.classList.contains('is-open'));
  });

  nav.addEventListener('click', (event) => {
    if (event.target.closest('a')) setMenu(false);
  });

  document.addEventListener('click', (event) => {
    if (!nav.contains(event.target)) setMenu(false);
  });

  document.addEventListener('keydown', (event) => {
    if (event.key === 'Escape' && nav.classList.contains('is-open')) {
      setMenu(false);
      navToggle.focus();
    }
  });

  window.addEventListener('resize', () => {
    if (window.innerWidth >= 960) setMenu(false);
  });
}

/* ---------- Scroll progress + active nav link ---------- */
const progressBar = $('#scroll-progress-bar');
const navLinks = $$('.nav__link');
const navSections = navLinks
  .map((link) => document.querySelector(link.getAttribute('href')))
  .filter(Boolean);

let scrollTicking = false;

function updateScrollUi() {
  scrollTicking = false;

  if (progressBar) {
    const doc = document.documentElement;
    const max = doc.scrollHeight - window.innerHeight;
    const ratio = max > 0 ? Math.min(Math.max(window.scrollY / max, 0), 1) : 0;
    progressBar.style.transform = `scaleX(${ratio.toFixed(4)})`;
  }

  if (navSections.length) {
    const offset = window.innerHeight * 0.35;
    let activeId = '';
    for (const section of navSections) {
      if (section.getBoundingClientRect().top <= offset) activeId = section.id;
    }
    for (const link of navLinks) {
      link.classList.toggle('is-active', link.getAttribute('href') === `#${activeId}`);
    }
  }
}

function requestScrollUi() {
  if (scrollTicking) return;
  scrollTicking = true;
  window.requestAnimationFrame(updateScrollUi);
}

window.addEventListener('scroll', requestScrollUi, { passive: true });
window.addEventListener('resize', requestScrollUi, { passive: true });
window.addEventListener('hashchange', requestScrollUi, { passive: true });

/* ---------- Typed status pill ---------- */
const statusTyper = $('[data-status-typer]');
if (statusTyper && !reducedMotion.matches) {
  const fullStatus = statusTyper.textContent.trim();
  statusTyper.textContent = '';
  let index = 0;

  const typeNext = () => {
    index += 1;
    statusTyper.textContent = fullStatus.slice(0, index);
    if (index < fullStatus.length) window.setTimeout(typeNext, 48);
  };

  window.setTimeout(typeNext, 320);
}

/* ---------- Fade-in reveals (once) ---------- */
const revealEls = $$('.reveal');
if (!reducedMotion.matches && 'IntersectionObserver' in window && revealEls.length) {
  document.documentElement.classList.add('motion-ready');

  const revealObserver = new IntersectionObserver(
    (entries, observer) => {
      entries.forEach((entry) => {
        if (!entry.isIntersecting) return;
        entry.target.classList.add('is-visible');
        observer.unobserve(entry.target);
      });
    },
    { threshold: 0.12, rootMargin: '0px 0px -6% 0px' }
  );

  revealEls.forEach((el) => revealObserver.observe(el));
} else {
  revealEls.forEach((el) => el.classList.add('is-visible'));
}

/* ---------- Skills ---------- */
const skillsRoot = $('[data-skills-root]');
if (skillsRoot) {
  skillsRoot.innerHTML = SKILLS.map((group) => `
    <div class="skill-row">
      <h3 class="skill-row__title">${group.title}</h3>
      <ul class="skill-tags">
        ${group.items.map((item) => `<li class="skill-tag">${item}</li>`).join('')}
      </ul>
    </div>
  `).join('');
}

/* ---------- Obfuscated email links ---------- */
$$('[data-email-link]').forEach((link) => {
  link.addEventListener('click', (event) => {
    event.preventDefault();
    const user = atob(link.dataset.emailUser || '');
    const domain = atob(link.dataset.emailDomain || '');
    if (user && domain) window.location.href = `mailto:${user}@${domain}`;
  });
});

/* ---------- Contact form ---------- */
const contactForm = $('#contact-form');
if (contactForm) {
  const statusEl = $('#form-status', contactForm);
  const submitBtn = $('button[type="submit"]', contactForm);
  const submitLabel = submitBtn ? submitBtn.textContent : 'Send message';
  const fields = {
    name: $('#name', contactForm),
    email: $('#email', contactForm),
    message: $('#message', contactForm),
    website: $('#website', contactForm),
    gotcha: $('#_gotcha', contactForm),
  };
  const EMAIL_RE = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

  function setStatus(message, type) {
    if (!statusEl) return;
    statusEl.textContent = message;
    statusEl.classList.remove('is-success', 'is-error');
    if (type) statusEl.classList.add(`is-${type}`);
  }

  function markInvalid(field, invalid) {
    if (!field) return;
    if (invalid) field.setAttribute('aria-invalid', 'true');
    else field.removeAttribute('aria-invalid');
  }

  Object.values(fields).forEach((field) => {
    if (!field) return;
    field.addEventListener('input', () => {
      markInvalid(field, false);
      if (statusEl && statusEl.classList.contains('is-error')) setStatus('', '');
    });
  });

  contactForm.addEventListener('submit', async (event) => {
    event.preventDefault();

    const name = fields.name.value.trim();
    const email = fields.email.value.trim();
    const message = fields.message.value.trim();
    const honeypot = `${fields.website.value}${fields.gotcha.value}`.trim();

    const nameBad = name.length < 2 || name.length > 100;
    const emailBad = !EMAIL_RE.test(email) || email.length > 254;
    const messageBad = message.length < 10 || message.length > 2000;

    markInvalid(fields.name, nameBad);
    markInvalid(fields.email, emailBad);
    markInvalid(fields.message, messageBad);

    if (nameBad || emailBad || messageBad) {
      if (nameBad) fields.name.focus();
      else if (emailBad) fields.email.focus();
      else fields.message.focus();
      setStatus('Please check the highlighted fields and try again.', 'error');
      return;
    }

    // Bot trap: quietly accept without sending anything.
    if (honeypot) {
      contactForm.reset();
      setStatus('Thanks! Your message has been sent.', 'success');
      return;
    }

    if (submitBtn) {
      submitBtn.disabled = true;
      submitBtn.textContent = 'Sending…';
    }
    setStatus('Sending your message…', '');

    const endpoint = FORMSPREE_ENDPOINT || CONTACT_FALLBACK_ENDPOINT;
    const payload = FORMSPREE_ENDPOINT
      ? {
          name,
          email,
          message,
          _replyto: email,
          _subject: `Portfolio message from ${name}`,
          _gotcha: fields.gotcha.value,
        }
      : {
          name,
          email,
          subject: `Portfolio message from ${name}`,
          message,
          website: fields.website.value,
        };

    try {
      const response = await fetch(endpoint, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Accept: 'application/json',
        },
        body: JSON.stringify(payload),
      });

      if (!response.ok) {
        let detail = '';
        try {
          const data = await response.json();
          if (Array.isArray(data.errors) && data.errors.length) {
            detail = data.errors.map((err) => err.message || err.field || '').filter(Boolean).join(' ');
          } else if (typeof data.detail === 'string') {
            detail = data.detail;
          }
        } catch (_) {
          /* ignore non-JSON error body */
        }
        throw new Error(detail || 'Your message could not be sent. Please try again or use email/WhatsApp.');
      }

      contactForm.reset();
      setStatus('Thanks! Your message has been sent. I will get back to you soon.', 'success');
    } catch (error) {
      const msg = error instanceof Error && error.message
        ? error.message
        : 'Something went wrong. Please try again or email me directly.';
      setStatus(msg, 'error');
    } finally {
      if (submitBtn) {
        submitBtn.disabled = false;
        submitBtn.textContent = submitLabel;
      }
    }
  });
}
