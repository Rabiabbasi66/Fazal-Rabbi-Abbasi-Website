/* ==========================================================================
   main.js — navigation, skills, motion system, GitHub feed, contact
   Vanilla JS, no dependencies.
   ========================================================================== */

/* ==========================================================================
   Skills / toolkit — edit this single list to change the groups and chips.
   Each item maps to an inline SVG symbol named `i-skill-<icon>`.
   ========================================================================== */
const SKILLS = [
  {
    title: 'Languages & Frontend',
    items: [
      { name: 'Python', icon: 'python' },
      { name: 'HTML', icon: 'html' },
      { name: 'CSS', icon: 'css' },
      { name: 'JavaScript', icon: 'javascript' },
      { name: 'React', icon: 'react' },
      { name: 'Three.js (basic)', icon: 'three' },
    ],
  },
  {
    title: 'Backend & APIs',
    items: [
      { name: 'FastAPI', icon: 'fastapi' },
      { name: 'REST APIs', icon: 'api' },
      { name: 'Redis', icon: 'redis' },
      { name: 'Postman', icon: 'postman' },
    ],
  },
  {
    title: 'Databases',
    items: [
      { name: 'MongoDB', icon: 'mongodb' },
      { name: 'MySQL', icon: 'mysql' },
    ],
  },
  {
    title: 'AI & ML',
    items: [
      { name: 'LLMs', icon: 'llm' },
      { name: 'Prompt engineering', icon: 'prompt' },
      { name: 'RAG', icon: 'rag' },
      { name: 'Token prediction (how LLMs generate text)', icon: 'token' },
      { name: 'Ultralytics YOLOv8 (classification)', icon: 'vision' },
      { name: 'Streamlit', icon: 'streamlit' },
      { name: 'Modal', icon: 'modal' },
    ],
  },
  {
    title: 'DevOps & Cloud',
    items: [
      { name: 'Linux', icon: 'linux' },
      { name: 'Docker', icon: 'docker' },
      { name: 'Nginx', icon: 'nginx' },
      { name: 'Git', icon: 'git' },
      { name: 'GitHub', icon: 'github' },
      { name: 'CI/CD', icon: 'cicd' },
      { name: 'Jenkins', icon: 'jenkins' },
      { name: 'GitHub Actions', icon: 'actions' },
    ],
  },
  {
    title: 'Deployment',
    items: [
      { name: 'Vercel', icon: 'vercel' },
      { name: 'Netlify', icon: 'netlify' },
    ],
  },
];

(() => {
  'use strict';

  const hasFinePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  /* ---------- Footer year ---------- */
  const yearEl = document.getElementById('year');
  if (yearEl) yearEl.textContent = String(new Date().getFullYear());

  /* ---------- Dark / light theme toggle ----------
     The head script already applied the saved/system theme before paint;
     here we only wire the button and keep localStorage + theme-color in sync. */
  const themeToggle = document.getElementById('theme-toggle');
  if (themeToggle) {
    const applyTheme = (theme) => {
      document.documentElement.dataset.theme = theme;
      document.documentElement.style.colorScheme = theme;
      themeToggle.setAttribute('aria-pressed', String(theme === 'dark'));
      try { localStorage.setItem('theme', theme); } catch (e) {}
      const meta = document.getElementById('meta-theme-color');
      if (meta) meta.content = theme === 'dark' ? '#1C1917' : '#FAF7F2';
    };
    applyTheme(document.documentElement.dataset.theme === 'dark' ? 'dark' : 'light');
    themeToggle.addEventListener('click', () => {
      applyTheme(document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark');
    });
  }

  /* ---------- Skills / toolkit ---------- */
  const skillsRoot = document.querySelector('[data-skills-root]');
  if (skillsRoot) {
    const chipIcon = (name) => `<svg class="skill-chip__icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false"><use href="#i-skill-${name}"></use></svg>`;

    skillsRoot.innerHTML = SKILLS.map((group) => {
      const chips = group.items.map((skill, index) => `
        <li class="skill-chip" style="--chip-delay:${Math.min(index, 7) * 60}ms">
          ${chipIcon(skill.icon)}<span>${skill.name}</span>
        </li>`).join('');

      return `<div class="skill-group">
        <h3 class="skill-group__title mono">${group.title}</h3>
        <ul class="chips">${chips}</ul>
      </div>`;
    }).join('');

    const marqueeTrack = document.querySelector('[data-marquee-track]');
    if (marqueeTrack) {
      const items = SKILLS.flatMap((group) => group.items);
      const groupHtml = items.map((skill) => `<span class="marquee__item">${chipIcon(skill.icon)}<span>${skill.name}</span></span>`).join('');
      marqueeTrack.innerHTML = `<div class="marquee__group">${groupHtml}</div><div class="marquee__group marquee__group--dup">${groupHtml}</div>`;
    }

    const chips = Array.from(skillsRoot.querySelectorAll('.skill-chip'));
    if (!('IntersectionObserver' in window) || reduceMotion) {
      chips.forEach((chip) => chip.classList.add('is-visible'));
    } else {
      const chipObserver = new IntersectionObserver((entries, obs) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add('is-visible');
          obs.unobserve(entry.target);
        });
      }, { threshold: 0.15, rootMargin: '0px 0px -24px 0px' });
      chips.forEach((chip) => chipObserver.observe(chip));
    }
  }

  /* ---------- Project filters ---------- */
  const projectFilters = document.querySelector('[data-project-filters]');
  const projectGrid = document.getElementById('projects-grid');
  if (projectFilters && projectGrid) {
    const filterButtons = Array.from(projectFilters.querySelectorAll('button[data-filter]'));
    const projectItems = Array.from(projectGrid.children);
    const applyProjectFilter = (filter) => {
      filterButtons.forEach((button) => {
        button.setAttribute('aria-pressed', String(button.dataset.filter === filter));
      });
      projectItems.forEach((item) => {
        const categories = (item.dataset.categories || '').split(' ');
        item.hidden = filter !== 'all' && !categories.includes(filter);
      });
    };
    filterButtons.forEach((button) => {
      button.addEventListener('click', () => applyProjectFilter(button.dataset.filter));
    });
  }

  /* ==========================================================================
     Mobile navigation
     ========================================================================== */
  const toggle = document.getElementById('nav-toggle');
  const menu = document.getElementById('nav-menu');

  function setMenu(open) {
    if (!toggle || !menu) return;
    toggle.setAttribute('aria-expanded', String(open));
    toggle.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
    menu.classList.toggle('is-open', open);
  }

  if (toggle && menu) {
    toggle.addEventListener('click', () => setMenu(toggle.getAttribute('aria-expanded') !== 'true'));
    menu.addEventListener('click', (e) => { if (e.target.closest('a')) setMenu(false); });
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && menu.classList.contains('is-open')) { setMenu(false); toggle.focus(); }
    });
    document.addEventListener('click', (e) => {
      if (menu.classList.contains('is-open') && !e.target.closest('.nav')) setMenu(false);
    });
    window.matchMedia('(min-width: 921px)').addEventListener('change', (e) => { if (e.matches) setMenu(false); });
  }

  /* ==========================================================================
     Active section highlight
     ========================================================================== */
  const navLinks = Array.from(document.querySelectorAll('.nav__link'));
  const linkFor = new Map(navLinks.map((a) => [a.getAttribute('href').slice(1), a]));
  const trackedSections = ['home', ...linkFor.keys()]
    .map((id) => document.getElementById(id))
    .filter(Boolean);

  function setActive(id) {
    navLinks.forEach((a) => {
      const active = a === linkFor.get(id);
      a.classList.toggle('is-active', active);
      if (active) a.setAttribute('aria-current', 'location');
      else a.removeAttribute('aria-current');
    });
  }

  if ('IntersectionObserver' in window && trackedSections.length) {
    // A section is "active" when it crosses a thin band near the upper middle of the viewport.
    const sectionObserver = new IntersectionObserver((entries) => {
      entries.forEach((entry) => { if (entry.isIntersecting) setActive(entry.target.id); });
    }, { rootMargin: '-40% 0px -55% 0px' });
    trackedSections.forEach((s) => sectionObserver.observe(s));
  }

  /* ==========================================================================
     Hero headline — greeting/name words slide in once via CSS, then the role
     line types one letter at a time and cycles through fields.
     The Three.js background lives in three-scene.js and reacts to the pointer.
     ========================================================================== */
  const roleTyper = document.querySelector('[data-role-typer]');
  if (roleTyper) {
    const ROLES = [
      'Full Stack Web Developer',
      'AI Engineer',
      'Python Developer',
      'Android & iOS App Developer',
      'Linux & Docker Enthusiast',
    ];
    const TYPE_MS = 55;
    const ERASE_MS = 30;
    const HOLD_MS = 1200;
    let roleIndex = 0;
    let charIndex = 0;
    let erasing = false;

    const tick = () => {
      const role = ROLES[roleIndex];
      if (!erasing) {
        charIndex += 1;
        roleTyper.textContent = role.slice(0, charIndex);
        if (charIndex >= role.length) {
          window.setTimeout(() => { erasing = true; tick(); }, HOLD_MS);
          return;
        }
        window.setTimeout(tick, TYPE_MS);
      } else {
        charIndex -= 1;
        roleTyper.textContent = role.slice(0, charIndex);
        if (charIndex <= 0) {
          erasing = false;
          roleIndex = (roleIndex + 1) % ROLES.length;
          window.setTimeout(tick, 180);
          return;
        }
        window.setTimeout(tick, ERASE_MS);
      }
    };

    roleTyper.textContent = '';
    window.setTimeout(tick, 350);
  }

  /* ==========================================================================
     Motion system
     Only transform/opacity are animated. Nothing here runs when the visitor
     prefers reduced motion, leaving content static and fully visible.
     ========================================================================== */
  if (!reduceMotion) {
    /* ---------- Scroll reveal + 60ms child stagger ---------- */
    const staggerGroups = Array.from(document.querySelectorAll('[data-stagger]'));
    staggerGroups.forEach((group) => {
      Array.from(group.children).forEach((child, index) => {
        child.style.setProperty('--si', String(index));
      });
    });
    document.querySelectorAll('.section > .container').forEach((container) => {
      let order = 0;
      Array.from(container.children).forEach((child) => {
        if (!child.classList.contains('reveal') && !child.hasAttribute('data-stagger')) return;
        child.style.setProperty('--rd', `${order * 60}ms`);
        order += 1;
      });
    });

    const revealTargets = document.querySelectorAll('.reveal, [data-stagger]');
    if ('IntersectionObserver' in window) {
      // Hide only now that the observer is wired up, so content stays visible if JS fails.
      document.documentElement.classList.add('motion-ready');
      const revealObserver = new IntersectionObserver((entries, obs) => {
        entries.forEach((entry) => {
          if (!entry.isIntersecting) return;
          entry.target.classList.add('is-visible');
          obs.unobserve(entry.target);
        });
      }, { threshold: 0.12, rootMargin: '0px 0px -40px 0px' });
      revealTargets.forEach((el) => revealObserver.observe(el));
    } else {
      revealTargets.forEach((el) => el.classList.add('is-visible'));
    }

    if (hasFinePointer) {
      /* ---------- 3D tilt + cursor spotlight (fine pointers only) ---------- */
      document.querySelectorAll('[data-tilt]').forEach((el) => {
        const maxDeg = el.classList.contains('photo') ? 7 : 6;
        let frame = 0;
        let pending = null;

        const applyTilt = () => {
          frame = 0;
          if (!pending) return;
          const { px, py, x, y } = pending;
          el.style.setProperty('--rx', `${(-py * 2 * maxDeg).toFixed(2)}deg`);
          el.style.setProperty('--ry', `${(px * 2 * maxDeg).toFixed(2)}deg`);
          el.style.setProperty('--mx', `${x.toFixed(1)}px`);
          el.style.setProperty('--my', `${y.toFixed(1)}px`);
        };

        el.addEventListener('pointerenter', (e) => {
          if (e.pointerType === 'mouse') el.classList.add('is-tilting');
        });
        el.addEventListener('pointermove', (e) => {
          if (e.pointerType !== 'mouse') return;
          const r = el.getBoundingClientRect();
          const x = e.clientX - r.left;
          const y = e.clientY - r.top;
          pending = { px: x / r.width - 0.5, py: y / r.height - 0.5, x, y };
          if (!frame) frame = requestAnimationFrame(applyTilt);
        });
        el.addEventListener('pointerleave', () => {
          if (frame) cancelAnimationFrame(frame);
          frame = 0;
          pending = null;
          el.classList.remove('is-tilting');
          ['--rx', '--ry', '--mx', '--my'].forEach((prop) => el.style.removeProperty(prop));
        });
      });

      /* ---------- Subtle magnetic pull on buttons ---------- */
      document.querySelectorAll('.btn').forEach((el) => {
        let frame = 0;
        let target = { x: 0, y: 0 };
        const applyPull = () => {
          frame = 0;
          el.style.setProperty('--mag-x', `${target.x.toFixed(1)}px`);
          el.style.setProperty('--mag-y', `${target.y.toFixed(1)}px`);
        };
        const resetPull = () => {
          if (frame) cancelAnimationFrame(frame);
          frame = 0;
          el.style.removeProperty('--mag-x');
          el.style.removeProperty('--mag-y');
        };
        el.addEventListener('pointermove', (e) => {
          if (e.pointerType !== 'mouse') return;
          const r = el.getBoundingClientRect();
          const dx = e.clientX - (r.left + r.width / 2);
          const dy = e.clientY - (r.top + r.height / 2);
          target = {
            x: Math.max(-6, Math.min(6, dx * 0.22)),
            y: Math.max(-6, Math.min(6, dy * 0.22)),
          };
          if (!frame) frame = requestAnimationFrame(applyPull);
        });
        el.addEventListener('pointerleave', resetPull);
        el.addEventListener('blur', resetPull);
      });

      /* ---------- Optional desktop cursor dot (real cursor never hidden) ---------- */
      const dot = document.createElement('div');
      dot.className = 'cursor-dot';
      dot.setAttribute('aria-hidden', 'true');
      document.body.appendChild(dot);
      let dotFrame = 0;
      let dotX = 0;
      let dotY = 0;
      const drawDot = () => {
        dotFrame = 0;
        dot.style.transform = `translate3d(${dotX}px, ${dotY}px, 0) translate(-50%, -50%)`;
        dot.classList.add('is-visible');
      };
      window.addEventListener('pointermove', (e) => {
        if (e.pointerType !== 'mouse') return;
        dotX = e.clientX;
        dotY = e.clientY;
        if (!dotFrame) dotFrame = requestAnimationFrame(drawDot);
      }, { passive: true });
      document.documentElement.addEventListener('pointerleave', () => dot.classList.remove('is-visible'));
    }

    /* ---------- Slim scroll progress bar ---------- */
    const progress = document.getElementById('scroll-progress');
    if (progress) {
      progress.hidden = false;
      const bar = progress.firstElementChild;
      let progressFrame = 0;
      const updateProgress = () => {
        progressFrame = 0;
        const max = document.documentElement.scrollHeight - window.innerHeight;
        const ratio = max > 0 ? Math.min(1, Math.max(0, window.scrollY / max)) : 0;
        bar.style.transform = `scaleX(${ratio.toFixed(4)})`;
      };
      const queueProgress = () => {
        if (!progressFrame) progressFrame = requestAnimationFrame(updateProgress);
      };
      window.addEventListener('scroll', queueProgress, { passive: true });
      window.addEventListener('resize', queueProgress);
      updateProgress();
    }
  }

  /* ==========================================================================
     GitHub activity — fetched lazily when the section scrolls into view so
     the api.github.com call never touches the critical loading path.
     ========================================================================== */
  const ghRoot = document.getElementById('gh-root');
  if (ghRoot && 'fetch' in window) {
    const GH_USER = 'Rabiabbasi66';
    const GH_CACHE_KEY = 'portfolio-gh-cache-v2';
    const GH_CACHE_TTL = 30 * 60 * 1000; // 30 min — GitHub's anonymous rate limit is 60/hr
    const PINNED_REPOS = [
      'devops-monitor-pro',
      'Agriscan-3D-frontend',
      'Chat-app',
      'Fazal-Rabbi-Abbasi-Website',
    ];
    const GH_REPO_LIMIT = 6;
    const LANG_COLORS = {
      JavaScript: '#f1e05a', TypeScript: '#3178c6', Python: '#3572A5',
      HTML: '#e34c26', CSS: '#563d7c', Dockerfile: '#384d54',
      Shell: '#89e051', Java: '#b07219', Go: '#00ADD8',
    };

    const esc = (s) => String(s).replace(/[&<>"']/g, (c) => (
      { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]
    ));

    const timeAgo = (iso) => {
      const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86400000);
      if (days < 1) return 'today';
      if (days < 30) return `${days}d ago`;
      if (days < 365) return `${Math.floor(days / 30)}mo ago`;
      return `${Math.floor(days / 365)}y ago`;
    };

    function renderGitHub(user, repos) {
      const profile = `
        <a class="gh__profile" href="https://github.com/${GH_USER}" target="_blank" rel="noopener noreferrer">
          <img class="gh__avatar" src="${esc(user.avatar_url)}" alt="${esc(user.name || GH_USER)}'s GitHub avatar" width="72" height="72" loading="lazy" decoding="async">
          <span class="gh__who">
            <span class="gh__name">${esc(user.name || GH_USER)}</span>
            <span class="gh__handle">@${GH_USER}</span>
            ${user.bio ? `<span class="gh__bio">${esc(user.bio)}</span>` : ''}
          </span>
          <span class="gh__viewall">View profile →</span>
        </a>`;

      const pinnedKeys = new Set(PINNED_REPOS.map((name) => name.toLowerCase()));
      const byName = new Map(repos.map((r) => [r.name.toLowerCase(), r]));
      const pinned = PINNED_REPOS
        .map((name) => byName.get(name.toLowerCase()))
        .filter(Boolean)
        .map((r) => ({ ...r, isPinned: true }));
      const recent = repos
        .filter((r) => !pinnedKeys.has(r.name.toLowerCase()))
        .slice(0, Math.max(0, GH_REPO_LIMIT - pinned.length));
      const displayRepos = [...pinned, ...recent];

      const items = displayRepos.map((r) => {
        const lang = r.language || '';
        const dot = lang ? `<i class="gh__dot" style="background:${LANG_COLORS[lang] || '#8b949e'}"></i>` : '';
        return `
        <li>
          <a class="gh__repo" href="${esc(r.html_url)}" target="_blank" rel="noopener noreferrer">
            <span class="gh__repo-head">
              <span class="gh__repo-name">${esc(r.name)}</span>
              ${r.isPinned ? '<span class="gh__pin mono">Pinned</span>' : ''}
            </span>
            <span class="gh__repo-desc">${esc(r.description || 'No description provided.')}</span>
            <span class="gh__repo-meta">
              ${lang ? `<span class="gh__lang">${dot}${esc(lang)}</span>` : ''}
              <span>★ ${r.stargazers_count}</span>
              <span>updated ${timeAgo(r.pushed_at)}</span>
            </span>
          </a>
        </li>`;
      }).join('');

      ghRoot.innerHTML = profile + `<ul class="gh__repos">${items}</ul>`;
    }

    function renderGitHubError() {
      ghRoot.innerHTML = `
        <p class="gh__error">Live GitHub activity could not load right now — GitHub may be rate-limiting the API.
        <a href="https://github.com/${GH_USER}" target="_blank" rel="noopener noreferrer">Open my GitHub profile</a></p>`;
    }

    async function loadGitHub() {
      try {
        const cached = JSON.parse(localStorage.getItem(GH_CACHE_KEY) || 'null');
        if (cached && cached.user && Array.isArray(cached.repos) && Date.now() - cached.ts < GH_CACHE_TTL) {
          renderGitHub(cached.user, cached.repos);
          return;
        }
        const [userRes, reposRes] = await Promise.all([
          fetch(`https://api.github.com/users/${GH_USER}`),
          fetch(`https://api.github.com/users/${GH_USER}/repos?per_page=100&sort=pushed`),
        ]);
        if (!userRes.ok || !reposRes.ok) throw new Error('GitHub API error');
        const user = await userRes.json();
        const repos = (await reposRes.json())
          .filter((r) => !r.fork)
          .map((r) => ({
            name: r.name,
            description: r.description,
            html_url: r.html_url,
            language: r.language,
            stargazers_count: r.stargazers_count,
            pushed_at: r.pushed_at,
          }));
        try {
          localStorage.setItem(GH_CACHE_KEY, JSON.stringify({ user, repos, ts: Date.now() }));
        } catch (e) {}
        renderGitHub(user, repos);
      } catch {
        renderGitHubError();
      }
    }

    if ('IntersectionObserver' in window) {
      const ghObserver = new IntersectionObserver((entries, obs) => {
        if (!entries[0].isIntersecting) return;
        obs.disconnect();
        loadGitHub();
      }, { rootMargin: '200px' });
      ghObserver.observe(ghRoot);
    } else {
      loadGitHub();
    }
  }

  /* ==========================================================================
     Contact email link
     The address is stored as two base64 parts and assembled only on click, so
     it never appears in the HTML as a plain address or a working mailto link.
     ========================================================================== */
  const emailLink = document.querySelector('[data-email-user]');
  if (emailLink) {
    emailLink.addEventListener('click', (event) => {
      event.preventDefault();
      const user = atob(emailLink.dataset.emailUser);
      const domain = atob(emailLink.dataset.emailDomain);
      window.location.href = `mailto:${user}@${domain}`;
    });
  }

  /* ==========================================================================
     Contact form (posts to the existing FastAPI service)
     ========================================================================== */
  const API_BASE_URL = 'https://fazal-rabbi-abbasi-website-dcbx.vercel.app';
  const form = document.getElementById('contact-form');
  const statusEl = document.getElementById('form-status');

  function setStatus(message, type) {
    if (!statusEl) return;
    statusEl.textContent = message;
    statusEl.classList.toggle('is-success', type === 'success');
    statusEl.classList.toggle('is-error', type === 'error');
  }

  function validate(fields) {
    const errors = [];
    const emailOk = /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(fields.email.value.trim());
    const checks = [
      [fields.name, fields.name.value.trim().length >= 2, 'Please enter your name.'],
      [fields.email, emailOk, 'Please enter a valid email address.'],
      [fields.message, fields.message.value.trim().length >= 10, 'Please write a message of at least 10 characters.'],
    ];
    checks.forEach(([input, ok, msg]) => {
      input.setAttribute('aria-invalid', String(!ok));
      if (!ok) errors.push({ input, msg });
    });
    return errors;
  }

  if (form) {
    const fields = { name: form.elements.name, email: form.elements.email, message: form.elements.message };
    const submit = form.querySelector('button[type="submit"]');
    const MIN_FILL_TIME_MS = 2000;
    const formReadyAt = Date.now();
    let firstInteractionAt = 0;
    const markStarted = () => { if (!firstInteractionAt) firstInteractionAt = Date.now(); };
    form.addEventListener('focusin', markStarted);
    form.addEventListener('input', markStarted);

    form.addEventListener('submit', async (e) => {
      e.preventDefault();
      const errors = validate(fields);
      if (errors.length) {
        setStatus(errors[0].msg, 'error');
        errors[0].input.focus();
        return;
      }

      const fillTime = Date.now() - (firstInteractionAt || formReadyAt);
      if (fillTime < MIN_FILL_TIME_MS) {
        setStatus('Please wait a moment before sending your message.', 'error');
        return;
      }

      const name = fields.name.value.trim();
      const payload = {
        name,
        email: fields.email.value.trim(),
        subject: `Portfolio message from ${name}`, // API schema requires a subject
        message: fields.message.value.trim(),
        website: (form.elements.website && form.elements.website.value) || '', // honeypot
      };

      submit.disabled = true;
      const label = submit.textContent;
      submit.textContent = 'Sending...';
      setStatus('', null);

      try {
        const res = await fetch(`${API_BASE_URL}/contact`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
          body: JSON.stringify(payload),
        });
        const data = await res.json().catch(() => ({}));
        if (res.ok && data.success !== false) {
          setStatus('Thanks, your message was sent successfully. I will get back to you soon.', 'success');
          form.reset();
          Object.values(fields).forEach((f) => f.removeAttribute('aria-invalid'));
        } else if (res.status === 429) {
          setStatus('Too many messages sent. Please wait a minute and try again.', 'error');
        } else if (Array.isArray(data.detail) && data.detail.length) {
          const first = data.detail[0];
          const field = Array.isArray(first.loc) ? first.loc[first.loc.length - 1] : '';
          const validationMessages = {
            name: 'Please enter a name between 2 and 100 characters.',
            email: 'Please enter a valid email address.',
            message: 'Please write a message between 10 and 2000 characters.',
            subject: 'Please enter a valid subject.',
          };
          setStatus(validationMessages[field] || 'Please check the form and try again.', 'error');
        } else {
          const detail = typeof data.detail === 'string' ? data.detail : (data.error || data.message);
          setStatus(detail || 'Something went wrong. Please use the email link above or message me on WhatsApp.', 'error');
        }
      } catch {
        setStatus('Could not reach the server. Please use the email link above or message me on WhatsApp.', 'error');
      } finally {
        submit.disabled = false;
        submit.textContent = label;
      }
    });
  }
})();
