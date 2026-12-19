/* TAARAA Stakeholders Shared UI Components: Role Switcher, Modals & Lightbox */
(function (global) {
  const S = () => global.TaaraaStore;
  const esc = (v) => (S() ? S().escapeHtml(v) : String(v ?? ''));

  function getModalRoot() {
    let root = document.getElementById('taaraa-modal-root');
    if (!root) {
      root = document.createElement('div');
      root.id = 'taaraa-modal-root';
      document.body.appendChild(root);
    }
    return root;
  }

  function closeModal() {
    const root = document.getElementById('taaraa-modal-root');
    if (root) root.innerHTML = '';
  }

  function showModal(opts) {
    const root = getModalRoot();
    root.innerHTML = `
      <div class="modal-backdrop" data-modal-backdrop>
        <div class="modal ${opts.wide ? 'modal-wide' : ''}" role="dialog" aria-modal="true" aria-label="${esc(opts.title)}">
          <div class="modal-top">
            <h2>${esc(opts.title)}</h2>
            <button type="button" class="btn-ghost icon-button" aria-label="Close" data-modal-close>${global.icon('x', 18)}</button>
          </div>
          <div data-modal-body>${opts.bodyHtml || ''}</div>
        </div>
      </div>
    `;
    global.refreshIcons(root);
    const backdrop = root.querySelector('[data-modal-backdrop]');
    const doClose = () => {
      closeModal();
      if (opts.onClose) opts.onClose();
    };
    backdrop.addEventListener('mousedown', (e) => {
      if (e.target === backdrop) doClose();
    });
    root.querySelector('[data-modal-close]').addEventListener('click', doClose);
    if (opts.onMount) opts.onMount(root.querySelector('[data-modal-body]'), doClose);
    return doClose;
  }

  function showLightbox(url, title, subtitle, note) {
    const root = getModalRoot();
    const isRemoteUrl = url && (url.startsWith('https://') || url.startsWith('http://') || url.startsWith('/media/'));
    root.innerHTML = `
      <div class="fixed inset-0 z-50 bg-slate-900/75 backdrop-blur-sm flex items-center justify-center p-4" style="position:fixed;inset:0;z-index:9999;background:rgba(15,23,42,0.75);display:flex;align-items:center;justify-content:center;padding:16px" data-lightbox-bg>
        <div class="bg-white rounded-2xl max-w-3xl w-full max-h-[90vh] overflow-hidden shadow-2xl border border-slate-200 flex flex-col" style="background:#fff;border-radius:16px;max-width:52rem;width:100%;max-height:90vh;overflow:hidden" data-lightbox-box>
          <div style="padding:14px 16px;border-bottom:1px solid #e2e8f0;display:flex;align-items:center;justify-content:space-between;gap:12px">
            <div>
              <strong style="font-size:14px;color:#0f172a;display:block">${esc(title || 'Verified Proof Preview')}</strong>
              ${subtitle ? `<span style="font-size:12px;color:#64748b">${esc(subtitle)}</span>` : ''}
            </div>
            <div style="display:flex;align-items:center;gap:8px">
              ${
                isRemoteUrl
                  ? `<a href="${esc(url)}" target="_blank" rel="noopener noreferrer" style="display:inline-flex;align-items:center;gap:6px;padding:4px 10px;font-size:12px;font-weight:700;background:#f0f9ff;color:#0369a1;border:1px solid #bae6fd;border-radius:8px;text-decoration:none"><span>Open Full Image</span> ${global.icon('external-link', 11)}</a>`
                  : ''
              }
              <button type="button" style="padding:6px;border-radius:8px;border:0;background:#f1f5f9;color:#475569;cursor:pointer" data-lightbox-close>${global.icon('x', 18)}</button>
            </div>
          </div>
          <div style="background:#f1f5f9;display:flex;align-items:center;justify-content:center;max-height:65vh;overflow:auto;padding:12px">
            <img src="${esc(url)}" alt="${esc(title || 'Preview')}" style="max-width:100%;max-height:60vh;object-fit:contain;border-radius:8px" />
          </div>
          ${note ? `<div style="padding:12px 16px;background:#f8fafc;border-top:1px solid #e2e8f0;font-size:12px;color:#475569"><strong>Audit Details:</strong> ${esc(note)}</div>` : ''}
        </div>
      </div>
    `;
    global.refreshIcons(root);
    root.querySelector('[data-lightbox-bg]').addEventListener('click', (e) => {
      if (e.target === e.currentTarget) root.innerHTML = '';
    });
    root.querySelector('[data-lightbox-close]').addEventListener('click', () => {
      root.innerHTML = '';
    });
  }

  function mountAllScreensMenu(container) {
    if (!container) return;
    const html = `
      <div class="screens-control" data-screens-control>
        <button type="button" class="btn-ghost screens-trigger" aria-label="Switch Role Portal" title="Switch Role Portal" aria-expanded="false" data-screens-trigger>
          ${global.icon('layout-grid', 19)}
        </button>
        <div class="screens-menu hidden" data-screens-menu>
          <a href="/portal/printer">
            <span class="screens-link-left">${global.sectionIcon('printer', 'sky', 14)}<span>Printer</span></span>
          </a>
          <a href="/portal/fabricator">
            <span class="screens-link-left">${global.sectionIcon('factory', 'amber', 14)}<span>Fabricator</span></span>
          </a>
          <a href="/portal/logistics">
            <span class="screens-link-left">${global.sectionIcon('truck', 'purple', 14)}<span>Logistic</span></span>
          </a>
          <a href="/portal/installer">
            <span class="screens-link-left">${global.sectionIcon('hard-hat', 'orange', 14)}<span>Installer</span></span>
          </a>
          <button type="button" class="screens-section" data-sh-menu-signout>
            <span class="screens-link-left">${global.sectionIcon('log-out', 'rose', 14)}<span>Sign Out</span></span>
          </button>
        </div>
      </div>
    `;
    container.innerHTML = html;
    global.refreshIcons(container);

    const wrap = container.querySelector('[data-screens-control]');
    const trigger = container.querySelector('[data-screens-trigger]');
    const menu = container.querySelector('[data-screens-menu]');

    const closeMenu = () => {
      menu.classList.add('hidden');
      trigger.setAttribute('aria-expanded', 'false');
    };

    trigger.addEventListener('click', (e) => {
      e.stopPropagation();
      const willOpen = menu.classList.contains('hidden');
      menu.classList.toggle('hidden', !willOpen);
      trigger.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
    });

    container.querySelector('[data-sh-menu-signout]')?.addEventListener('click', async () => {
      try {
        const raw = localStorage.getItem('taaraa_stakeholder_session');
        const sess = raw ? JSON.parse(raw) : {};
        await fetch('/api/auth/signout', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ email: sess.email || '', role: sess.role || '' }),
        }).catch(() => {});
        localStorage.removeItem('taaraa_stakeholder_session');
      } catch {}
      window.location.href = '/signin';
    });

    document.addEventListener('click', (e) => {
      if (!wrap.contains(e.target)) closeMenu();
    });
  }

  global.TaaraaUI = {
    mountAllScreensMenu,
    closeModal,
    showModal,
    showLightbox,
  };
})(window);
